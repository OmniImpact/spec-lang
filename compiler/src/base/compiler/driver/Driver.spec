#! Package base:compiler:driver
#! The compiler driver: CLI orchestration over load, check, generate, clang.
##
## Coordinates the Loader (multi-file package resolution), the
## TypeChecker, the IrBuilder + OptimizerPipeline + LlvmEmitter, and
## prints progress through the CompilationReport. This is the class
## the spec binary's main dispatches to with the parsed argument map;
## it IS the entry point of the self-hosted compiler.

Class is Driver{
	replace [String] is namespace: ['base', 'compiler', 'driver'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', as File()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Process()],
		['base', 'sys', ProcessPipe],
		['base', 'sys', as Dir()],
		['base', 'compiler', Error],
		['base', 'compiler', 'ast', [AstBinaryCodec, ProgramNode, ClassInfo, Member, MemberKind, Parameter, Type]],
		['base', 'compiler', 'checker', [TypeChecker, TypeError]],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'compiler', 'driver', [CompilationReport, OsLinkFlags]],
		['base', 'compiler', 'pal', RuntimePrelude],
		['base', 'compiler', 'ir', [ClassAbiHash, IrModule, LibCacheSlice, as IrBinaryCodec(), as PackageCacheKey()]],
		['base', 'compiler', 'opt', OptimizerPipeline],
		['base', 'compiler', 'llvm', [IrBuilder, LlvmEmitter]],
		['base', 'struct', [Array, Map, as Sort()]],
		['base', 'iterator'],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Uri()],
		['base', 'core', SpecError],
		['base', 'data', ToolchainConfig],
		['base', 'sys', as Path()],
		['base', 'sys', 'thread', [ThreadScope, Task]]
	];

	replace Function of Boolean is SpecErrorHandler(SpecError is error){
		return false;
	}

	## Entry-init probe results (resolveEntryInit): the QUALIFIED name of
	## the class owning the CHOSEN init ('' when none was chosen — the
	## entry constructs through its synthesized zero-arg default), the
	## chosen init's parameter count, its first parameter's type name,
	## its declaration-order index among the owner's init overloads
	## (the C symbol suffix the generator must emit), whether the
	## chosen init takes the command-line Map, and whether the lattice
	## declared any init overload at all. The entry rule: feed the args
	## when an init can take them, fall back to an empty init, and only
	## error when the lattice declares overloads but neither form
	## exists.
	local String is entryInitOwner: '';
	local Int is entryInitParams: 0;
	local String is entryInitFirstParam: '';
	local Int is entryInitOverloadIndex: 0;
	local Boolean is entryInitTakesMap: false;
	local Boolean is entryInitSawAny: false;

	local Int is builtClassCount: 0;
	local Int is builtMethodCount: 0;
	local Int is builtLoadMs: 0;
	local [String] is builtCachedLibObjPaths: [];
	local [LibCacheSlice] is builtPendingLibSlices: [];
	local Map of Boolean is builtPendingLibFnNames: Map();
	local Map of String is builtPendingSpeciPaths: Map();
	local Map of String is builtPendingSpeciBlobs: Map();
	local Map of String is builtPrecomputedLibKeys: Map();
	local Map of IrModule is builtOsShardMods: Map();
	local Int is builtCheckMs: 0;
	local Int is builtIrGenT0: 0;
	local Boolean is builtUsesAudio: false;
	local Boolean is builtUsesWindow: false;
	local Boolean is builtFailed: false;
	PluginRegistry is plugins: ();

	## Sets the [PluginRegistry] forwarded to [Loader] and [TypeChecker].
	Function is setPlugins(PluginRegistry is plugins){
		:plugins: plugins;
	}

	local Function of String is resolveEntryClass(ProgramNode is program, String is inputPath){
		if { builtClassCount == 0 } then {
			Stderr:line('Error: No class definitions found in source file.');
			return '';
		}
		local [ClassInfo] is rootClasses: [];
		times program:classes:length() { (Int is rci)
			local ClassInfo is c: program:classes:get(index: rci);
			if { c:sourceFile == inputPath } then {
				rootClasses:push(item: c);
			}
		}
		if { rootClasses:length() == 0 } then {
			Stderr:line("Error: No entry class found in {{inputPath}}; a runnable program declares at least one non-enum class.");
			return '';
		}
		local String is entryName: '';
		local ClassInfo is entryClassInfo: rootClasses:get(index: 0);
		local Int is eci: 0;
		while { entryName == '' && eci < rootClasses:length() } {
			local ClassInfo is c: rootClasses:get(index: eci);
			local Int is mi: 0;
			while { entryName == '' && mi < c:members:length() } {
				local Member is m: c:members:get(index: mi);
				if { m:name == 'init' && m:kind == MemberKind:METHOD && m:params:length() == 1 } then {
					local Parameter is p: m:params:get(index: 0);
					if { p:paramType:name == 'Map' && !p:isVariadic } then {
						entryName: c:name;
						entryClassInfo: c;
					}
				}
				mi++;
			}
			eci++;
		}
		if { entryName == '' } then {
			eci: 0;
			while { entryName == '' && eci < rootClasses:length() } {
				local ClassInfo is c: rootClasses:get(index: eci);
				if { c:baseClass != 'Enum' } then {
					entryName: c:name;
					entryClassInfo: c;
				}
				eci++;
			}
		}
		if { entryName == '' } then {
			Stderr:line("Error: No entry class found in {{inputPath}}; a runnable program declares at least one non-enum class.");
			return '';
		}

		entryInitOwner: '';
		entryInitParams: 0;
		entryInitFirstParam: '';
		entryInitOverloadIndex: 0;
		entryInitTakesMap: false;
		entryInitSawAny: false;
		local Array of String is latticeVisited: Array();
		resolveEntryInit(c: entryClassInfo, all: program:classes, visited: latticeVisited);
		if { entryInitOwner == '' && entryInitSawAny } then {
			Stderr:line("Error: Entry class '{{entryName}}' requires an init that takes 'Map of String' or an empty init.");
			return '';
		}
		return entryName;
	}

	## Runs Stages 1–3 (load, typecheck, entry resolution, IR construction) in
	## its own frame so the AST (`program`) and `IrBuilder` are reclaimed before
	## optimization and LLVM IR emission begin.
	local Function of IrModule is loadCheckAndBuildIr(
		String is inputPath,
		Array of String is sourceDirs,
		[String] is libDirs,
		Boolean is useLibCache,
		String is libCacheFlags,
		ThreadScope is scope,
		Int is threadCount,
		CompilationReport is report,
		String is targetOs: '',
		String is emitOsShardsDir: '',
		Boolean is useSharedLoader: false,
		Loader is sharedLoader: (),
		Map of Boolean is sharedVerifiedLibPaths: Map(),
		String is sharedCompFp: ''
	){
		builtClassCount: 0;
		builtMethodCount: 0;
		builtCachedLibObjPaths: [];
		builtPendingLibSlices: [];
		builtPendingLibFnNames: Map();
		builtPendingSpeciPaths: Map();
		builtPendingSpeciBlobs: Map();
		builtPrecomputedLibKeys: Map();
		builtOsShardMods: Map();
		builtLoadMs: 0;
		builtCheckMs: 0;
		builtIrGenT0: 0;
		builtUsesAudio: false;
		builtUsesWindow: false;
		builtFailed: false;

		if { plugins:isEmpty() } then {
			plugins:register(plugin: SpecObjPlugin());
		}

		# 1. Multi-file module loading and dependency resolution.
		report:stageStart(n: 1, total: 6, phase: 'load', label: 'loading packages');
		local Int is loadT0: Process:clockMs();
		local String is compFp: sharedCompFp;
		if { useLibCache && compFp == '' } then {
			compFp: PackageCacheKey:compilerFingerprint(exePath: Dir:exePath());
		}
		local Loader is loader: if({ useSharedLoader }, { sharedLoader }, { Loader() });
		if { !useSharedLoader } then {
			loader:setPlugins(plugins: plugins);
			loader:setLibDirs(dirs: libDirs);
			if { useLibCache && compFp != '' } then {
				loader:astCacheDir: PackageCacheKey:astCacheDir();
				loader:astCacheCompilerId: compFp;
				loader:astCacheFlags: libCacheFlags;
			}
			sourceDirs:each(action: local Function(String is d){
				loader:addSourceDir(dir: d);
			});
		}
		local ProgramNode is program: loader:loadProgramScoped(rootPath: inputPath, scope: scope, threads: threadCount);
		builtLoadMs: Process:clockMs() - loadT0;

		local Int is classCount: program:classes:length();
		builtClassCount: classCount;
		local Int is methodCount: 0;
		times classCount { (Int is ci)
			local ClassInfo is c: program:classes:get(index: ci);
			local String is qn: c:fullQualifiedName();
			if { qn == 'base:audio:Audio' } then { builtUsesAudio: true; }
			if { qn == 'base:sys:Window' } then { builtUsesWindow: true; }
			if { report:jsonMode } then {
				local String is loadSt: if({ c:bodiesOmitted }, { 'cached' }, { 'done' });
				report:item(phase: 'load', kind: 'class', name: c:name, path: c:sourceFile, status: loadSt, index: ci + 1, total: classCount);
			}
			times c:members:length() { (Int is mi)
				if { c:members:get(index: mi):kind == MemberKind:METHOD } then {
					methodCount: methodCount + 1;
				}
			}
		}
		builtClassCount: classCount;
		builtMethodCount: methodCount;
		local Int is loadedFiles: loader:loadedFileCount();
		local Int is loadPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 1, total: 6, label: "loading packages · {{loadedFiles}} files, {{classCount}} classes · {{loadPeakMb}} MB");
		report:substep(label: "Parsing across {{threadCount}} thread(s)");
		if { loader:astCacheHits > 0 } then {
			report:substep(label: "AST cache hit ({{loader:astCacheHits}}/{{loadedFiles}} files)", detail: 'cached');
		}
		report:substep(label: "Parsed {{methodCount}} methods & synthesized instance imports", detail: "{{builtLoadMs}}ms");
		if { reportLoaderErrors(loader: loader, report: report) } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			builtFailed: true;
			return IrModule();
		}
		if { report:isCancelled() } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			builtFailed: true;
			return IrModule();
		}
		local Map of String is pendingSpeciKeys: loader:getPendingAstCacheKeys();
		local String is speciCacheDir: loader:astCacheDir;

		# 2. Semantic static type checking.
		report:stageStart(n: 2, total: 6, phase: 'check', label: 'type checking');
		local Int is checkT0: Process:clockMs();
		local Int is skippedTcClasses: 0;
		if { useSharedLoader } then {
			skippedTcClasses: applyVerifiedLibPaths(
				program: program, loader: loader, verifiedLibPaths: sharedVerifiedLibPaths
			);
		}
		if { useLibCache && compFp != '' } then {
			skippedTcClasses: skippedTcClasses + prepareLibTypecheckCache(
				program: program, loader: loader, libDirs: libDirs, compFp: compFp,
				libCacheFlags: libCacheFlags, scope: scope, threads: threadCount,
				verifiedLibPaths: sharedVerifiedLibPaths
			);
		} else {
			local [String] is omittedNoCache: [];
			local Map of Boolean is seenNoCache: Map();
			each program:classes { (ClassInfo is ncCls)
				if { ncCls:bodiesOmitted && ncCls:sourceFile != '' && !seenNoCache:has(key: ncCls:sourceFile) } then {
					seenNoCache:set(key: ncCls:sourceFile, value: true);
					omittedNoCache:push(item: ncCls:sourceFile);
				}
			}
			if { omittedNoCache:length() > 0 } then {
				loader:reparseOmittedFiles(program: program, paths: omittedNoCache, scope: scope, threads: threadCount);
			}
		}
		local TypeChecker is tc: ();
		tc:setPlugins(plugins: plugins);
		local [TypeError] is typeErrors: tc:checkProgramScoped(program: program, scope: scope, threads: threadCount);
		builtCheckMs: Process:clockMs() - checkT0;
		local Int is errCount: typeErrors:length();
		if { errCount == 0 && useLibCache && compFp != '' && speciCacheDir != '' && pendingSpeciKeys:keys():length() > 0 } then {
			captureLibrarySpeciBlobs(
				program: program, tc: tc, libDirs: libDirs,
				pendingKeys: pendingSpeciKeys, astDir: speciCacheDir
			);
		}
		if { useSharedLoader && errCount == 0 } then {
			cacheVerifiedBatchLibraries(
				program: program, loader: loader, tc: tc, typeErrors: typeErrors,
				verifiedLibPaths: sharedVerifiedLibPaths
			);
		}
		tc:cleanup();
		local Int is checkPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 2, total: 6, label: "type checking · {{errCount}} errors · {{checkPeakMb}} MB");
		local Int is checkedNow: classCount - skippedTcClasses;
		report:substep(label: "checked {{checkedNow}} classes across {{threadCount}} thread(s)", detail: "{{builtCheckMs}}ms");
		if { errCount > 0 } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			reportTypeErrors(typeErrors: typeErrors, report: report);
			builtFailed: true;
			return IrModule();
		}
		if { report:isCancelled() } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			builtFailed: true;
			return IrModule();
		}

		# 3. Entry resolution + IR construction.
		report:stageStart(n: 3, total: 6, phase: 'ir', label: 'building IR');
		local String is entryName: resolveEntryClass(program: program, inputPath: inputPath);
		if { entryName == '' } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			builtFailed: true;
			return IrModule();
		}

		builtIrGenT0: Process:clockMs();
		local IrBuilder is irb: ();
		irb:targetOs: targetOs;
		irb:entryInitOwner: entryInitOwner;
		irb:entryInitOverloadIndex: entryInitOverloadIndex;
		irb:entryInitTakesMap: entryInitTakesMap;
		if { useLibCache && compFp != '' } then {
			irb:useLibCache: true;
			irb:libDirs: libDirs;
			irb:libCacheFlags: libCacheFlags;
			irb:libCacheCompilerId: compFp;
			irb:precomputedLibKeys: builtPrecomputedLibKeys;
		}
		local IrModule is irMod: irb:buildProgram(program: program, entryClass: entryName);
		if { emitOsShardsDir != '' } then {
			irMod:splitOsShards: true;
			local String is mainOs: irb:effectiveTargetOs();
			local [String] is shardOses: ['linux', 'macos', 'windows'];
			each shardOses { (String is osNm)
				if { osNm == mainOs } then {
					builtOsShardMods:set(key: osNm, value: irMod);
				} else {
					local IrBuilder is osIrb: ();
					osIrb:targetOs: osNm;
					osIrb:entryInitOwner: entryInitOwner;
					osIrb:entryInitOverloadIndex: entryInitOverloadIndex;
					osIrb:entryInitTakesMap: entryInitTakesMap;
					local IrModule is osMod: osIrb:buildProgram(program: program, entryClass: entryName);
					osMod:splitOsShards: true;
					builtOsShardMods:set(key: osNm, value: osMod);
				}
			}
		}
		if { !useSharedLoader } then { loader:cleanup(); }
		builtCachedLibObjPaths: irb:cachedLibObjPaths;
		builtPendingLibSlices: irb:pendingLibSlices;
		builtPendingLibFnNames: irb:pendingLibFnNames;
		local Int is irBuildMs: Process:clockMs() - builtIrGenT0;
		local Int is irPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 3, total: 6, label: "building IR · {{irMod:functions:length()}} functions, {{irMod:structs:length()}} structs · {{irPeakMb}} MB");
		report:substep(label: "entry '{{entryName}}' lowered to Spec IR", detail: "{{irBuildMs}}ms");
		if { irb:warnings:length() > 0 } then {
			times irb:warnings:length() { (Int is iwi)
				local String is wMsg: irb:warnings:get(index: iwi);
				report:diagnostic(severity: 'warning', source: 'ir', code: '', file: inputPath, lineNum: 0, col: 0, message: wMsg, formatted: wMsg);
			}
		}
		if { irb:errors:length() > 0 } then {
			local Boolean is useColor: Ansi:isTty() && !report:jsonMode;
			times irb:errors:length() { (Int is iei)
				local Error is ie: irb:errors:get(index: iei);
				report:diagnostic(
					severity: 'error',
					source: 'ir',
					code: ie:getCode():value(),
					file: ie:getLocation():getFile(),
					lineNum: ie:getLocation():getLine(),
					col: ie:getLocation():getCol(),
					message: ie:getMessage(),
					formatted: ie:format(color: useColor)
				);
			}
			if { !report:jsonMode } then {
				Stderr:line("Compilation aborted: {{irb:errors:length()}} code generation error(s).");
			}
			builtFailed: true;
			return IrModule();
		}
		return irMod;
	}

	local Function of String is ensureRuntimeObject(Map of String is args, CompilationReport is report){
		local String is cacheDir: Uri:runtimeCacheDir();
		local String is runtimeC: "{{cacheDir}}/spec_runtime.c";
		local String is runtimeO: "{{cacheDir}}/spec_runtime.o";
		local Boolean is cleanCache: args:has(key: 'clean-cache');
		if { cleanCache } then {
			fileRemove(path: runtimeO);
			fileRemove(path: runtimeC);
		}
		local RuntimePrelude is rp: ();
		local String is rtText: rp:emitRuntime();
		if { !fileExists(path: runtimeO) || Dir:fileSize(path: runtimeC) != rtText:length() || cleanCache } then {
			local Int is rtT0: Process:clockMs();
			local String is rtTok: "{{Process:getPid()}}_{{rtT0}}";
			local String is tmpC: "{{cacheDir}}/spec_runtime_tmp_{{rtTok}}.c";
			Dir:makeDirAll(path: cacheDir);
			if { !fileWrite(path: tmpC, content: rtText) } then {
				cacheDir: "{{Uri:systemTempDir()}}/spec_cache/runtime";
				runtimeC: "{{cacheDir}}/spec_runtime.c";
				runtimeO: "{{cacheDir}}/spec_runtime.o";
				tmpC: "{{cacheDir}}/spec_runtime_tmp_{{rtTok}}.c";
				Dir:makeDirAll(path: cacheDir);
				fileWrite(path: tmpC, content: rtText);
			}
			local String is tmpO: "{{cacheDir}}/spec_runtime_tmp_{{rtTok}}.o";
			local Array of String is rtCcArgs: Array(['-O2', '-c', tmpC, '-o', tmpO]);
			if { Process:osName() != 'windows' } then {
				rtCcArgs:add(item: '-ffunction-sections');
				rtCcArgs:add(item: '-fdata-sections');
				rtCcArgs:add(item: '-pthread');
			}
			local Int is rtCc: Process:execute(command: 'clang', args: rtCcArgs);
			if { rtCc != 0 } then {
				fileRemove(path: tmpC);
				fileRemove(path: tmpO);
				Stderr:line("Error: Failed to compile C runtime prelude (exit {{rtCc}}).");
				return '';
			}
			replaceFileAtomically(src: tmpC, dst: runtimeC);
			replaceFileAtomically(src: tmpO, dst: runtimeO);
			local Int is rtMs: Process:clockMs() - rtT0;
			report:substep(label: 'runtime cache rebuilt (spec_runtime.o)', detail: "{{rtMs}}ms");
		} else {
			report:substep(label: 'runtime cache hit (spec_runtime.o)', detail: 'cached');
		}
		return runtimeO;
	}

	local Function is appendCommonLinkFlags(
		Array of String is args,
		Array of String is llOsFlags,
		Boolean is usesWindow,
		String is extraLinkArg,
		Boolean is debugMode,
		Boolean is withSections
	){
		llOsFlags:each(action: local Function(String is fl){ args:add(item: fl); });
		if { Process:osName() == 'windows' } then {
			args:add(item: '-Wl,--stack,16777216');
			if { usesWindow } then { args:add(item: '-mwindows'); }
		}
		if { extraLinkArg != '' } then { args:add(item: extraLinkArg); }
		if { debugMode } then {
			args:add(item: '-g');
		} else if { Process:osName() != 'windows' } then {
			if { withSections } then {
				args:add(item: '-ffunction-sections');
				args:add(item: '-fdata-sections');
			}
			local String is gcFlag: if({ Process:osName() == 'macos' }, { '-Wl,-dead_strip' }, { '-Wl,--gc-sections' });
			args:add(item: gcFlag);
		}
	}

	local Function of String is resolveOptFlag(Cli is cli, Boolean is debugMode){
		local String is raw: cli:getString(name: 'opt'):trim();
		if { raw == '' } then {
			return if({ debugMode }, { '-O0' }, { '-Og' });
		}
		if { raw:startsWith(prefix: '-O') } then {
			raw: raw:substring(start: 2, end: raw:length());
		} else {
			if { raw:startsWith(prefix: 'O') } then {
				raw: raw:substring(start: 1, end: raw:length());
			}
		}
		if { raw == '0' || raw == '1' || raw == '2' || raw == '3' || raw == 's' || raw == 'z' || raw == 'g' } then {
			return "-O{{raw}}";
		}
		Stderr:line("Error: Invalid --opt level '{{raw}}' (expected one of: 0, 1, 2, 3, s, z, g).");
		return '';
	}

	local Function of Boolean is replaceFileAtomically(String is src, String is dst){
		if { fileRename(src: src, dst: dst) } then {
			return true;
		}
		fileRemove(path: src);
		return false;
	}

	local Function of String is normMatchPath(String is rawPath){
		if { rawPath == '' } then { return ''; }
		local String is clean: Uri:cleanPath(rawPath: rawPath);
		if { Process:osName() == 'windows' } then {
			return clean:toLower();
		}
		return clean;
	}

	local Function of Boolean is hasThinLtoLinker(){
		local String is os: Process:osName();
		if { os == 'macos' } then { return true; }
		local String is pathEnv: Process:getEnv(key: 'PATH', default: '');
		local String is sep: if({ os == 'windows' }, { ';' }, { ':' });
		local String is binName: if({ os == 'windows' }, { 'ld.lld.exe' }, { 'ld.lld' });
		local Array of String is dirs: pathEnv:split(delimiter: sep);
		local Boolean is found: false;
		each dirs { (String is rawDir)
			local String is d: rawDir:sReplaceAll(search: '"', replacement: '');
			if { !found && d != '' && fileExists(path: "{{d}}/{{binName}}") } then {
				found: true;
			}
		}
		return found;
	}

	local Function is appendThinLtoLinkFlags(Array of String is args){
		args:add(item: '-flto=thin');
		local String is ltoCache: "{{PackageCacheKey:irCacheDir()}}/thinlto";
		Dir:makeDirAll(path: ltoCache);
		if { Process:osName() == 'macos' } then {
			args:add(item: "-Wl,-cache_path_lto,{{ltoCache}}");
		} else {
			args:add(item: '-fuse-ld=lld');
			args:add(item: "-Wl,--thinlto-cache-dir={{ltoCache}}");
		}
	}

	local Function of String is writeLinkResponseFile(Array of String is objPaths, String is tag){
		local Array of String is lines: Array();
		each objPaths { (String is rawP)
			if { rawP != '' } then {
				local String is esc: rawP:sReplaceAll(search: "\\", replacement: "\\\\"):sReplaceAll(search: '"', replacement: '\\"');
				lines:add(item: "\"{{esc}}\"");
			}
		}
		local String is rspPath: "{{Uri:systemTempDir()}}/_spec_link_{{tag}}.rsp";
		if { fileWrite(path: rspPath, content: lines:join(separator: "\n")) } then {
			return rspPath;
		}
		return '';
	}

	local Function of Int is compileShardsWithClang(
		Array of String is shardLlPaths,
		String is runtimeO,
		String is outputPath,
		String is optFlag,
		Boolean is useThinLto,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Boolean is usesWindow,
		String is extraLinkArg,
		Array of String is extraLinkObjs,
		Array of String is llOsFlags,
		ThreadScope is scope,
		CompilationReport is report,
		[LibCacheSlice] is saveLibSlices: []
	){
		local Int is ccT0: Process:clockMs();
		local Array of String is shardObjPaths: Array();
		local [Task of Int] is ccTasks: [];
		local Int is ci: 0;
		while { ci < shardLlPaths:length() } {
			local String is sLl: shardLlPaths:get(index: ci, default: '');
			local String is sObj: "{{sLl}}.o";
			shardObjPaths:add(item: sObj);
			local Array of String is cArgs: Array([optFlag, '-Wno-override-module', '-c', sLl, '-o', sObj]);
			if { !debugMode && Process:osName() != 'windows' } then {
				cArgs:add(item: '-ffunction-sections');
				cArgs:add(item: '-fdata-sections');
			}
			if { nativeCpu } then { cArgs:add(item: '-march=native'); }
			if { debugMode } then { cArgs:add(item: '-g'); }
			if { useThinLto } then { cArgs:add(item: '-flto=thin'); }
			local >>Array of String<< is cArgsQ: ();
			cArgsQ:push(item: cArgs);
			local >>CompilationReport<< is repQ: ();
			repQ:push(item: report);
			local Int is sIdx: ci + 1;
			local Int is sTot: shardLlPaths:length();
			local Task of Int is ct: scope:spawnTyped(task: local Function of Int(){
				local CompilationReport is rep: repQ:pop(default: CompilationReport());
				local Array of String is a: cArgsQ:pop(default: Array());
				local String is llp: a:get(index: 3, default: '');
				local Int is st0: Process:clockMs();
				rep:shard(phase: 'clang', index: sIdx, total: sTot, path: llp, status: 'start');
				local Int is rc: Driver:execClang(cArgs: a, report: rep);
				local Int is sMs: Process:clockMs() - st0;
				rep:shard(phase: 'clang', index: sIdx, total: sTot, path: llp, status: if({ rc == 0 }, { 'done' }, { 'failed' }), ms: sMs);
				return rc;
			});
			ccTasks:push(item: ct);
			ci++;
		}
		local Int is llStat: 0;
		times ccTasks:length() { (Int is wi)
			local Int is stCode: ccTasks:get(index: wi):await();
			if { stCode != 0 && llStat == 0 } then { llStat: stCode; }
		}
		shardLlPaths:each(action: local Function(String is sp){
			fileRemove(path: sp);
		});
		local Int is objMs: Process:clockMs() - ccT0;
		report:substep(label: "compiled {{shardLlPaths:length()}} LLVM shard(s) with clang {{optFlag}}", detail: "{{objMs}}ms");
		if { llStat == 0 } then {
			local Int is linkT0: Process:clockMs();
			local Array of String is linkObjs: Array();
			shardObjPaths:each(action: local Function(String is op){ linkObjs:add(item: op); });
			extraLinkObjs:each(action: local Function(String is obj){ if { obj != '' } then { linkObjs:add(item: obj); } });
			linkObjs:add(item: runtimeO);
			local Array of String is linkArgs: Array();
			local String is linkRspPath: '';
			if { linkObjs:length() >= 16 } then {
				linkRspPath: writeLinkResponseFile(objPaths: linkObjs, tag: "{{Process:getPid()}}_{{Process:clockMs()}}");
			}
			if { linkRspPath != '' } then {
				linkArgs:add(item: "@{{linkRspPath}}");
			} else {
				linkObjs:each(action: local Function(String is lo){ linkArgs:add(item: lo); });
			}
			linkArgs:add(item: '-o');
			linkArgs:add(item: outputPath);
			if { Process:osName() != 'windows' } then { linkArgs:add(item: '-pthread'); }
			linkArgs:add(item: '-lm');
			appendCommonLinkFlags(
				args: linkArgs, llOsFlags: llOsFlags, usesWindow: usesWindow,
				extraLinkArg: extraLinkArg, debugMode: debugMode, withSections: false
			);
			if { useThinLto } then { appendThinLtoLinkFlags(args: linkArgs); }
			llStat: Driver:execClang(cArgs: linkArgs, report: report);
			if { linkRspPath != '' } then { fileRemove(path: linkRspPath); }
			local Int is linkMs: Process:clockMs() - linkT0;
			report:substep(label: "linked native binary -> {{outputPath}}", detail: "{{linkMs}}ms");
		}
		if { llStat == 0 && debugMode && Process:osName() == 'macos' } then {
			Process:execute(command: 'dsymutil', args: Array([outputPath]));
		}
		if { llStat == 0 && saveLibSlices:length() > 0 } then {
			Dir:makeDirAll(path: PackageCacheKey:irCacheDir());
			local String is tmpTag: "{{Process:getPid()}}_{{Process:clockMs()}}";
			each saveLibSlices { (LibCacheSlice is sl)
				saveLibCacheSlice(sl: sl, tmpTag: tmpTag);
			}
		}
		shardObjPaths:each(action: local Function(String is op){
			fileRemove(path: op);
		});
		return llStat;
	}

	local Function is saveLibCacheSlice(LibCacheSlice is sl, String is tmpTag){
		if { sl:saveObjs:length() == 0 || sl:saveObjs:length() != sl:saveLls:length() } then { return; }
		if { sl:saveMetaPath != '' && fileExists(path: sl:saveMetaPath) } then { return; }
		local Boolean is allSaved: true;
		local [String] is stagedTmps: [];
		local [String] is savedObjs: [];
		range 0 sl:saveObjs:length() { (Int is si)
			if { allSaved } then {
				local String is dstObj: sl:saveObjs:get(index: si);
				local String is srcObj: "{{sl:saveLls:get(index: si)}}.o";
				local String is tmpObj: "{{dstObj}}.tmp.{{tmpTag}}";
				local String is objBytes: File:fileReadResult(path: srcObj):unwrapOr(default: '');
				if { objBytes:length() > 0 && fileWrite(path: tmpObj, content: objBytes) } then {
					stagedTmps:push(item: tmpObj);
				} else {
					fileRemove(path: tmpObj);
					allSaved: false;
				}
			}
		}
		if { !allSaved } then {
			each stagedTmps { (String is tp) fileRemove(path: tp); }
			return;
		}
		if { sl:saveMetaPath != '' && fileExists(path: sl:saveMetaPath) } then {
			each stagedTmps { (String is tp) fileRemove(path: tp); }
			return;
		}
		range 0 sl:saveObjs:length() { (Int is si)
			if { allSaved } then {
				local String is dstObj: sl:saveObjs:get(index: si);
				local String is tmpObj: stagedTmps:get(index: si);
				if { replaceFileAtomically(src: tmpObj, dst: dstObj) } then {
					savedObjs:push(item: dstObj);
				} else {
					allSaved: false;
				}
			} else {
				fileRemove(path: stagedTmps:get(index: si));
			}
		}
		if { !allSaved } then {
			if { sl:saveMetaPath == '' || !fileExists(path: sl:saveMetaPath) } then {
				each savedObjs { (String is ob) fileRemove(path: ob); }
			}
			return;
		}
		if { sl:saveMetaPath != '' && sl:saveMetaData != '' } then {
			local String is tmpMeta: "{{sl:saveMetaPath}}.tmp.{{tmpTag}}";
			if { fileWrite(path: tmpMeta, content: sl:saveMetaData) } then {
				if { replaceFileAtomically(src: tmpMeta, dst: sl:saveMetaPath) } then {
					writeSliceCacheMarkers(sl: sl, tmpTag: tmpTag);
				}
			} else {
				fileRemove(path: tmpMeta);
			}
		}
	}

	local Function is writeSliceCacheMarkers(LibCacheSlice is sl, String is tmpTag){
		each sl:sourcePaths { (String is sp)
			if { builtPendingSpeciPaths:has(key: sp) } then {
				local String is spDst: builtPendingSpeciPaths:get(key: sp, default: '');
				local String is spBlob: builtPendingSpeciBlobs:get(key: sp, default: '');
				if { spDst != '' && spBlob != '' && !fileExists(path: spDst) } then {
					local String is tmpSp: "{{spDst}}.tmp.{{tmpTag}}";
					if { fileWrite(path: tmpSp, content: spBlob) } then {
						replaceFileAtomically(src: tmpSp, dst: spDst);
					} else {
						fileRemove(path: tmpSp);
					}
				}
			}
		}
	}

	local Function is captureLibrarySpeciBlobs(
		ProgramNode is program,
		TypeChecker is tc,
		[String] is libDirs,
		Map of String is pendingKeys,
		String is astDir
	){
		local [String] is libPrefixes: [];
		each libDirs { (String is rawDir)
			local String is clean: normMatchPath(rawPath: rawDir);
			while { clean:length() > 1 && clean:endsWith(suffix: '/') } {
				clean: clean:substring(start: 0, end: clean:length() - 1);
			}
			if { clean != '' } then { libPrefixes:push(item: "{{clean}}/"); }
		}
		local Map of Boolean is blockedFiles: Map();
		each program:classes { (ClassInfo is cls0)
			if { cls0:sourceFile != '' && !cls0:isSpecializedGeneric && (cls0:typeParams:length() > 0 || hasGenericMethodCls(cls: cls0)) } then {
				blockedFiles:set(key: cls0:sourceFile, value: true);
			}
		}
		local Map of String is eligibleKeys: Map();
		local Map of [ClassInfo] is byFile: Map();
		each program:classes { (ClassInfo is cls)
			local String is sf: cls:sourceFile;
			local Boolean is eligibleCls: sf != '' && !cls:bodiesOmitted && !cls:isAnonymous
				&& !cls:isSpecializedGeneric && !blockedFiles:has(key: sf) && pendingKeys:has(key: sf);
			if { eligibleCls } then {
				local String is normSf: normMatchPath(rawPath: sf);
				local Boolean is isLib: normSf:startsWith(prefix: 'stdlib/src/base/') || normSf:contains(needle: '/stdlib/src/base/');
				if { !isLib } then {
					each libPrefixes { (String is lp)
						if { normSf:startsWith(prefix: lp) } then { isLib: true; }
					}
				}
				if { isLib } then {
					eligibleKeys:set(key: sf, value: pendingKeys:get(key: sf, default: ''));
					if { !byFile:has(key: sf) } then { byFile:set(key: sf, value: []); }
					byFile:get(key: sf, default: []):push(item: cls);
				}
			}
		}
		local Array of String is files: eligibleKeys:keys();
		if { files:length() == 0 } then { return; }
		Sort:sortStrings(values: files);
		tc:cacheMethodPurities(program: program, fileKeys: eligibleKeys);
		local AstBinaryCodec is codec: ();
		each files { (String is fp)
			local String is fKey: eligibleKeys:get(key: fp, default: '');
			local String is dst: "{{astDir}}/{{fKey}}.speci";
			if { !fileExists(path: dst) } then {
				local [ClassInfo] is fClasses: byFile:get(key: fp, default: []);
				if { fClasses:length() > 0 } then {
					builtPendingSpeciPaths:set(key: fp, value: dst);
					builtPendingSpeciBlobs:set(key: fp, value: codec:encodeClasses(classes: fClasses, includeMethodBodies: false));
				}
			}
		}
	}

	local Function of String is sanitizeClsKey(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		local String is topName: cls:name;
		if { cls:outerName != '' } then {
			local Int is colIdx: cls:outerName:indexOf(search: ':', default: -1);
			topName: if({ colIdx > 0 }, { cls:outerName:substring(start: 0, end: colIdx) }, { cls:outerName });
		}
		local String is raw: if({ ns != '' }, { "{{ns}}:{{topName}}" }, { topName });
		local Array of String is parts: Array();
		times raw:length() { (Int is i)
			local Int is b: raw:byteAt(index: i);
			local Boolean is isAlnum: (b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122) || b == 95;
			if { isAlnum } then {
				parts:add(item: raw:substring(start: i, end: i + 1));
			} else {
				parts:add(item: '_');
			}
		}
		return parts:join(separator: '');
	}

	local Function of Boolean is typeHasSingleUpperVar(Type is root){
		local Array of Type is stack: Array([root]);
		while { stack:length() > 0 } {
			local Type is t: stack:pop();
			if { t:name:length() == 1 } then {
				local Int is b: t:name:byteAt(index: 0);
				if { b >= 65 && b <= 90 } then { return true; }
			}
			times t:params:length() { (Int is pi) stack:add(item: t:params:get(index: pi)); }
			if { t:hasFnParams } then {
				times t:fnParams:length() { (Int is fi) stack:add(item: t:fnParams:get(index: fi)); }
			}
		}
		return false;
	}

	local Function of Boolean is hasGenericMethodCls(ClassInfo is cls){
		local Boolean is found: false;
		each cls:members { (Member is m)
			if { !found && m:kind == MemberKind:METHOD } then {
				if { m:explicitTypeParams:length() > 0 || typeHasSingleUpperVar(root: m:memberType) } then {
					found: true;
				} else {
					each m:params { (Parameter is p)
						if { !found && typeHasSingleUpperVar(root: p:paramType) } then { found: true; }
					}
				}
			}
		}
		return found;
	}

	local Function of Int is prepareLibTypecheckCache(
		ProgramNode is program,
		Loader is loader,
		[String] is libDirs,
		String is compFp,
		String is libCacheFlags,
		ThreadScope is scope,
		Int is threads,
		Map of Boolean is verifiedLibPaths: Map()
	){
		local [String] is tierPrefixes: [''];
		each libDirs { (String is rawDir)
			local String is clean: normMatchPath(rawPath: rawDir);
			while { clean:length() > 1 && clean:endsWith(suffix: '/') } {
				clean: clean:substring(start: 0, end: clean:length() - 1);
			}
			if { clean != '' } then {
				tierPrefixes:push(item: "{{clean}}/");
			}
		}
		local String is irDir: PackageCacheKey:irCacheDir();
		local Int is skipped: 0;
		local [String] is reparsePaths: [];
		local Map of Boolean is seenReparse: Map();
		local Map of [ClassInfo] is abiClassesByPkg: Map();
		local Map of [ClassInfo] is skipTcByPkg: Map();
		local Map of [String] is pathsByPkg: Map();
		local Map of [String] is omittedByPkg: Map();
		local Map of Map of Boolean is seenByPkg: Map();
		local Array of String is pkgNames: Array();
		local ClassAbiHash is abiHasher: ();
		abiHasher:prepare(classes: program:classes);
		each program:classes { (ClassInfo is cls)
			if { cls:sourceFile != '' && !cls:isSpecializedGeneric && !cls:isAnonymous } then {
				if { cls:bodiesOmitted && hasGenericMethodCls(cls: cls) && !seenReparse:has(key: cls:sourceFile) } then {
					seenReparse:set(key: cls:sourceFile, value: true);
					reparsePaths:push(item: cls:sourceFile);
				}
				local String is sf: normMatchPath(rawPath: cls:sourceFile);
				local Boolean is isLib: sf:startsWith(prefix: 'stdlib/src/base/') || sf:contains(needle: '/stdlib/src/base/');
				if { !isLib && tierPrefixes:length() > 1 } then {
					range 1 tierPrefixes:length() { (Int is lti)
						if { !isLib && sf:startsWith(prefix: tierPrefixes:get(index: lti)) } then { isLib: true; }
					}
				}
				if { isLib } then {
					local String is cName: "cls_{{sanitizeClsKey(cls: cls)}}";
					if { !abiClassesByPkg:has(key: cName) } then {
						abiClassesByPkg:set(key: cName, value: []);
						skipTcByPkg:set(key: cName, value: []);
						pathsByPkg:set(key: cName, value: []);
						omittedByPkg:set(key: cName, value: []);
						seenByPkg:set(key: cName, value: Map());
						pkgNames:add(item: cName);
					}
					if { cls:typeParams:length() == 0 } then {
						abiClassesByPkg:get(key: cName, default: []):push(item: cls);
						if { !hasGenericMethodCls(cls: cls) && !verifiedLibPaths:has(key: sf) } then {
							skipTcByPkg:get(key: cName, default: []):push(item: cls);
						}
					}
					if { (cls:bodiesOmitted && !seenReparse:has(key: cls:sourceFile)) && !hasGenericMethodCls(cls: cls) } then {
						omittedByPkg:get(key: cName, default: []):push(item: cls:sourceFile);
					}
					if { cls:bodiesOmitted && hasGenericMethodCls(cls: cls) && !seenReparse:has(key: cls:sourceFile) } then {
						seenReparse:set(key: cls:sourceFile, value: true);
						reparsePaths:push(item: cls:sourceFile);
					}
					local Map of Boolean is seenP: seenByPkg:get(key: cName, default: Map());
					if { !seenP:has(key: cls:sourceFile) } then {
						seenP:set(key: cls:sourceFile, value: true);
						pathsByPkg:get(key: cName, default: []):push(item: cls:sourceFile);
					}
				} else {
					if { cls:bodiesOmitted && !seenReparse:has(key: cls:sourceFile) } then {
						seenReparse:set(key: cls:sourceFile, value: true);
						reparsePaths:push(item: cls:sourceFile);
					}
				}
			}
		}
		Sort:sortStrings(values: pkgNames);
		local [String] is jobNames: [];
		local [String] is jobPathsJoined: [];
		local [String] is jobLayouts: [];
		each pkgNames { (String is cName)
			local [ClassInfo] is abiClasses: abiClassesByPkg:get(key: cName, default: []);
			local [String] is tPaths: pathsByPkg:get(key: cName, default: []);
			if { tPaths:length() > 0 && abiClasses:length() > 0 } then {
				jobNames:push(item: cName);
				jobPathsJoined:push(item: Array(tPaths):join(separator: "\n"));
				jobLayouts:push(item: abiHasher:hashClassGroup(clsName: cName, clsGroup: abiClasses));
			}
		}
		local Map of Boolean is hitByPkg: Map();
		local Int is nJobs: jobNames:length();
		if { threads > 1 && nJobs >= 8 } then {
			probeLibCacheKeysParallel(
				jobNames: jobNames, jobLayouts: jobLayouts, jobPathsJoined: jobPathsJoined,
				compFp: compFp, libCacheFlags: libCacheFlags, irDir: irDir,
				scope: scope, threads: threads, hitByPkg: hitByPkg
			);
		} else {
			range 0 nJobs { (Int is ji)
				local String is jName: jobNames:get(index: ji);
				local [String] is tPaths: pathsByPkg:get(key: jName, default: []);
				local String is cKey: PackageCacheKey:computePackageKey(
					compilerId: compFp, flagsKey: libCacheFlags,
					pkgName: jName, sourcePaths: tPaths,
					layoutHash: jobLayouts:get(index: ji)
				);
				builtPrecomputedLibKeys:set(key: jName, value: cKey);
				hitByPkg:set(key: jName, value: verifySavedMetaAndObjs(metaPath: "{{irDir}}/{{jName}}_{{cKey}}.meta"));
			}
		}
		each jobNames { (String is cName)
			local [ClassInfo] is tClasses: skipTcByPkg:get(key: cName, default: []);
			local [String] is tOmittedPaths: omittedByPkg:get(key: cName, default: []);
			if { hitByPkg:get(key: cName, default: false) } then {
				each tClasses { (ClassInfo is tcCls)
					tcCls:skipBodyCheck: true;
					skipped: skipped + 1;
				}
			} else {
				each tOmittedPaths { (String is op)
					if { !seenReparse:has(key: op) } then {
						seenReparse:set(key: op, value: true);
						reparsePaths:push(item: op);
					}
				}
			}
		}
		if { reparsePaths:length() > 0 } then {
			loader:reparseOmittedFiles(program: program, paths: reparsePaths, scope: scope, threads: threads);
		}
		return skipped;
	}

	local Function is probeLibCacheKeysParallel(
		[String] is jobNames,
		[String] is jobLayouts,
		[String] is jobPathsJoined,
		String is compFp,
		String is libCacheFlags,
		String is irDir,
		ThreadScope is scope,
		Int is threads,
		Map of Boolean is hitByPkg
	){
		local Int is nJobs: jobNames:length();
		local >>String<< is jobQ: ();
		local >>String<< is resQ: ();
		range 0 nJobs { (Int is ji)
			jobQ:push(item: "{{jobNames:get(index: ji)}}\t{{jobLayouts:get(index: ji)}}\t{{jobPathsJoined:get(index: ji)}}");
		}
		local Int is nWorkers: if({ threads < nJobs }, { threads }, { nJobs });
		local Array of Task is tasks: Array();
		times nWorkers { (Int is _wi)
			local Task is tk: scope:spawn(task: local Function(){
				local PackageCacheKey is pk: ();
				local IrBinaryCodec is bc: ();
				local Map of String is shaCache: Map();
				local Boolean is running: true;
				while { running } {
					local String is item: '';
					local Boolean is got: jobQ:tryPop(local Function(String is v){ item: v; });
					if { !got || item == '' } then {
						running: false;
					} else {
						resQ:push(item: Driver:probeOneLibCacheJob(
							item: item, compFp: compFp, libCacheFlags: libCacheFlags,
							irDir: irDir, pk: pk, bc: bc, shaCache: shaCache
						));
					}
				}
			});
			tasks:add(item: tk);
		}
		scope:awaitAll(group: tasks);
		times nJobs { (Int is _ri)
			local String is rItem: '';
			resQ:tryPop(local Function(String is v){ rItem: v; });
			if { rItem != '' } then {
				local Int is r1: rItem:indexOf(search: "\t", default: -1);
				local Int is r2: rItem:indexOfFrom(search: "\t", from: r1 + 1, default: -1);
				local String is rName: rItem:substring(start: 0, end: r1);
				local String is rKey: rItem:substring(start: r1 + 1, end: r2);
				local Boolean is rOk: rItem:substring(start: r2 + 1, end: rItem:length()) == '1';
				builtPrecomputedLibKeys:set(key: rName, value: rKey);
				hitByPkg:set(key: rName, value: rOk);
			}
		}
	}

	held local Function of Boolean is verifySpecDeps(
		[String] is specDeps,
		String is irDir,
		PackageCacheKey is pk,
		IrBinaryCodec is bc,
		Map of String is shaCache,
		Map of Boolean is visited: Map()
	){
		local Boolean is ok: true;
		each specDeps { (String is depRec)
			if { ok } then {
				ok: Driver:verifyOneSpecDep(
					depRec: depRec, irDir: irDir, pk: pk, bc: bc, shaCache: shaCache, visited: visited
				);
			}
		}
		return ok;
	}

	held local Function of Boolean is verifyOneSpecDep(
		String is depRec,
		String is irDir,
		PackageCacheKey is pk,
		IrBinaryCodec is bc,
		Map of String is shaCache,
		Map of Boolean is visited
	){
		local Int is t1: depRec:indexOf(search: "\t", default: -1);
		local Int is t2: if({ t1 > 0 }, { depRec:indexOfFrom(search: "\t", from: t1 + 1, default: -1) }, { -1 });
		local Int is t3: if({ t2 > t1 }, { depRec:indexOfFrom(search: "\t", from: t2 + 1, default: -1) }, { -1 });
		if { t1 <= 0 || t2 <= t1 + 1 } then { return false; }
		local String is depName: depRec:substring(start: 0, end: t1);
		local String is depKey: depRec:substring(start: t1 + 1, end: t2);
		local String is tplPath: if({ t3 > t2 }, { depRec:substring(start: t2 + 1, end: t3) }, { '' });
		local String is tplSha: if({ t3 > t2 }, { depRec:substring(start: t3 + 1, end: depRec:length()) }, { '' });
		local String is depId: "{{depName}}_{{depKey}}";
		if { visited:has(key: depId) } then { return true; }
		visited:set(key: depId, value: true);
		if { tplPath != '' } then {
			local String is curSha: '';
			if { shaCache:has(key: tplPath) } then {
				curSha: shaCache:get(key: tplPath, default: '');
			} else {
				curSha: pk:fileSha256(path: tplPath);
				shaCache:set(key: tplPath, value: curSha);
			}
			if { curSha == '' || curSha != tplSha } then { return false; }
		}
		local String is mPath: "{{irDir}}/{{depId}}.meta";
		if { !File:fileExists(path: mPath) } then { return false; }
		local String is raw: File:fileRead(path: mPath, default: '');
		local [String] is subDeps: [];
		local Int is nSh: if({ raw != '' }, { bc:peekStdlibMetaHeader(data: raw, specDepsOut: subDeps) }, { 0 });
		if { nSh < 1 } then { return false; }
		local Boolean is objsOk: true;
		range 0 nSh { (Int is si)
			if { !File:fileExists(path: "{{irDir}}/{{depId}}_{{si}}.o") } then { objsOk: false; }
		}
		if { !objsOk } then { return false; }
		if { subDeps:length() > 0 } then {
			return Driver:verifySpecDeps(specDeps: subDeps, irDir: irDir, pk: pk, bc: bc, shaCache: shaCache, visited: visited);
		}
		return true;
	}

	held local Function of String is probeOneLibCacheJob(
		String is item,
		String is compFp,
		String is libCacheFlags,
		String is irDir,
		PackageCacheKey is pk,
		IrBinaryCodec is bc,
		Map of String is shaCache
	){
		local Int is t1: item:indexOf(search: "\t", default: -1);
		local Int is t2: item:indexOfFrom(search: "\t", from: t1 + 1, default: -1);
		local String is jName: item:substring(start: 0, end: t1);
		local String is jLayout: item:substring(start: t1 + 1, end: t2);
		local String is jPathsRaw: item:substring(start: t2 + 1, end: item:length());
		local [String] is jPaths: [];
		each jPathsRaw:lines() { (String is jp)
			if { jp != '' } then { jPaths:push(item: jp); }
		}
		local String is jKey: pk:computePackageKey(
			compilerId: compFp, flagsKey: libCacheFlags,
			pkgName: jName, sourcePaths: jPaths, layoutHash: jLayout
		);
		local String is mPath: "{{irDir}}/{{jName}}_{{jKey}}.meta";
		local Boolean is ok: false;
		if { File:fileExists(path: mPath) } then {
			local String is raw: File:fileRead(path: mPath, default: '');
			local [String] is sDeps: [];
			local Int is nSh: if({ raw != '' }, { bc:peekStdlibMetaHeader(data: raw, specDepsOut: sDeps) }, { 0 });
			if { nSh >= 1 } then {
				local String is stem: mPath:substring(start: 0, end: mPath:length() - 5);
				ok: true;
				range 0 nSh { (Int is si)
					if { !File:fileExists(path: "{{stem}}_{{si}}.o") } then { ok: false; }
				}
				if { ok && sDeps:length() > 0 } then {
					ok: Driver:verifySpecDeps(specDeps: sDeps, irDir: irDir, pk: pk, bc: bc, shaCache: shaCache);
				}
			}
		}
		local String is okStr: if({ ok }, { '1' }, { '0' });
		return "{{jName}}\t{{jKey}}\t{{okStr}}";
	}

	local Function of Boolean is verifySavedMetaAndObjs(String is metaPath){
		if { metaPath == '' || !metaPath:endsWith(suffix: '.meta') || !fileExists(path: metaPath) } then {
			return false;
		}
		local String is raw: fileRead(path: metaPath, default: '');
		local [String] is sDeps: [];
		local Int is nShards: if({ raw != '' }, { IrBinaryCodec:peekStdlibMetaHeader(data: raw, specDepsOut: sDeps) }, { 0 });
		if { nShards < 1 } then { return false; }
		local String is stem: metaPath:substring(start: 0, end: metaPath:length() - 5);
		local Boolean is ok: true;
		range 0 nShards { (Int is si)
			if { !fileExists(path: "{{stem}}_{{si}}.o") } then { ok: false; }
		}
		if { ok && sDeps:length() > 0 } then {
			local PackageCacheKey is pk: ();
			local IrBinaryCodec is bc: ();
			local Map of String is shaCache: Map();
			ok: Driver:verifySpecDeps(specDeps: sDeps, irDir: PackageCacheKey:irCacheDir(), pk: pk, bc: bc, shaCache: shaCache);
		}
		return ok;
	}

	local Function of Int is compileSingleWithClang(
		String is tempLlPath,
		String is emitLlvmPath,
		String is runtimeO,
		String is outputPath,
		String is optFlag,
		Boolean is useThinLto,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Boolean is usesWindow,
		String is extraLinkArg,
		Array of String is extraLinkObjs,
		Array of String is llOsFlags
	){
		local String is tempObjPath: "{{tempLlPath}}.o";
		local Array of String is cArgs: Array([optFlag, '-Wno-override-module', '-c', tempLlPath, '-o', tempObjPath]);
		if { !debugMode && Process:osName() != 'windows' } then {
			cArgs:add(item: '-ffunction-sections');
			cArgs:add(item: '-fdata-sections');
		}
		if { nativeCpu } then { cArgs:add(item: '-march=native'); }
		if { debugMode } then { cArgs:add(item: '-g'); }
		if { useThinLto } then { cArgs:add(item: '-flto=thin'); }
		local Int is llStat: Process:execute(command: 'clang', args: cArgs);
		if { emitLlvmPath == '' } then { fileRemove(path: tempLlPath); }
		if { llStat == 0 } then {
			local Array of String is linkObjs: Array([tempObjPath]);
			extraLinkObjs:each(action: local Function(String is obj){ if { obj != '' } then { linkObjs:add(item: obj); } });
			linkObjs:add(item: runtimeO);
			local Array of String is linkArgs: Array();
			local String is linkRspPath: '';
			if { linkObjs:length() >= 16 } then {
				linkRspPath: writeLinkResponseFile(objPaths: linkObjs, tag: "{{Process:getPid()}}_{{Process:clockMs()}}");
			}
			if { linkRspPath != '' } then {
				linkArgs:add(item: "@{{linkRspPath}}");
			} else {
				linkObjs:each(action: local Function(String is lo){ linkArgs:add(item: lo); });
			}
			linkArgs:add(item: '-o');
			linkArgs:add(item: outputPath);
			if { Process:osName() != 'windows' } then { linkArgs:add(item: '-pthread'); }
			linkArgs:add(item: '-lm');
			appendCommonLinkFlags(
				args: linkArgs, llOsFlags: llOsFlags, usesWindow: usesWindow,
				extraLinkArg: extraLinkArg, debugMode: debugMode, withSections: true
			);
			if { useThinLto } then { appendThinLtoLinkFlags(args: linkArgs); }
			llStat: Process:execute(command: 'clang', args: linkArgs);
			if { linkRspPath != '' } then { fileRemove(path: linkRspPath); }
		}
		if { llStat == 0 && debugMode && Process:osName() == 'macos' } then {
			Process:execute(command: 'dsymutil', args: Array([outputPath]));
		}
		fileRemove(path: tempObjPath);
		return llStat;
	}

	local Function of Cli is parseDriverCli(Map of String is args){
		local Cli is cli: ();
		if { cli:options:length() <= 1 } then {
			local String is cliFb: '';
			local String is compDir: ToolchainConfig:resolveCompilerDir(projectDir: '');
			if { compDir != '' } then {
				local String is tcCli: "{{compDir}}/base/compiler/driver/cli.json";
				if { fileExists(path: tcCli) } then { cliFb: tcCli; }
			}
			if { cliFb == '' } then { cliFb: 'compiler/src/base/compiler/driver/cli.json'; }
			if { fileExists(path: cliFb) } then { cli:loadSchema(jsonText: fileRead(path: cliFb, default: '')); }
		}
		cli:parseOrExitMap(args: args, failStatus: 2);
		return cli;
	}

	local Function is collectSourceDirs(Cli is cli, Array of String is sourceDirs, [String] is libDirs){
		local Function is addRaw: local Function(String is raw, Boolean is alsoLib){
			if { raw != '' } then {
				raw:split(delimiter: "\n"):each(action: local Function(String is line){
					line:split(delimiter: ','):each(action: local Function(String is item){
						local String is trimmed: item:trim();
						if { trimmed != '' } then {
							sourceDirs:add(item: trimmed);
							if { alsoLib } then { libDirs:push(item: trimmed); }
						}
					});
				});
			}
		};
		addRaw(raw: cli:getString(name: 'source-dir'), alsoLib: false);
		addRaw(raw: cli:getString(name: 'source-dirs'), alsoLib: false);
		addRaw(raw: cli:getString(name: 'lib-dir'), alsoLib: true);
		if { !ToolchainConfig:hasStdlibDir(sourceDirs: sourceDirs) } then {
			local String is stdlibDir: ToolchainConfig:resolveStdlibDir(projectDir: '.');
			if { stdlibDir != '' } then { sourceDirs:add(item: stdlibDir); }
		}
		local Boolean is hasComp: false;
		each sourceDirs { (String is sd)
			if { ToolchainConfig:isCompilerDir(dir: sd) } then { hasComp: true; }
		}
		if { !hasComp } then {
			local String is compDir: ToolchainConfig:resolveCompilerDir(projectDir: '.');
			if { compDir != '' } then { sourceDirs:add(item: compDir); }
		}
	}

	held local Function of Int is execClang(Array of String is cArgs, CompilationReport is report){
		if { !report:jsonMode } then {
			return Process:execute(command: 'clang', args: cArgs);
		}
		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: 'clang', args: cArgs) } then {
			report:diagnostic(severity: 'error', source: 'clang', code: '', file: '', lineNum: 0, col: 0, message: 'Failed to spawn clang', formatted: 'Failed to spawn clang');
			return 1;
		}
		local String is errBuf: '';
		while { pipe:isAlive() } {
			if { report:isCancelled() } then {
				pipe:close();
				return 130;
			}
			local String is errChunk: pipe:readErrChunk(maxBytes: 4096);
			if { errChunk != '' } then { errBuf: "{{errBuf}}{{errChunk}}"; }
			local String is _outChunk: pipe:readChunk(maxBytes: 4096);
			if { errChunk == '' } then { Process:sleep(milliseconds: 5); }
		}
		local String is remErr: pipe:readErrChunk(maxBytes: 16384);
		if { remErr != '' } then { errBuf: "{{errBuf}}{{remErr}}"; }
		local Int is rc: pipe:exitCode();
		pipe:close();
		if { rc != 0 && errBuf:trim() != '' } then {
			report:diagnostic(severity: 'error', source: 'clang', code: '', file: '', lineNum: 0, col: 0, message: errBuf:trim(), formatted: errBuf:trim());
		}
		return if({ rc >= 0 }, { rc }, { 1 });
	}

	local Function of Boolean is reportLoaderErrors(Loader is loader, CompilationReport is report){
		local [Error] is diagErrors: loader:getDiagnosticErrors();
		if { diagErrors:length() == 0 && loader:getParseErrors():length() == 0 } then {
			return false;
		}
		local Boolean is useColor: Ansi:isTty() && !report:jsonMode;
		if { diagErrors:length() > 0 } then {
			each diagErrors { (Error is err)
				report:diagnostic(
					severity: 'error',
					source: 'loader',
					code: err:getCode():value(),
					file: err:getLocation():getFile(),
					lineNum: err:getLocation():getLine(),
					col: err:getLocation():getCol(),
					message: err:getMessage(),
					formatted: err:format(color: useColor)
				);
			}
			if { !report:jsonMode } then {
				Stderr:line("Compilation aborted: {{diagErrors:length()}} syntax or load error(s).");
			}
		} else {
			local [String] is loadErrors: loader:getParseErrors();
			each loadErrors { (String is err)
				report:diagnostic(severity: 'error', source: 'loader', code: '', file: '', lineNum: 0, col: 0, message: err, formatted: err);
			}
			if { !report:jsonMode } then {
				Stderr:line("Compilation aborted: {{loadErrors:length()}} syntax or load error(s).");
			}
		}
		return true;
	}

	local Function is reportTypeErrors([TypeError] is typeErrors, CompilationReport is report){
		local Boolean is useColor: Ansi:isTty() && !report:jsonMode;
		local Int is errCount: typeErrors:length();
		times errCount { (Int is tei)
			local TypeError is te: typeErrors:get(index: tei);
			report:diagnostic(
				severity: 'error',
				source: 'checker',
				code: te:code:value(),
				file: te:file,
				lineNum: te:line,
				col: te:col,
				message: te:message,
				formatted: te:format(color: useColor)
			);
		}
		if { !report:jsonMode } then {
			Stderr:line("Compilation aborted: {{errCount}} type error(s).");
		}
	}

	local Function of Int is applyVerifiedLibPaths(
		ProgramNode is program,
		Loader is loader,
		Map of Boolean is verifiedLibPaths
	){
		if { verifiedLibPaths:keys():length() == 0 } then { return 0; }
		local Int is skipped: 0;
		each program:classes { (ClassInfo is cls)
			if { cls:sourceFile != '' && !cls:skipBodyCheck && cls:typeParams:length() == 0 && !cls:isSpecializedGeneric && !cls:isAnonymous } then {
				local String is normKey: loader:normPathKey(rawPath: cls:sourceFile);
				if { verifiedLibPaths:has(key: normKey) } then {
					cls:skipBodyCheck: true;
					skipped: skipped + 1;
				}
			}
		}
		return skipped;
	}

	local Function is cacheVerifiedBatchLibraries(
		ProgramNode is program,
		Loader is loader,
		TypeChecker is tc,
		[TypeError] is typeErrors,
		Map of Boolean is verifiedLibPaths
	){
		local Map of Boolean is errorFiles: Map();
		local Boolean is hasUnattributed: false;
		each typeErrors { (TypeError is te)
			if { te:file == '' } then {
				hasUnattributed: true;
			} else {
				errorFiles:set(key: loader:normPathKey(rawPath: te:file), value: true);
			}
		}
		if { hasUnattributed } then { return; }

		local Map of Boolean is blockedFiles: Map();
		each program:classes { (ClassInfo is cls0)
			if { cls0:sourceFile != '' && !cls0:isSpecializedGeneric && (cls0:typeParams:length() > 0 || hasGenericMethodCls(cls: cls0)) } then {
				blockedFiles:set(key: cls0:sourceFile, value: true);
			}
		}
		local Map of String is encodeFileKeys: Map();
		local Map of [ClassInfo] is byFile: Map();
		local Map of Boolean is fileHasOmitted: Map();
		each program:classes { (ClassInfo is cls)
			local String is sf: cls:sourceFile;
			if { sf != '' && !cls:isAnonymous && !cls:isSpecializedGeneric && !blockedFiles:has(key: sf) && loader:isLibraryPath(filePath: sf) } then {
				local String is normKey: loader:normPathKey(rawPath: sf);
				if { !errorFiles:has(key: normKey) } then {
					verifiedLibPaths:set(key: normKey, value: true);
					if { !loader:hasMemLibAst(normKey: normKey) } then {
						if { !byFile:has(key: sf) } then { byFile:set(key: sf, value: []); }
						byFile:get(key: sf, default: []):push(item: cls);
						if { cls:bodiesOmitted } then {
							fileHasOmitted:set(key: sf, value: true);
						} else {
							encodeFileKeys:set(key: sf, value: normKey);
						}
					}
				}
			}
		}
		if { encodeFileKeys:keys():length() > 0 } then {
			tc:cacheMethodPurities(program: program, fileKeys: encodeFileKeys);
		}
		local AstBinaryCodec is codec: ();
		local Array of String is files: byFile:keys();
		Sort:sortStrings(values: files);
		each files { (String is fp)
			local String is normKey: loader:normPathKey(rawPath: fp);
			if { !loader:hasMemLibAst(normKey: normKey) } then {
				if { !(fileHasOmitted:has(key: fp) && loader:promoteDiskSpeciToMem(normKey: normKey)) } then {
					local [ClassInfo] is fClasses: byFile:get(key: fp, default: []);
					if { fClasses:length() > 0 } then {
						loader:cacheMemLibAst(
							normKey: normKey,
							blob: codec:encodeClasses(classes: fClasses, includeMethodBodies: false)
						);
					}
				}
			}
		}
	}

	local Function of [String] is resolveBatchPaths(String is batchArg){
		local [String] is out: [];
		local String is trimmed: batchArg:trim();
		if { trimmed == '' } then { return out; }
		if { !trimmed:endsWith(suffix: '.spec') && fileExists(path: trimmed) } then {
			local String is content: fileRead(path: trimmed, default: '');
			each content:lines() { (String is rawLine)
				local String is line: rawLine:trim();
				if { line != '' } then {
					out:push(item: line);
				}
			}
			return out;
		}
		local String is delim: if({ trimmed:contains(needle: ',') }, { ',' }, {
			if({ Process:osName() != 'windows' && trimmed:contains(needle: ':') }, { ':' }, { '' })
		});
		if { delim != '' } then {
			trimmed:split(delimiter: delim):each(action: local Function(String is part){
				local String is p: part:trim();
				if { p != '' } then { out:push(item: p); }
			});
		} else {
			out:push(item: trimmed);
		}
		return out;
	}

	local Function of Int is checkSingleProgram(
		String is inputPath,
		Loader is loader,
		[String] is libDirs,
		Boolean is useDiskCache,
		String is compFp,
		String is libCacheFlags,
		Map of Boolean is verifiedLibPaths,
		Boolean is updateMemCache,
		ThreadScope is scope,
		Int is threadCount,
		CompilationReport is report
	){
		if { !fileExists(path: inputPath) } then {
			Stderr:line("Error: Source file not found: {{inputPath}}");
			return 1;
		}
		local Int is loadT0: Process:clockMs();
		local ProgramNode is program: loader:loadProgramScoped(rootPath: inputPath, scope: scope, threads: threadCount);
		local Int is loadMs: Process:clockMs() - loadT0;
		local Int is classCount: program:classes:length();
		builtClassCount: classCount;
		local Int is loadedFiles: loader:loadedFileCount();
		report:stage(n: 1, total: 2, label: "loading packages · {{loadedFiles}} files, {{classCount}} classes");
		if { loader:astCacheHits > 0 } then {
			report:substep(label: "AST cache hit ({{loader:astCacheHits}}/{{loadedFiles}} files)", detail: 'cached');
		}
		report:substep(label: "Loaded in {{loadMs}}ms", detail: "{{loadMs}}ms");
		if { reportLoaderErrors(loader: loader, report: report) } then {
			return 1;
		}

		local Int is checkT0: Process:clockMs();
		local Int is skippedTcClasses: applyVerifiedLibPaths(
			program: program, loader: loader, verifiedLibPaths: verifiedLibPaths
		);
		if { useDiskCache && compFp != '' } then {
			skippedTcClasses: skippedTcClasses + prepareLibTypecheckCache(
				program: program, loader: loader, libDirs: libDirs, compFp: compFp,
				libCacheFlags: libCacheFlags, scope: scope, threads: threadCount,
				verifiedLibPaths: verifiedLibPaths
			);
		}
		local TypeChecker is tc: ();
		tc:setPlugins(plugins: plugins);
		local [TypeError] is typeErrors: tc:checkProgramScoped(program: program, scope: scope, threads: threadCount);
		local Int is checkMs: Process:clockMs() - checkT0;
		local Int is errCount: typeErrors:length();
		if { updateMemCache } then {
			cacheVerifiedBatchLibraries(
				program: program, loader: loader, tc: tc, typeErrors: typeErrors,
				verifiedLibPaths: verifiedLibPaths
			);
		}
		tc:cleanup();
		report:stage(n: 2, total: 2, label: "type checking · {{errCount}} errors");
		local Int is checkedNow: classCount - skippedTcClasses;
		report:substep(label: "checked {{checkedNow}} classes across {{threadCount}} thread(s)", detail: "{{checkMs}}ms");
		if { errCount > 0 } then {
			reportTypeErrors(typeErrors: typeErrors, report: report);
			return 1;
		}
		local String is entryName: resolveEntryClass(program: program, inputPath: inputPath);
		if { entryName == '' } then {
			return 1;
		}
		return 0;
	}

	local Function of Int is runCheckOnly(
		Cli is cli,
		String is inputPath,
		Array of String is sourceDirs,
		[String] is libDirs,
		Int is threadCount,
		ThreadScope is scope,
		CompilationReport is report
	){
		if { plugins:isEmpty() } then {
			plugins:register(plugin: SpecObjPlugin());
		}
		local Boolean is useDiskCache: !cli:getBool(name: 'no-cache');
		local String is compFp: if({ useDiskCache }, { PackageCacheKey:compilerFingerprint(exePath: Dir:exePath()) }, { '' });
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: cli:getBool(name: 'debug'));
		local String is libFlagsKey: "opt={{optFlag}}|lto=false|dbg={{cli:getBool(name: 'debug')}}|noopt={{cli:getBool(name: 'no-opt')}}|cpu={{cli:getString(name: 'cpu') == 'native'}}|os={{Process:osName()}}";
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		loader:setLibDirs(dirs: libDirs);
		if { useDiskCache && compFp != '' } then {
			loader:astCacheDir: PackageCacheKey:astCacheDir();
			loader:astCacheCompilerId: compFp;
			loader:astCacheFlags: libFlagsKey;
		}
		sourceDirs:each(action: local Function(String is d){
			loader:addSourceDir(dir: d);
		});
		local Int is rc: checkSingleProgram(
			inputPath: inputPath, loader: loader, libDirs: libDirs, useDiskCache: useDiskCache,
			compFp: compFp, libCacheFlags: libFlagsKey, verifiedLibPaths: Map(),
			updateMemCache: false, scope: scope, threadCount: threadCount, report: report
		);
		loader:cleanup();
		return rc;
	}

	local Function of Int is runCheckBatch(
		Cli is cli,
		String is batchArg,
		Array of String is sourceDirs,
		[String] is libDirs,
		Int is threadCount,
		Boolean is quiet,
		ThreadScope is scope
	){
		local [String] is batchPaths: resolveBatchPaths(batchArg: batchArg);
		if { batchPaths:length() == 0 } then {
			Stderr:line("Error: No input files specified for --check-batch: {{batchArg}}");
			return 2;
		}
		if { plugins:isEmpty() } then {
			plugins:register(plugin: SpecObjPlugin());
		}
		local Boolean is useDiskCache: !cli:getBool(name: 'no-cache');
		local String is compFp: if({ useDiskCache }, { PackageCacheKey:compilerFingerprint(exePath: Dir:exePath()) }, { '' });
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: cli:getBool(name: 'debug'));
		local String is libFlagsKey: "opt={{optFlag}}|lto=false|dbg={{cli:getBool(name: 'debug')}}|noopt={{cli:getBool(name: 'no-opt')}}|cpu={{cli:getString(name: 'cpu') == 'native'}}|os={{Process:osName()}}";
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		loader:setLibDirs(dirs: libDirs);
		if { useDiskCache && compFp != '' } then {
			loader:astCacheDir: PackageCacheKey:astCacheDir();
			loader:astCacheCompilerId: compFp;
			loader:astCacheFlags: libFlagsKey;
		}
		sourceDirs:each(action: local Function(String is d){
			loader:addSourceDir(dir: d);
		});
		local Map of Boolean is verifiedLibPaths: Map();
		local CompilationReport is report: (quiet: quiet);
		local Int is overallExit: 0;
		range 0 batchPaths:length() { (Int is bi)
			local String is itemPath: batchPaths:get(index: bi);
			if { bi > 0 } then {
				loader:resetForNextProgram(nextRootPath: itemPath);
			}
			Output:consOut(text: "=== BATCH_ITEM {{itemPath}} ===\n");
			local Int is itemCode: checkSingleProgram(
				inputPath: itemPath, loader: loader, libDirs: libDirs, useDiskCache: useDiskCache,
				compFp: compFp, libCacheFlags: libFlagsKey, verifiedLibPaths: verifiedLibPaths,
				updateMemCache: true, scope: scope, threadCount: threadCount, report: report
			);
			Output:consOut(text: "=== BATCH_RESULT {{itemPath}} {{itemCode}} ===\n");
			if { itemCode != 0 } then {
				overallExit: 1;
			}
		}
		loader:cleanup();
		return overallExit;
	}

	local Function of [String] is resolveCompileBatchEntries(String is batchArg){
		local [String] is out: [];
		local String is trimmed: batchArg:trim();
		if { trimmed == '' } then { return out; }
		local String is raw: if({ !trimmed:contains(needle: "\t") && fileExists(path: trimmed) }, {
			fileRead(path: trimmed, default: '')
		}, { trimmed });
		each raw:lines() { (String is rawLine)
			local String is line: rawLine:trim();
			if { line != '' && line:contains(needle: "\t") } then {
				out:push(item: line);
			}
		}
		return out;
	}

	local Function of Int is runCompileBatch(
		Cli is cli,
		Map of String is args,
		String is batchArg,
		Array of String is sourceDirs,
		[String] is libDirs,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Int is threadCount,
		Boolean is quiet,
		ThreadScope is scope
	){
		local [String] is entries: resolveCompileBatchEntries(batchArg: batchArg);
		if { entries:length() == 0 } then {
			Stderr:line("Error: No input<TAB>output entries specified for --compile-batch: {{batchArg}}");
			return 2;
		}
		if { plugins:isEmpty() } then {
			plugins:register(plugin: SpecObjPlugin());
		}
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: debugMode);
		if { optFlag == '' } then { return 2; }
		local Boolean is useThinLto: cli:getBool(name: 'lto') && !debugMode;
		local Boolean is isReleaseOpt: useThinLto || optFlag == '-O2' || optFlag == '-O3' || optFlag == '-Os' || optFlag == '-Oz';
		local Boolean is useLibCache: !debugMode && !cli:getBool(name: 'no-cache') && !isReleaseOpt;
		local String is targetOs: args:getString(key: 'target-os');
		local String is effOs: if({ targetOs != '' }, { targetOs }, { Process:osName() });
		local String is compFp: if({ useLibCache }, { PackageCacheKey:compilerFingerprint(exePath: Dir:exePath()) }, { '' });
		local String is libFlagsKey: "opt={{optFlag}}|lto={{useThinLto}}|dbg={{debugMode}}|noopt={{cli:getBool(name: 'no-opt')}}|cpu={{nativeCpu}}|os={{effOs}}";
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		loader:setLibDirs(dirs: libDirs);
		if { useLibCache && compFp != '' } then {
			loader:astCacheDir: PackageCacheKey:astCacheDir();
			loader:astCacheCompilerId: compFp;
			loader:astCacheFlags: libFlagsKey;
		}
		sourceDirs:each(action: local Function(String is d){
			loader:addSourceDir(dir: d);
		});
		local Map of Boolean is verifiedLibPaths: Map();
		local CompilationReport is report: (quiet: quiet);
		local Int is overallExit: 0;
		if { cli:getBool(name: 'clean-cache') } then {
			PackageCacheKey:clearIrCache();
		}
		range 0 entries:length() { (Int is bi)
			local String is entry: entries:get(index: bi);
			local Int is tabIdx: entry:indexOf(search: "\t");
			local String is itemInput: entry:substring(start: 0, end: tabIdx):trim();
			local String is itemOutput: entry:substring(start: tabIdx + 1, end: entry:length()):trim();
			if { bi > 0 } then {
				loader:resetForNextProgram(nextRootPath: itemInput);
			}
			Output:consOut(text: "=== BATCH_ITEM {{itemInput}} ===\n");
			local Int is itemCode: 1;
			if { !fileExists(path: itemInput) } then {
				Stderr:line("Error: Source file not found: {{itemInput}}");
			} else {
				entryInitOwner: '';
				entryInitParams: 0;
				entryInitFirstParam: '';
				entryInitOverloadIndex: 0;
				entryInitTakesMap: false;
				entryInitSawAny: false;
				local String is src: fileRead(path: itemInput, default: '');
				local Int is specLines: src:lines():length();
				local Int is t0: Process:clockMs();
				itemCode: runPipeline(
					cli: cli, args: args, inputPath: itemInput, outputPath: itemOutput, emitLlvmPath: '',
					sourceDirs: sourceDirs, libDirs: libDirs, specLines: specLines, t0: t0, debugMode: debugMode,
					nativeCpu: nativeCpu, threadCount: threadCount, scope: scope, report: report,
					useSharedLoader: true, sharedLoader: loader, sharedVerifiedLibPaths: verifiedLibPaths,
					sharedCompFp: compFp
				);
			}
			Output:consOut(text: "=== BATCH_RESULT {{itemInput}} {{itemCode}} ===\n");
			builtCachedLibObjPaths: [];
			builtPendingLibSlices: [];
			builtPendingLibFnNames: Map();
			builtPendingSpeciPaths: Map();
			builtPendingSpeciBlobs: Map();
			builtPrecomputedLibKeys: Map();
			builtOsShardMods: Map();
			Mem:prune();
			if { itemCode != 0 } then {
				overallExit: 1;
			}
		}
		loader:cleanup();
		return overallExit;
	}

	replace Function is init(){
	}

	replace Function is init(Map of String is args){
		:run(args: args);
	}

	## Runs the compiler CLI pipeline with [args] using this driver's [plugins].
	Function is run(Map of String is args){
		local Cli is cli: parseDriverCli(args: args);
		local String is inputPath: cli:getString(name: 'input');
		local String is outputPath: cli:getString(name: 'output');
		local Boolean is debugMode: cli:getBool(name: 'debug');
		local Boolean is nativeCpu: cli:getString(name: 'cpu') == 'native';
		local Boolean is quiet: cli:getBool(name: 'quiet');
		local Boolean is jsonMode: cli:getString(name: 'output-format'):toLower() == 'json';
		local Int is defaultThreads: Process:threadCount() / 2;
		if { defaultThreads < 1 } then { defaultThreads: 1; }
		local Int is threadCount: if({ cli:has(name: 'threads') }, {
			cli:getInt(name: 'threads', default: defaultThreads)
		}, { defaultThreads });
		if { threadCount < 1 } then { threadCount: 1; }
		local Array of String is sourceDirs: Array();
		local [String] is libDirs: [];
		collectSourceDirs(cli: cli, sourceDirs: sourceDirs, libDirs: libDirs);

		local String is emitLlvmPath: args:getString(key: 'emit-llvm');
		local String is emitRuntimePath: args:getString(key: 'emit-runtime');
		local Boolean is checkOnly: cli:getBool(name: 'check-only');
		local String is checkBatchArg: cli:getString(name: 'check-batch');
		if { checkBatchArg != '' } then {
			local Int is batchExit: 0;
			ThreadScope:open(body: local Function(ThreadScope is scope){
				batchExit: runCheckBatch(
					cli: cli, batchArg: checkBatchArg, sourceDirs: sourceDirs, libDirs: libDirs,
					threadCount: threadCount, quiet: quiet, scope: scope
				);
			});
			if { batchExit != 0 } then { Process:exit(status: batchExit); }
			return;
		}
		local String is compileBatchArg: cli:getString(name: 'compile-batch');
		if { compileBatchArg != '' } then {
			local Int is cBatchExit: 0;
			ThreadScope:open(body: local Function(ThreadScope is scope){
				cBatchExit: runCompileBatch(
					cli: cli, args: args, batchArg: compileBatchArg, sourceDirs: sourceDirs, libDirs: libDirs,
					debugMode: debugMode, nativeCpu: nativeCpu, threadCount: threadCount, quiet: quiet, scope: scope
				);
			});
			if { cBatchExit != 0 } then { Process:exit(status: cBatchExit); }
			return;
		}
		if { inputPath == '' && emitRuntimePath == '' } then {
			cli:printHelp();
			Process:exit(status: 2);
		}
		if { emitRuntimePath != '' } then {
			fileWrite(path: emitRuntimePath, content: RuntimePrelude():emitRuntime());
		}
		if { outputPath == '' && emitLlvmPath == '' && emitRuntimePath != '' && !checkOnly } then { return; }
		if { !fileExists(path: inputPath) } then {
			Stderr:line("Error: Source file not found: {{inputPath}}");
			Process:exit(status: 1);
		}
		if { checkOnly } then {
			local CompilationReport is checkReport: (quiet: quiet, jsonMode: jsonMode);
			local Int is checkExit: 0;
			ThreadScope:open(body: local Function(ThreadScope is scope){
				checkExit: runCheckOnly(
					cli: cli, inputPath: inputPath, sourceDirs: sourceDirs, libDirs: libDirs,
					threadCount: threadCount, scope: scope, report: checkReport
				);
			});
			if { checkExit != 0 } then { Process:exit(status: checkExit); }
			return;
		}
		if { outputPath == '' && emitLlvmPath == '' } then {
			Stderr:line('Error: Missing output binary path (-o <output_binary>)');
			Process:exit(status: 2);
		}

		local String is source: fileRead(path: inputPath, default: '');
		local Int is specLines: source:lines():length();
		local Int is t0: Process:clockMs();
		local CompilationReport is report: (quiet: quiet, jsonMode: jsonMode);

		local Int is exitCode: 0;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			exitCode: runPipeline(
				cli: cli, args: args, inputPath: inputPath, outputPath: outputPath, emitLlvmPath: emitLlvmPath,
				sourceDirs: sourceDirs, libDirs: libDirs, specLines: specLines, t0: t0, debugMode: debugMode,
				nativeCpu: nativeCpu, threadCount: threadCount, scope: scope, report: report
			);
		});
		if { exitCode != 0 } then { Process:exit(status: exitCode); }
	}

	local Function is runIrOptimization(
		Map of String is args,
		Boolean is debugMode,
		Boolean is nativeCpu,
		IrModule is irMod,
		ThreadScope is scope,
		Int is threadCount,
		CompilationReport is report
	){
		report:stageStart(n: 4, total: 6, phase: 'opt', label: 'optimizing IR');
		local Int is optT0: Process:clockMs();
		if { !args:has(key: 'no-opt') } then {
			local OptimizerPipeline is optPipe: (assumeSimd: nativeCpu, debugMode: debugMode);
			optPipe:runScoped(
				mod: irMod,
				scope: scope,
				threads: threadCount,
				onPassStart: report:passStart,
				onPassDone: report:passDone,
				isCancelled: report:isCancelled
			);
			local Int is optMs: Process:clockMs() - optT0;
			report:stage(n: 4, total: 6, label: "optimizing IR · {{optMs}}ms");
			report:substep(label: "passes: {{optPipe:passNames()}}", detail: "{{optMs}}ms");
		} else {
			report:stage(n: 4, total: 6, label: 'optimizing IR · skipped (--no-opt)');
		}
	}

	local Function of Int is runPipeline(
		Cli is cli,
		Map of String is args,
		String is inputPath,
		String is outputPath,
		String is emitLlvmPath,
		Array of String is sourceDirs,
		[String] is libDirs,
		Int is specLines,
		Int is t0,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Int is threadCount,
		ThreadScope is scope,
		CompilationReport is report,
		Boolean is useSharedLoader: false,
		Loader is sharedLoader: (),
		Map of Boolean is sharedVerifiedLibPaths: Map(),
		String is sharedCompFp: ''
	){
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: debugMode);
		if { optFlag == '' } then { return 2; }
		local Boolean is useThinLto: cli:getBool(name: 'lto') && !debugMode;
		if { useThinLto && !hasThinLtoLinker() } then {
			Stderr:line("Error: --lto requires 'ld.lld' on PATH (install lld).");
			return 2;
		}
		Process:monitorStart(scope: scope);
		report:sessionStart(command: 'compile', input: inputPath, output: outputPath, threads: threadCount);
		report:startControlLoop(scope: scope);
		if { cli:getBool(name: 'clean-cache') && !useSharedLoader } then {
			PackageCacheKey:clearIrCache();
		}
		local Boolean is useShardsCfg: emitLlvmPath == '' && outputPath != ''
			&& outputPath != '/dev/null' && outputPath != 'nul' && outputPath != 'NUL';
		local Boolean is isReleaseOpt: useThinLto || optFlag == '-O2' || optFlag == '-O3' || optFlag == '-Os' || optFlag == '-Oz';
		local Boolean is useLibCache: useShardsCfg && !cli:getBool(name: 'debug') && !cli:getBool(name: 'no-cache') && !isReleaseOpt;
		local String is targetOs: args:getString(key: 'target-os');
		local String is emitOsShardsDir: args:getString(key: 'emit-os-shards');
		local String is effOs: if({ targetOs != '' }, { targetOs }, { Process:osName() });
		local String is libFlagsKey: "opt={{optFlag}}|lto={{useThinLto}}|dbg={{debugMode}}|noopt={{cli:getBool(name: 'no-opt')}}|cpu={{nativeCpu}}|os={{effOs}}";
		local IrModule is irMod: loadCheckAndBuildIr(
			inputPath: inputPath, sourceDirs: sourceDirs, libDirs: libDirs, useLibCache: useLibCache,
			libCacheFlags: libFlagsKey, scope: scope, threadCount: threadCount, report: report,
			targetOs: targetOs, emitOsShardsDir: emitOsShardsDir,
			useSharedLoader: useSharedLoader, sharedLoader: sharedLoader,
			sharedVerifiedLibPaths: sharedVerifiedLibPaths, sharedCompFp: sharedCompFp
		);
		if { builtFailed } then {
			report:stopControlLoop();
			Process:monitorStop();
			report:summaryFailed(inputPath: inputPath, outputPath: outputPath, exitCode: 1, totalMs: Process:clockMs() - t0, isCancelled: report:isCancelled());
			return 1;
		}

		# 4. IR optimization passes.
		runIrOptimization(args: args, debugMode: debugMode, nativeCpu: nativeCpu, irMod: irMod, scope: scope, threadCount: threadCount, report: report);
		if { report:isCancelled() } then {
			report:stopControlLoop();
			Process:monitorStop();
			report:summaryFailed(inputPath: inputPath, outputPath: outputPath, exitCode: 130, totalMs: Process:clockMs() - t0, isCancelled: true);
			return 130;
		}

		# 5. LLVM IR emission.
		report:stageStart(n: 5, total: 6, phase: 'emit', label: 'emitting LLVM IR');
		local Int is emitT0: Process:clockMs();
		local LlvmEmitter is emitter: ();
		emitter:debugMode: debugMode;
		local Boolean is useShards: emitLlvmPath == '' && outputPath != ''
			&& outputPath != '/dev/null' && outputPath != 'nul' && outputPath != 'NUL'
			&& (irMod:functions:length() >= 32 || builtCachedLibObjPaths:length() > 0 || builtPendingLibSlices:length() > 0);
		local Int is llLines: 0;
		local String is tempLlPath: emitLlvmPath;
		local Array of String is shardLlPaths: Array();
		local Int is pathHash: 5381;
		times outputPath:length() { (Int is hi)
			pathHash: ((pathHash * 33) + outputPath:byteAt(index: hi)) & 2147483647;
		}
		local String is tmpTok: "{{Process:getPid()}}_{{Process:clockMs()}}_{{pathHash}}";
		if { useShards } then {
			local Int is nShards: if({ threadCount > 8 }, { 8 }, { threadCount });
			if { builtPendingLibSlices:length() > 0 } then {
				emitter:skipEmitFnNames: builtPendingLibFnNames;
			}
			local Boolean is allowSingle: builtCachedLibObjPaths:length() == 0 && builtPendingLibSlices:length() == 0;
			local [String] is shardTexts: emitter:emitShardsScoped(mod: irMod, scope: scope, shards: nShards, allowSingleModule: allowSingle);
			local String is shardPrefix: "{{Uri:systemTempDir()}}/_spec_shard_{{tmpTok}}_";
			range 0 shardTexts:length() { (Int is si)
				local String is sText: shardTexts:get(index: si);
				local Int is sLines: sText:countByte(byteVal: 10);
				llLines: llLines + sLines;
				local String is sPath: "{{shardPrefix}}{{si}}.ll";
				fileWrite(path: sPath, content: sText);
				shardLlPaths:add(item: sPath);
				report:shard(phase: 'emit', index: si + 1, total: shardTexts:length(), path: sPath, status: 'done', irLines: sLines);
			}
			if { builtPendingLibSlices:length() > 0 } then {
				local String is irDir: PackageCacheKey:irCacheDir();
				local [Map of Boolean] is sliceFnSets: [];
				each builtPendingLibSlices { (LibCacheSlice is sl0)
					sliceFnSets:push(item: sl0:fnNames);
				}
				local [String] is sliceTexts: emitter:emitSlicesBatchScoped(
					mod: irMod, sliceFnSets: sliceFnSets, scope: scope, ownedBySlices: builtPendingLibFnNames
				);
				range 0 builtPendingLibSlices:length() { (Int is sli)
					local LibCacheSlice is sl: builtPendingLibSlices:get(index: sli);
					local String is stText: sliceTexts:get(index: sli);
					local Int is sCount: 0;
					if { stText != '' } then {
						sCount: 1;
						llLines: llLines + stText:countByte(byteVal: 10);
						local String is sLlPath: "{{Uri:systemTempDir()}}/_spec_lib_{{sl:name}}_{{tmpTok}}_0.ll";
						local String is sObjPath: "{{irDir}}/{{sl:name}}_{{sl:cacheKey}}_0.o";
						fileWrite(path: sLlPath, content: stText);
						shardLlPaths:add(item: sLlPath);
						sl:saveLls:push(item: sLlPath);
						sl:saveObjs:push(item: sObjPath);
					}
					sl:saveMetaPath: "{{irDir}}/{{sl:name}}_{{sl:cacheKey}}.meta";
					sl:saveMetaData: IrBinaryCodec:encodeStdlibMeta(
						mod: irMod,
						startString: sl:startStr,
						endString: sl:endStr,
						startGlobal: sl:startGlob,
						endGlobal: sl:endGlob,
						startVisit: sl:startVis,
						endVisit: sl:endVis,
						startStruct: sl:startSt,
						endStruct: sl:endSt,
						unitVariants: sl:unitVariants,
						anonCounter: sl:savedAnon,
						fns: sl:fnsList,
						shardCount: sCount,
						unwindCallees: sl:unwindCallees,
						nonEscParams: sl:nonEscParams,
						extraStructs: sl:extraStructs,
						specDeps: sl:specDeps,
						extCallees: sl:extCallees,
						linkLibs: sl:linkLibs,
						linkFrameworks: sl:linkFrameworks
					);
				}
			}
		} else {
			local String is llText: emitter:emitModuleScoped(mod: irMod, scope: scope, threads: threadCount);
			llLines: llText:countByte(byteVal: 10);
			if { tempLlPath == '' } then { tempLlPath: "{{Uri:systemTempDir()}}/_spec_stage_{{tmpTok}}.ll"; }
			fileWrite(path: tempLlPath, content: llText);
			if { emitOsShardsDir != '' } then {
				local [String] is shardOses: ['linux', 'macos', 'windows'];
				each shardOses { (String is osNm)
					local IrModule is osMod: builtOsShardMods:get(key: osNm, default: IrModule());
					if { osNm != effOs } then {
						runIrOptimization(args: args, debugMode: debugMode, nativeCpu: nativeCpu, irMod: osMod, scope: scope, threadCount: threadCount, report: report);
					}
					local String is osLl: emitter:emitOsShard(mod: osMod);
					fileWrite(path: "{{emitOsShardsDir}}/sysabi-{{osNm}}.ll", content: osLl);
				}
			}
		}
		local Int is genMs: Process:clockMs() - builtIrGenT0;
		local Int is emitMs: Process:clockMs() - emitT0;
		local Int is emitPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 5, total: 6, label: "emitting LLVM IR · {{llLines}} lines · {{emitPeakMb}} MB");
		local String is shardLabel: if({ useShards }, { "{{shardLlPaths:length()}} parallel shard(s)" }, { 'single module' });
		report:substep(label: "wrote {{shardLabel}}", detail: "{{emitMs}}ms");

		if { outputPath == '' || outputPath == '/dev/null' || outputPath == 'nul' || outputPath == 'NUL' } then {
			if { emitLlvmPath == '' } then { fileRemove(path: tempLlPath); }
			report:stopControlLoop();
			Process:monitorStop();
			report:summary(
				inputPath: inputPath, outputPath: emitLlvmPath, classCount: builtClassCount, methodCount: builtMethodCount,
				specLines: specLines, cLines: llLines, totalMs: Process:clockMs() - t0, loadMs: builtLoadMs, checkMs: builtCheckMs,
				genMs: genMs, ccMs: -1, peakKb: Process:monitorPeakMemKb(), avgMemKb: Process:monitorAvgMemKb(),
				avgCpuPct: Process:monitorAvgCpuPct(), peakCpuPct: Process:monitorPeakCpuPct(), binKb: -1
			);
			return 0;
		}

		# 6. Native compilation & linking via clang.
		report:stageStart(n: 6, total: 6, phase: 'clang', label: "compiling (clang {{optFlag}})");
		local String is runtimeO: ensureRuntimeObject(args: args, report: report);
		if { runtimeO == '' } then {
			shardLlPaths:each(action: local Function(String is sp){ fileRemove(path: sp); });
			if { emitLlvmPath == '' && tempLlPath != '' } then { fileRemove(path: tempLlPath); }
			report:stopControlLoop();
			Process:monitorStop();
			report:summaryFailed(inputPath: inputPath, outputPath: outputPath, exitCode: 1, totalMs: Process:clockMs() - t0);
			return 1;
		}
		if { Process:osName() == 'linux' && builtUsesAudio && !fileExists(path: '/usr/include/alsa/asoundlib.h') } then {
			Stderr:line("Notice: Program uses base:audio. Install libasound2-dev (Debian/Ubuntu) or alsa-lib-devel (Fedora/RHEL) if headers are missing.");
		}
		local String is extraLinkArg: args:getString(key: 'link-arg');
		local String is linkObjRaw: args:getString(key: 'link-obj');
		local Array of String is extraLinkObjs: if({ linkObjRaw != '' }, { linkObjRaw:split(delimiter: "\n") }, { Array() });
		local Array of String is llOsFlags: OsLinkFlags(noPie: true):flags();
		each irMod:linkLibs { (String is ll)
			llOsFlags:add(item: "-l{{ll}}");
		}
		if { Process:osName() == 'macos' } then {
			each irMod:linkFrameworks { (String is fw)
				llOsFlags:add(item: '-framework');
				llOsFlags:add(item: fw);
			}
		}
		local Int is llCcT0: Process:clockMs();
		if { builtCachedLibObjPaths:length() > 0 } then {
			each builtCachedLibObjPaths { (String is op)
				extraLinkObjs:add(item: op);
			}
			report:substep(label: "library cache hit ({{builtCachedLibObjPaths:length()}} shards)", detail: 'cached');
		}
		local Int is llStat: if({ useShards }, {
			compileShardsWithClang(
				shardLlPaths: shardLlPaths, runtimeO: runtimeO, outputPath: outputPath, optFlag: optFlag,
				useThinLto: useThinLto, debugMode: debugMode, nativeCpu: nativeCpu, usesWindow: builtUsesWindow,
				extraLinkArg: extraLinkArg, extraLinkObjs: extraLinkObjs, llOsFlags: llOsFlags,
				scope: scope, report: report,
				saveLibSlices: builtPendingLibSlices
			)
		}, {
			compileSingleWithClang(
				tempLlPath: tempLlPath, emitLlvmPath: emitLlvmPath, runtimeO: runtimeO, outputPath: outputPath,
				optFlag: optFlag, useThinLto: useThinLto, debugMode: debugMode, nativeCpu: nativeCpu, usesWindow: builtUsesWindow,
				extraLinkArg: extraLinkArg, extraLinkObjs: extraLinkObjs, llOsFlags: llOsFlags
			)
		});
		local Int is ccMs: Process:clockMs() - llCcT0;
		if { llStat != 0 } then {
			report:stopControlLoop();
			Process:monitorStop();
			report:diagnostic(severity: 'error', source: 'clang', code: '', file: outputPath, lineNum: 0, col: 0, message: "clang failed on LLVM IR with exit status {{llStat}}", formatted: "Error: clang failed on LLVM IR with exit status {{llStat}}");
			report:summaryFailed(inputPath: inputPath, outputPath: outputPath, exitCode: llStat, totalMs: Process:clockMs() - t0, isCancelled: report:isCancelled());
			return 1;
		}
		local Int is binBytes: Dir:fileSize(path: outputPath);
		report:stage(n: 6, total: 6, label: "compiling (clang {{optFlag}}) · {{ccMs}}ms");
		report:stopControlLoop();
		Process:monitorStop();
		report:summary(
			inputPath: inputPath, outputPath: outputPath, classCount: builtClassCount, methodCount: builtMethodCount,
			specLines: specLines, cLines: llLines, totalMs: Process:clockMs() - t0, loadMs: builtLoadMs, checkMs: builtCheckMs,
			genMs: genMs, ccMs: ccMs, peakKb: Process:monitorPeakMemKb(), avgMemKb: Process:monitorAvgMemKb(),
			avgCpuPct: Process:monitorAvgCpuPct(), peakCpuPct: Process:monitorPeakCpuPct(), binKb: binBytes
		);
		return 0;
	}

	## Walks the inheritance lattice from [c] and classifies every init
	## overload the entry could construct through. Preference: an init
	## that takes the command-line 'Map of String to String' wins over
	## an empty init wherever each sits on the lattice; within a
	## preference class the first in visit order wins. Overloads that
	## are neither — any other required parameters — are not
	## constructible from the command line and are skipped. Depth-first
	## over baseClasses in declaration order, with a visited set as the
	## cycle guard: a revisit terminates the branch, never a depth
	## count. Results land in the driver's entry-init probe fields.
	##
	## @param c: The class to probe (the entry class).
	## @param all: The full loaded class set (lattice preloads included).
	## @param visited: Names already probed on this walk.
	Function is resolveEntryInit(ClassInfo is c, [ClassInfo] is all, Array of String is visited){
		local String is cKey: c:namespaceJoined() . ':' . c:qualifiedName();
		if { visited:indexOf(search: cKey, default: -1) >= 0 || entryInitTakesMap } then {
			return;
		}
		if { c:name == 'Loadable' || c:name == 'Class' || c:name == 'Object' || c:name == 'Partial' || c:name == 'Interface'
			|| c:name == 'Stringable' || c:name == 'Any' || c:name == 'Enum' } then {
			return;
		}
		visited:add(item: cKey);
		local Int is initSeen: 0;
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:name == 'init' && m:kind == MemberKind:METHOD } then {
				entryInitSawAny: true;
				local Int is arity: m:params:length();
				local String is first: '';
				if { arity == 1 } then {
					local Parameter is p: m:params:get(index: 0);
					first: p:paramType:name;
				}
				if { arity == 1 && first == 'Map' && !entryInitTakesMap } then {
					# The argv-capable form: overrides any empty choice.
					entryInitOwner: c:qualifiedName();
					entryInitParams: arity;
					entryInitFirstParam: first;
					entryInitOverloadIndex: initSeen;
					entryInitTakesMap: true;
				} else {
					if { arity == 0 && entryInitOwner == '' } then {
						# Empty fallback: provisional until an argv-capable
						# init appears further along the lattice.
						entryInitOwner: c:qualifiedName();
						entryInitParams: arity;
						entryInitFirstParam: first;
						entryInitOverloadIndex: initSeen;
					}
				}
				# The declaration-order index among the owner's init
				# overloads rides the chosen member: the C symbol for an
				# overload is the owner's base symbol with an (idx+1)
				# suffix, first overload unsuffixed — the generator's
				# overloadIndexOf counts exactly this order.
				initSeen: initSeen + 1;
			}
		}
		if { !entryInitTakesMap } then {
			each c:baseClasses { (String is baseName)
				local Int is ai: 0;
				while { !entryInitTakesMap && ai < all:length() } {
					local ClassInfo is cand: all:get(index: ai);
					if { cand:name == baseName && (cand:namespaceJoined() . ':' . cand:qualifiedName()) != cKey } then {
						:resolveEntryInit(c: cand, all: all, visited: visited);
					}
					ai++;
				}
			}
		}
	}
}
