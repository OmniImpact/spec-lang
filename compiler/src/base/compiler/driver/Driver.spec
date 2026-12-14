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
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'compiler', Error],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Parameter]],
		['base', 'compiler', 'checker', [TypeChecker, TypeError]],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'compiler', 'driver', [CompilationReport, OsLinkFlags]],
		['base', 'compiler', 'pal', RuntimePrelude],
		['base', 'compiler', 'ir', [IrModule, IrFunction, as IrBinaryCodec(), as PackageCacheKey()]],
		['base', 'compiler', 'opt', OptimizerPipeline],
		['base', 'compiler', 'llvm', [IrBuilder, LlvmEmitter]],
		['base', 'struct', [Array, Map]],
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
	local String is builtStdlibCacheKey: '';
	local [String] is builtCachedStdlibObjPaths: [];
	local Map of Boolean is builtStdlibFnNames: Map();
	local [IrFunction] is builtStdlibFnsList: [];
	local [String] is builtStdlibUnitVariants: [];
	local Int is builtStdlibStartStr: 0;
	local Int is builtStdlibEndStr: 0;
	local Int is builtStdlibStartGlob: 0;
	local Int is builtStdlibEndGlob: 0;
	local Int is builtStdlibStartVis: 0;
	local Int is builtStdlibEndVis: 0;
	local Int is builtStdlibStartSt: 0;
	local Int is builtStdlibEndSt: 0;
	local Int is builtStdlibSavedAnon: 0;
	local Boolean is builtHasPendingStdlibCache: false;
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
		Boolean is useStdlibCache,
		String is stdlibCacheFlags,
		ThreadScope is scope,
		Int is threadCount,
		CompilationReport is report
	){
		builtClassCount: 0;
		builtMethodCount: 0;
		builtStdlibCacheKey: '';
		builtCachedStdlibObjPaths: [];
		builtStdlibFnNames: Map();
		builtStdlibFnsList: [];
		builtStdlibUnitVariants: [];
		builtHasPendingStdlibCache: false;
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
		local Int is loadT0: Process:clockMs();
		local Loader is loader: ();
		loader:setPlugins(plugins: plugins);
		sourceDirs:each(action: local Function(String is d){
			loader:addSourceDir(dir: d);
		});
		local ProgramNode is program: loader:loadProgramScoped(rootPath: inputPath, scope: scope, threads: threadCount);
		builtLoadMs: Process:clockMs() - loadT0;

		local Int is classCount: program:classes:length();
		local Int is methodCount: 0;
		times classCount { (Int is ci)
			local ClassInfo is c: program:classes:get(index: ci);
			local String is qn: c:fullQualifiedName();
			if { qn == 'base:audio:Audio' } then { builtUsesAudio: true; }
			if { qn == 'base:sys:Window' } then { builtUsesWindow: true; }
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
		report:substep(label: "Parsed {{methodCount}} methods & synthesized instance imports", detail: "{{builtLoadMs}}ms");
		local [Error] is diagErrors: loader:getDiagnosticErrors();
		if { diagErrors:length() > 0 || loader:getParseErrors():length() > 0 } then {
			local Boolean is useColor: Ansi:isTty();
			if { diagErrors:length() > 0 } then {
				each diagErrors { (Error is err)
					Stderr:line(err:format(color: useColor));
				}
				Stderr:line("Compilation aborted: {{diagErrors:length()}} syntax or load error(s).");
			} else {
				local [String] is loadErrors: loader:getParseErrors();
				each loadErrors { (String is err)
					Stderr:line(err);
				}
				Stderr:line("Compilation aborted: {{loadErrors:length()}} syntax or load error(s).");
			}
			loader:cleanup();
			builtFailed: true;
			return IrModule();
		}
		loader:cleanup();

		# 2. Semantic static type checking.
		local Int is checkT0: Process:clockMs();
		local TypeChecker is tc: ();
		tc:setPlugins(plugins: plugins);
		local [TypeError] is typeErrors: tc:checkProgramScoped(program: program, scope: scope, threads: threadCount);
		builtCheckMs: Process:clockMs() - checkT0;
		local Int is errCount: typeErrors:length();
		tc:cleanup();
		local Int is checkPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 2, total: 6, label: "type checking · {{errCount}} errors · {{checkPeakMb}} MB");
		report:substep(label: "checked {{classCount}} classes across {{threadCount}} thread(s)", detail: "{{builtCheckMs}}ms");
		if { errCount > 0 } then {
			local Boolean is useColor: Ansi:isTty();
			times errCount { (Int is tei)
				Stderr:line(typeErrors:get(index: tei):format(color: useColor));
			}
			Stderr:line("Compilation aborted: {{errCount}} type error(s).");
			builtFailed: true;
			return IrModule();
		}

		# 3. Entry resolution + IR construction.
		local String is entryName: resolveEntryClass(program: program, inputPath: inputPath);
		if { entryName == '' } then {
			builtFailed: true;
			return IrModule();
		}

		builtIrGenT0: Process:clockMs();
		local IrBuilder is irb: ();
		irb:entryInitOwner: entryInitOwner;
		irb:entryInitOverloadIndex: entryInitOverloadIndex;
		irb:entryInitTakesMap: entryInitTakesMap;
		if { useStdlibCache } then {
			local String is exePath: Dir:exePath();
			local String is compFp: PackageCacheKey:compilerFingerprint(exePath: exePath);
			if { compFp != '' } then {
				irb:useStdlibCache: true;
				irb:stdlibCacheFlags: stdlibCacheFlags;
				irb:stdlibCacheCompilerId: compFp;
			}
		}
		local IrModule is irMod: irb:buildProgram(program: program, entryClass: entryName);
		builtStdlibCacheKey: irb:stdlibCacheKey;
		builtCachedStdlibObjPaths: irb:cachedStdlibObjPaths;
		builtStdlibFnNames: irb:stdlibFnNames;
		builtStdlibFnsList: irb:stdlibFnsList;
		builtStdlibUnitVariants: irb:stdlibUnitVariants;
		builtStdlibStartStr: irb:stdlibStartStr;
		builtStdlibEndStr: irb:stdlibEndStr;
		builtStdlibStartGlob: irb:stdlibStartGlob;
		builtStdlibEndGlob: irb:stdlibEndGlob;
		builtStdlibStartVis: irb:stdlibStartVis;
		builtStdlibEndVis: irb:stdlibEndVis;
		builtStdlibStartSt: irb:stdlibStartSt;
		builtStdlibEndSt: irb:stdlibEndSt;
		builtStdlibSavedAnon: irb:stdlibSavedAnon;
		builtHasPendingStdlibCache: irb:hasPendingStdlibCache;
		local Int is irBuildMs: Process:clockMs() - builtIrGenT0;
		local Int is irPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 3, total: 6, label: "building IR · {{irMod:functions:length()}} functions, {{irMod:structs:length()}} structs · {{irPeakMb}} MB");
		report:substep(label: "entry '{{entryName}}' lowered to Spec IR", detail: "{{irBuildMs}}ms");
		if { irb:warnings:length() > 0 } then {
			times irb:warnings:length() { (Int is iwi)
				Stderr:line(irb:warnings:get(index: iwi));
			}
		}
		if { irb:errors:length() > 0 } then {
			local Boolean is useColor: Ansi:isTty();
			times irb:errors:length() { (Int is iei)
				Stderr:line(irb:errors:get(index: iei):format(color: useColor));
			}
			Stderr:line("Compilation aborted: {{irb:errors:length()}} code generation error(s).");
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
			local Int is rtCc: Process:execute(command: 'clang', args: Array(['-O2', '-ffunction-sections', '-fdata-sections', '-c', tmpC, '-o', tmpO, '-pthread']));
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
		if { usesWindow && Process:osName() == 'windows' } then { args:add(item: '-mwindows'); }
		if { extraLinkArg != '' } then { args:add(item: extraLinkArg); }
		if { debugMode } then {
			args:add(item: '-g');
		} else {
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
			return if({ debugMode }, { '-Og' }, { '-Os' });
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
		local Int is rc: if({ Process:osName() == 'windows' }, {
			local String is winSrc: src:sReplaceAll(search: '/', replacement: '\\');
			local String is winDst: dst:sReplaceAll(search: '/', replacement: '\\');
			Process:execute(command: 'cmd', args: Array(['/c', 'move', '/y', winSrc, winDst]))
		}, {
			Process:execute(command: 'mv', args: Array(['-f', src, dst]))
		});
		if { rc != 0 } then {
			fileRemove(path: src);
			return false;
		}
		return true;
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
		[String] is saveStdlibLls: [],
		[String] is saveStdlibObjs: [],
		String is saveStdlibMetaPath: '',
		String is saveStdlibMetaData: ''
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
			if { !debugMode } then {
				cArgs:add(item: '-ffunction-sections');
				cArgs:add(item: '-fdata-sections');
			}
			if { nativeCpu } then { cArgs:add(item: '-march=native'); }
			if { debugMode } then { cArgs:add(item: '-g'); }
			if { useThinLto } then { cArgs:add(item: '-flto=thin'); }
			local >>Array of String<< is cArgsQ: ();
			cArgsQ:push(item: cArgs);
			local Task of Int is ct: scope:spawnTyped(task: local Function of Int(){
				return Process:execute(command: 'clang', args: cArgsQ:pop(default: Array()));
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
			local Array of String is linkArgs: Array();
			shardObjPaths:each(action: local Function(String is op){ linkArgs:add(item: op); });
			extraLinkObjs:each(action: local Function(String is obj){ if { obj != '' } then { linkArgs:add(item: obj); } });
			linkArgs:add(item: runtimeO);
			linkArgs:add(item: '-o');
			linkArgs:add(item: outputPath);
			linkArgs:add(item: '-pthread');
			linkArgs:add(item: '-lm');
			appendCommonLinkFlags(
				args: linkArgs, llOsFlags: llOsFlags, usesWindow: usesWindow,
				extraLinkArg: extraLinkArg, debugMode: debugMode, withSections: false
			);
			if { useThinLto } then { appendThinLtoLinkFlags(args: linkArgs); }
			llStat: Process:execute(command: 'clang', args: linkArgs);
			local Int is linkMs: Process:clockMs() - linkT0;
			report:substep(label: "linked native binary -> {{outputPath}}", detail: "{{linkMs}}ms");
		}
		if { llStat == 0 && debugMode && Process:osName() == 'macos' } then {
			Process:execute(command: 'dsymutil', args: Array([outputPath]));
		}
		if { llStat == 0 && saveStdlibObjs:length() > 0 && saveStdlibObjs:length() == saveStdlibLls:length() } then {
			Dir:makeDirAll(path: PackageCacheKey:irCacheDir());
			if { saveStdlibMetaPath != '' && fileExists(path: saveStdlibMetaPath) } then {
				fileRemove(path: saveStdlibMetaPath);
			}
			local String is tmpTag: "{{Process:getPid()}}_{{Process:clockMs()}}";
			local Boolean is allSaved: true;
			local [String] is savedObjs: [];
			range 0 saveStdlibObjs:length() { (Int is si)
				if { allSaved } then {
					local String is dstObj: saveStdlibObjs:get(index: si);
					local String is srcObj: "{{saveStdlibLls:get(index: si)}}.o";
					local String is tmpObj: "{{dstObj}}.tmp.{{tmpTag}}";
					local String is objBytes: File:fileReadResult(path: srcObj):unwrapOr(default: '');
					if { objBytes:length() > 0 && fileWrite(path: tmpObj, content: objBytes) } then {
						if { replaceFileAtomically(src: tmpObj, dst: dstObj) } then {
							savedObjs:push(item: dstObj);
						} else {
							allSaved: false;
						}
					} else {
						fileRemove(path: tmpObj);
						allSaved: false;
					}
				}
			}
			if { !allSaved } then {
				each savedObjs { (String is ob) fileRemove(path: ob); }
			} else if { saveStdlibMetaPath != '' && saveStdlibMetaData != '' } then {
				local String is tmpMeta: "{{saveStdlibMetaPath}}.tmp.{{tmpTag}}";
				if { fileWrite(path: tmpMeta, content: saveStdlibMetaData) } then {
					replaceFileAtomically(src: tmpMeta, dst: saveStdlibMetaPath);
				} else {
					fileRemove(path: tmpMeta);
				}
			}
		}
		shardObjPaths:each(action: local Function(String is op){
			fileRemove(path: op);
		});
		return llStat;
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
		if { !debugMode } then {
			cArgs:add(item: '-ffunction-sections');
			cArgs:add(item: '-fdata-sections');
		}
		if { nativeCpu } then { cArgs:add(item: '-march=native'); }
		if { debugMode } then { cArgs:add(item: '-g'); }
		if { useThinLto } then { cArgs:add(item: '-flto=thin'); }
		local Int is llStat: Process:execute(command: 'clang', args: cArgs);
		if { emitLlvmPath == '' } then { fileRemove(path: tempLlPath); }
		if { llStat == 0 } then {
			local Array of String is linkArgs: Array([tempObjPath]);
			extraLinkObjs:each(action: local Function(String is obj){ if { obj != '' } then { linkArgs:add(item: obj); } });
			linkArgs:add(item: runtimeO);
			linkArgs:add(item: '-o');
			linkArgs:add(item: outputPath);
			linkArgs:add(item: '-pthread');
			linkArgs:add(item: '-lm');
			appendCommonLinkFlags(
				args: linkArgs, llOsFlags: llOsFlags, usesWindow: usesWindow,
				extraLinkArg: extraLinkArg, debugMode: debugMode, withSections: true
			);
			if { useThinLto } then { appendThinLtoLinkFlags(args: linkArgs); }
			llStat: Process:execute(command: 'clang', args: linkArgs);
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

	local Function is collectSourceDirs(Cli is cli, Array of String is sourceDirs){
		local Function is addRaw: local Function(String is raw){
			if { raw != '' } then {
				raw:split(delimiter: "\n"):each(action: local Function(String is line){
					line:split(delimiter: ','):each(action: local Function(String is item){
						local String is trimmed: item:trim();
						if { trimmed != '' } then { sourceDirs:add(item: trimmed); }
					});
				});
			}
		};
		addRaw(raw: cli:getString(name: 'source-dir'));
		addRaw(raw: cli:getString(name: 'source-dirs'));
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
		local Boolean is releaseMode: (cli:getBool(name: 'release') || cli:getBool(name: 'prod')) && !cli:getBool(name: 'debug');
		local Boolean is debugMode: !releaseMode;
		local Boolean is nativeCpu: cli:getString(name: 'cpu') == 'native';
		local Boolean is quiet: cli:getBool(name: 'quiet');
		local Int is defaultThreads: Process:threadCount() / 2;
		if { defaultThreads < 1 } then { defaultThreads: 1; }
		local Int is threadCount: if({ cli:has(name: 'threads') }, {
			cli:getInt(name: 'threads', default: defaultThreads)
		}, { defaultThreads });
		if { threadCount < 1 } then { threadCount: 1; }
		local Array of String is sourceDirs: Array();
		collectSourceDirs(cli: cli, sourceDirs: sourceDirs);

		local String is emitLlvmPath: args:getString(key: 'emit-llvm');
		local String is emitRuntimePath: args:getString(key: 'emit-runtime');
		if { inputPath == '' && emitRuntimePath == '' } then {
			cli:printHelp();
			Process:exit(status: 2);
		}
		if { emitRuntimePath != '' } then {
			fileWrite(path: emitRuntimePath, content: RuntimePrelude():emitRuntime());
		}
		if { outputPath == '' && emitLlvmPath == '' && emitRuntimePath != '' } then { return; }
		if { !fileExists(path: inputPath) } then {
			Stderr:line("Error: Source file not found: {{inputPath}}");
			Process:exit(status: 1);
		}
		if { outputPath == '' && emitLlvmPath == '' } then {
			Stderr:line('Error: Missing output binary path (-o <output_binary>)');
			Process:exit(status: 2);
		}

		local String is source: fileRead(path: inputPath, default: '');
		local Int is specLines: source:lines():length();
		local Int is t0: Process:clockMs();
		local CompilationReport is report: (quiet: quiet);

		local Int is exitCode: 0;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			exitCode: runPipeline(
				cli: cli, args: args, inputPath: inputPath, outputPath: outputPath, emitLlvmPath: emitLlvmPath,
				sourceDirs: sourceDirs, specLines: specLines, t0: t0, debugMode: debugMode,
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
		local Int is optT0: Process:clockMs();
		if { !args:has(key: 'no-opt') } then {
			local OptimizerPipeline is optPipe: (assumeSimd: nativeCpu, debugMode: debugMode);
			optPipe:runScoped(mod: irMod, scope: scope, threads: threadCount);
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
		Int is specLines,
		Int is t0,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Int is threadCount,
		ThreadScope is scope,
		CompilationReport is report
	){
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: debugMode);
		if { optFlag == '' } then { return 2; }
		local Boolean is explicitLto: cli:getBool(name: 'lto');
		local Boolean is useThinLto: (explicitLto || !debugMode) && !cli:getBool(name: 'no-lto') && !cli:getBool(name: 'debug');
		if { useThinLto && !hasThinLtoLinker() } then {
			if { explicitLto } then {
				Stderr:line("Error: --lto requires 'ld.lld' on PATH (install lld or pass --no-lto).");
				return 2;
			}
			Stderr:line("Notice: 'ld.lld' not found; building --release without ThinLTO.");
			useThinLto: false;
		}
		Process:monitorStart(scope: scope);
		if { cli:getBool(name: 'clean-cache') } then {
			PackageCacheKey:clearIrCache();
		}
		local Boolean is useShardsCfg: emitLlvmPath == '' && outputPath != ''
			&& outputPath != '/dev/null' && outputPath != 'nul' && outputPath != 'NUL' && threadCount > 1;
		local Boolean is useStdlibCache: useShardsCfg && !cli:getBool(name: 'debug') && !cli:getBool(name: 'no-cache');
		local String is stdlibFlagsKey: "opt={{optFlag}}|lto={{useThinLto}}|dbg={{debugMode}}|noopt={{cli:getBool(name: 'no-opt')}}|cpu={{nativeCpu}}|os={{Process:osName()}}";
		local IrModule is irMod: loadCheckAndBuildIr(
			inputPath: inputPath, sourceDirs: sourceDirs, useStdlibCache: useStdlibCache,
			stdlibCacheFlags: stdlibFlagsKey, scope: scope, threadCount: threadCount, report: report
		);
		if { builtFailed } then {
			Process:monitorStop();
			return 1;
		}

		# 4. IR optimization passes.
		runIrOptimization(args: args, debugMode: debugMode, nativeCpu: nativeCpu, irMod: irMod, scope: scope, threadCount: threadCount, report: report);

		# 5. LLVM IR emission.
		local Int is emitT0: Process:clockMs();
		local LlvmEmitter is emitter: ();
		emitter:debugMode: debugMode;
		local Boolean is useShards: emitLlvmPath == '' && outputPath != ''
			&& outputPath != '/dev/null' && outputPath != 'nul' && outputPath != 'NUL'
			&& threadCount > 1 && (irMod:functions:length() >= 32 || builtCachedStdlibObjPaths:length() > 0 || builtHasPendingStdlibCache);
		local Int is llLines: 0;
		local String is tempLlPath: emitLlvmPath;
		local Array of String is shardLlPaths: Array();
		local Int is pathHash: 5381;
		times outputPath:length() { (Int is hi)
			pathHash: ((pathHash * 33) + outputPath:byteAt(index: hi)) & 2147483647;
		}
		local String is tmpTok: "{{Process:getPid()}}_{{Process:clockMs()}}_{{pathHash}}";
		local [String] is saveStdlibLls: [];
		local [String] is saveStdlibObjs: [];
		local String is saveStdlibMetaPath: '';
		local String is saveStdlibMetaData: '';
		if { useShards } then {
			local Int is nShards: if({ threadCount > 8 }, { 8 }, { threadCount });
			if { builtHasPendingStdlibCache } then {
				emitter:skipEmitFnNames: builtStdlibFnNames;
			}
			local [String] is shardTexts: emitter:emitShardsScoped(mod: irMod, scope: scope, shards: nShards);
			local String is shardPrefix: "{{Uri:systemTempDir()}}/_spec_shard_{{tmpTok}}_";
			range 0 shardTexts:length() { (Int is si)
				local String is sText: shardTexts:get(index: si);
				llLines: llLines + sText:countByte(byteVal: 10);
				local String is sPath: "{{shardPrefix}}{{si}}.ll";
				fileWrite(path: sPath, content: sText);
				shardLlPaths:add(item: sPath);
			}
			if { builtHasPendingStdlibCache } then {
				local [String] is stdTexts: emitter:emitSelectedShardsScoped(
					mod: irMod, fnNames: builtStdlibFnNames, scope: scope, shards: 4
				);
				local String is irDir: PackageCacheKey:irCacheDir();
				range 0 stdTexts:length() { (Int is ssi)
					local String is stText: stdTexts:get(index: ssi);
					llLines: llLines + stText:countByte(byteVal: 10);
					local String is sLlPath: "{{Uri:systemTempDir()}}/_spec_stdlib_{{tmpTok}}_{{ssi}}.ll";
					local String is sObjPath: "{{irDir}}/stdlib_{{builtStdlibCacheKey}}_{{ssi}}.o";
					fileWrite(path: sLlPath, content: stText);
					shardLlPaths:add(item: sLlPath);
					saveStdlibLls:push(item: sLlPath);
					saveStdlibObjs:push(item: sObjPath);
				}
				saveStdlibMetaPath: "{{irDir}}/stdlib_{{builtStdlibCacheKey}}.meta";
				saveStdlibMetaData: IrBinaryCodec:encodeStdlibMeta(
					mod: irMod,
					startString: builtStdlibStartStr,
					endString: builtStdlibEndStr,
					startGlobal: builtStdlibStartGlob,
					endGlobal: builtStdlibEndGlob,
					startVisit: builtStdlibStartVis,
					endVisit: builtStdlibEndVis,
					startStruct: builtStdlibStartSt,
					endStruct: builtStdlibEndSt,
					unitVariants: builtStdlibUnitVariants,
					anonCounter: builtStdlibSavedAnon,
					fns: builtStdlibFnsList,
					shardCount: stdTexts:length()
				);
			}
		} else {
			local String is llText: emitter:emitModuleScoped(mod: irMod, scope: scope, threads: threadCount);
			llLines: llText:countByte(byteVal: 10);
			if { tempLlPath == '' } then { tempLlPath: "{{Uri:systemTempDir()}}/_spec_stage_{{tmpTok}}.ll"; }
			fileWrite(path: tempLlPath, content: llText);
		}
		local Int is genMs: Process:clockMs() - builtIrGenT0;
		local Int is emitMs: Process:clockMs() - emitT0;
		local Int is emitPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 5, total: 6, label: "emitting LLVM IR · {{llLines}} lines · {{emitPeakMb}} MB");
		local String is shardLabel: if({ useShards }, { "{{shardLlPaths:length()}} parallel shard(s)" }, { 'single module' });
		report:substep(label: "wrote {{shardLabel}}", detail: "{{emitMs}}ms");

		if { outputPath == '' || outputPath == '/dev/null' || outputPath == 'nul' || outputPath == 'NUL' } then {
			if { emitLlvmPath == '' } then { fileRemove(path: tempLlPath); }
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
		local String is runtimeO: ensureRuntimeObject(args: args, report: report);
		if { runtimeO == '' } then {
			shardLlPaths:each(action: local Function(String is sp){ fileRemove(path: sp); });
			if { emitLlvmPath == '' && tempLlPath != '' } then { fileRemove(path: tempLlPath); }
			Process:monitorStop();
			return 1;
		}
		if { Process:osName() == 'linux' && builtUsesAudio && !fileExists(path: '/usr/include/alsa/asoundlib.h') } then {
			Stderr:line("Notice: Program uses base:audio. Install libasound2-dev (Debian/Ubuntu) or alsa-lib-devel (Fedora/RHEL) if headers are missing.");
		}
		local String is extraLinkArg: args:getString(key: 'link-arg');
		local String is linkObjRaw: args:getString(key: 'link-obj');
		local Array of String is extraLinkObjs: if({ linkObjRaw != '' }, { linkObjRaw:split(delimiter: "\n") }, { Array() });
		local Array of String is llOsFlags: OsLinkFlags(noPie: true):flags();
		local Int is llCcT0: Process:clockMs();
		if { builtCachedStdlibObjPaths:length() > 0 } then {
			each builtCachedStdlibObjPaths { (String is op)
				extraLinkObjs:add(item: op);
			}
			report:substep(label: "stdlib cache hit ({{builtCachedStdlibObjPaths:length()}} shards)", detail: 'cached');
		}
		local Int is llStat: if({ useShards }, {
			compileShardsWithClang(
				shardLlPaths: shardLlPaths, runtimeO: runtimeO, outputPath: outputPath, optFlag: optFlag,
				useThinLto: useThinLto, debugMode: debugMode, nativeCpu: nativeCpu, usesWindow: builtUsesWindow,
				extraLinkArg: extraLinkArg, extraLinkObjs: extraLinkObjs, llOsFlags: llOsFlags,
				scope: scope, report: report,
				saveStdlibLls: saveStdlibLls, saveStdlibObjs: saveStdlibObjs,
				saveStdlibMetaPath: saveStdlibMetaPath, saveStdlibMetaData: saveStdlibMetaData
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
			Process:monitorStop();
			Stderr:line("Error: clang failed on LLVM IR with exit status {{llStat}}");
			return 1;
		}
		local Int is binBytes: Dir:fileSize(path: outputPath);
		report:stage(n: 6, total: 6, label: "compiling (clang {{optFlag}}) · {{ccMs}}ms");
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
