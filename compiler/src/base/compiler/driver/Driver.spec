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
		['base', 'sys', as Dir()],
		['base', 'compiler', Error],
		['base', 'compiler', 'ast', [AstBinaryCodec, ProgramNode, ClassInfo, Member, MemberKind, Parameter, Type, Expression, CallData, NamedArg]],
		['base', 'compiler', 'checker', [TypeChecker, TypeError]],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'plugin', [BackendBuildConfig, BackendRegistry, IBackendPlugin, PluginRegistry, PluginScopeMap]],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'plugin', 'specllvm', SpecLlvmPlugin],
		['base', 'plugin', 'specnative', SpecNativePlugin],
		['base', 'compiler', 'driver', [BuildResult, CompilationReport, OsLinkFlags]],
		['base', 'compiler', 'ir', [
			ClassAbiHash, IrBlock, IrFunction, IrInst, IrModule, IrStruct, IrType, LibCachePolicy, LibCacheProbeJob, LibCacheProbeResult,
			LibCacheSlice, LibCacheVerifier, LibMetaSummary, NamespaceMerkleHasher, as IrBinaryCodec(), as PackageCacheKey()
		]],
		['base', 'compiler', 'opt', [OptimizerPipeline, IrInlinePass]],
		['base', 'compiler', 'lower', IrBuilder],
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
	PluginRegistry is plugins: ();
	PluginScopeMap is pluginScopes: ();
	BackendRegistry is backends: ();
	Array of String is backendOrder: Array(['specllvm']);
	String is configuredBuildMode: '';
	local Boolean is hasExplicitPlugins: false;

	## Sets the [PluginRegistry] forwarded to [Loader] and [TypeChecker].
	Function is setPlugins(PluginRegistry is plugins){
		:plugins: plugins;
		pluginScopes:setDefault(reg: plugins);
		hasExplicitPlugins: true;
	}

	## Sets the per-source-root [PluginScopeMap] forwarded to [Loader] and [TypeChecker].
	Function is setPluginScopes(PluginScopeMap is scopes){
		pluginScopes: scopes;
		plugins: scopes:defaultPlugins;
		hasExplicitPlugins: true;
	}

	## Registers a custom [IBackendPlugin] and selects it as the active backend.
	Function is setBackend(IBackendPlugin is backend){
		backends:register(plugin: backend);
		backendOrder: Array([backend:name()]);
	}

	local Function is registerBuiltinBackend(String is name){
		local String is nm: name:trim();
		if { nm == '' || backends:has(name: nm) } then { return; }
		if { nm == 'specllvm' } then {
			backends:register(plugin: SpecLlvmPlugin());
			return;
		}
		if { nm == 'specnative' } then {
			backends:register(plugin: SpecNativePlugin());
			return;
		}
		Stderr:line("Error: Unknown backend '{{nm}}'. Available: specllvm, specnative");
		Process:exit(status: 2);
	}

	local Function of String is resolveBuildMode(Boolean is debugMode, String is optFlag, Boolean is useThinLto){
		if { configuredBuildMode != '' } then { return configuredBuildMode; }
		if { debugMode } then { return 'debug'; }
		if { useThinLto || optFlag == '-O2' || optFlag == '-O3' || optFlag == '-Os' || optFlag == '-Oz' } then {
			return 'release';
		}
		return 'dev';
	}

	local Function of String is peekBackendName(String is targetOs, String is buildMode){
		if { backendOrder:length() == 0 } then { return 'specllvm'; }
		times backendOrder:length() { (Int is bi)
			registerBuiltinBackend(name: backendOrder:get(index: bi, default: ''));
		}
		local Int is pickedIdx: backends:findFirstSupportedIndex(
			order: backendOrder, targetOs: targetOs, buildMode: buildMode
		);
		if { pickedIdx < 0 } then { return ''; }
		return backendOrder:get(index: pickedIdx, default: '');
	}

	local Function of IBackendPlugin is activeBackend(String is targetOs, String is buildMode){
		if { backendOrder:length() == 0 } then {
			backendOrder: Array(['specllvm']);
		}
		times backendOrder:length() { (Int is bi)
			registerBuiltinBackend(name: backendOrder:get(index: bi, default: ''));
		}
		local Int is pickedIdx: backends:findFirstSupportedIndex(
			order: backendOrder, targetOs: targetOs, buildMode: buildMode
		);
		if { pickedIdx < 0 } then {
			Stderr:line("Error: No configured backend supports target OS '{{targetOs}}' and build mode '{{buildMode}}'. Tried: {{backendOrder:join(separator: ', ')}}");
			Process:exit(status: 2);
		}
		local String is pickedName: backendOrder:get(index: pickedIdx, default: '');
		if { pickedIdx > 0 } then {
			Stderr:line("[spec] Backend fallback: '{{backendOrder:get(index: 0, default: '')}}' does not support ({{targetOs}}, {{buildMode}}); using '{{pickedName}}'.");
		}
		return backends:get(name: pickedName);
	}

	local Function is registerBuiltinPlugin(PluginRegistry is reg, String is name){
		local String is nm: name:trim();
		if { nm == '' } then { return; }
		if { nm == 'specobj' } then {
			reg:register(plugin: SpecObjPlugin());
			return;
		}
		if { nm == 'specstruct' } then {
			reg:register(plugin: SpecStructPlugin());
			return;
		}
		Stderr:line("Error: Unknown built-in plugin '{{nm}}'. Available: specobj, specstruct");
		Process:exit(status: 2);
	}

	local Function is configurePluginsFromCli(Cli is cli){
		local String is rawBuildMode: cli:getString(name: 'build-mode'):trim():toLower();
		if { rawBuildMode != '' } then {
			configuredBuildMode: rawBuildMode;
		}
		local String is rawBackend: cli:getString(name: 'backend');
		if { rawBackend != '' } then {
			local Array of String is parsedOrder: Array();
			rawBackend:split(delimiter: "\n"):each(action: local Function(String is line){
				line:split(delimiter: ','):each(action: local Function(String is item){
					local String is nm: item:trim();
					if { nm != '' } then { parsedOrder:add(item: nm); }
				});
			});
			if { parsedOrder:length() > 0 } then {
				backendOrder: parsedOrder;
			}
		}
		if { !hasExplicitPlugins } then {
			local PluginRegistry is projReg: PluginRegistry:coreOnly();
			local String is rawPlugins: cli:getString(name: 'plugin');
			if { rawPlugins != '' } then {
				rawPlugins:split(delimiter: "\n"):each(action: local Function(String is line){
					line:split(delimiter: ','):each(action: local Function(String is item){
						registerBuiltinPlugin(reg: projReg, name: item);
					});
				});
			}
			plugins: projReg;
			pluginScopes:setDefault(reg: projReg);
			hasExplicitPlugins: true;
		}
		local String is rawDirPlugins: cli:getString(name: 'dir-plugin');
		if { rawDirPlugins != '' } then {
			rawDirPlugins:split(delimiter: "\n"):each(action: local Function(String is entry){
				local String is trimmed: entry:trim();
				if { trimmed != '' } then {
					local Int is eqIdx: trimmed:indexOf(search: '=', default: -1);
					if { eqIdx <= 0 } then {
						Stderr:line("Error: Invalid --dir-plugin '{{trimmed}}'; expected <dir>=<plugin1,plugin2>.");
						Process:exit(status: 2);
					}
					local String is dirPath: trimmed:substring(start: 0, end: eqIdx):trim();
					local String is pCsv: trimmed:substring(start: eqIdx + 1, end: trimmed:length()):trim();
					local PluginRegistry is dirReg: PluginRegistry:coreOnly();
					if { pCsv != '' } then {
						pCsv:split(delimiter: ','):each(action: local Function(String is item){
							registerBuiltinPlugin(reg: dirReg, name: item);
						});
					}
					pluginScopes:addRoot(dir: dirPath, reg: dirReg);
				}
			});
		}
	}

	local Function of Boolean is classHasMapInit(ClassInfo is c){
		local Int is mi: 0;
		while { mi < c:members:length() } {
			local Member is m: c:members:get(index: mi);
			if { m:name == 'init' && m:kind == MemberKind:METHOD && m:params:length() == 1 } then {
				local Parameter is p: m:params:get(index: 0);
				if { p:paramType:name == 'Map' && !p:isVariadic } then { return true; }
			}
			mi++;
		}
		return false;
	}

	local Function of Boolean is inheritsMapInit(ClassInfo is c, Map of ClassInfo is byName){
		local Array of String is queue: Array();
		local Map of Boolean is seen: Map();
		if { c:baseClass != '' } then { queue:add(item: c:baseClass); }
		each c:baseClasses { (String is pn) queue:add(item: pn); }
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is curName: queue:get(index: qi, default: '');
			qi++;
			if { curName != '' && !seen:has(key: curName) } then {
				seen:set(key: curName, value: true);
				if { byName:has(key: curName) } then {
					local ClassInfo is pCls: byName:get(key: curName, default: c);
					if { classHasMapInit(c: pCls) } then { return true; }
					if { pCls:baseClass != '' } then { queue:add(item: pCls:baseClass); }
					each pCls:baseClasses { (String is gp) queue:add(item: gp); }
				}
			}
		}
		return false;
	}

	local Function of String is resolveEntryClass(ProgramNode is program, String is inputPath){
		if { program:classes:length() == 0 } then {
			Stderr:line('Error: No class definitions found in source file.');
			return '';
		}
		local Map of ClassInfo is byName: Map();
		local [ClassInfo] is rootClasses: [];
		times program:classes:length() { (Int is rci)
			local ClassInfo is c: program:classes:get(index: rci);
			if { c:name != '' && !byName:has(key: c:name) } then {
				byName:set(key: c:name, value: c);
			}
			if { c:sourceFile == inputPath && c:baseClass != 'Enum' } then {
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
			if { classHasMapInit(c: c) } then {
				entryName: c:name;
				entryClassInfo: c;
			}
			eci++;
		}
		if { entryName == '' } then {
			eci: 0;
			while { entryName == '' && eci < rootClasses:length() } {
				local ClassInfo is c: rootClasses:get(index: eci);
				if { inheritsMapInit(c: c, byName: byName) } then {
					entryName: c:name;
					entryClassInfo: c;
				}
				eci++;
			}
		}
		if { entryName == '' } then {
			eci: 0;
			while { entryName == '' && eci < rootClasses:length() } {
				local ClassInfo is c: rootClasses:get(index: eci);
				local Int is mi: 0;
				while { entryName == '' && mi < c:members:length() } {
					local Member is m: c:members:get(index: mi);
					if { m:name == 'init' && m:kind == MemberKind:METHOD && m:params:length() == 0 && !m:isAbstract } then {
						entryName: c:name;
						entryClassInfo: c;
					}
					mi++;
				}
				eci++;
			}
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

	local Function is reparseOmittedWithoutCache(
		ProgramNode is program,
		Loader is loader,
		ThreadScope is scope,
		Int is threads
	){
		local [String] is omitted: [];
		local Map of Boolean is seen: Map();
		each program:classes { (ClassInfo is ncCls)
			if { ncCls:bodiesOmitted && ncCls:sourceFile != '' && !seen:has(key: ncCls:sourceFile) } then {
				seen:set(key: ncCls:sourceFile, value: true);
				omitted:push(item: ncCls:sourceFile);
			}
		}
		if { omitted:length() > 0 } then {
			loader:reparseOmittedFiles(program: program, paths: omitted, scope: scope, threads: threads);
		}
	}

	local Function is buildOsShardModules(
		IrBuilder is irb,
		String is entryName,
		IrModule is mainMod,
		String is mainOs,
		BuildResult is br
	){
		mainMod:splitOsShards: true;
		local [String] is shardOses: ['linux', 'macos', 'windows'];
		each shardOses { (String is osNm)
			if { osNm == mainOs } then {
				br:osShardMods:set(key: osNm, value: mainMod);
			} else {
				local IrModule is osMod: irb:buildOsShardModule(osName: osNm, mainMod: mainMod, entryClass: entryName);
				br:osShardMods:set(key: osNm, value: osMod);
			}
		}
	}

	local Function of Boolean is reportIrBuilderDiagnostics(
		IrBuilder is irb,
		String is inputPath,
		CompilationReport is report
	){
		if { irb:warnings:length() > 0 } then {
			times irb:warnings:length() { (Int is iwi)
				local String is wMsg: irb:warnings:get(index: iwi);
				report:diagnostic(severity: 'warning', source: 'ir', code: '', file: inputPath, lineNum: 0, col: 0, message: wMsg, formatted: wMsg);
			}
		}
		if { irb:errors:length() == 0 } then { return false; }
		local Boolean is useColor: Ansi:isTty() && !report:jsonMode;
		times irb:errors:length() { (Int is iei)
			local Error is ie: irb:errors:get(index: iei);
			report:diagnostic(
				severity: 'error',
				source: 'ir',
				code: ie:getCode():value(),
				file: ie:getLocation():file,
				lineNum: ie:getLocation():line,
				col: ie:getLocation():col,
				message: ie:getMessage(),
				formatted: ie:format(color: useColor)
			);
		}
		if { !report:jsonMode } then {
			Stderr:line("Compilation aborted: {{irb:errors:length()}} code generation error(s).");
		}
		return true;
	}

	## Runs Stages 1–3 (load, typecheck, entry resolution, IR construction) in
	## its own frame so the AST (`program`) and `IrBuilder` are reclaimed before
	## optimization and LLVM IR emission begin.
	local Function of BuildResult is loadCheckAndBuildIr(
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
		String is sharedCompFp: '',
		Boolean is debugMode: false,
		Boolean is retainThinAst: false,
		Boolean is useIrSliceCache: false
	){
		local BuildResult is br: ();
		if { !hasExplicitPlugins && plugins:isEmpty() && !plugins:explicitEmpty && !pluginScopes:hasScopedRoots() } then {
			plugins: PluginRegistry:coreOnly();
			pluginScopes:setDefault(reg: plugins);
		}

		# 1. Multi-file module loading and dependency resolution.
		report:stageStart(n: 1, total: 6, phase: 'load', label: 'loading packages');
		local Int is loadT0: Process:clockMs();
		local String is compFp: sharedCompFp;
		if { useLibCache && compFp == '' } then {
			compFp: PackageCacheKey:compilerFingerprint(exePath: Dir:exePath());
		}
		local String is entryNorm: LibCachePolicy:normPath(rawPath: inputPath);
		local Loader is loader: if({ useSharedLoader }, { sharedLoader }, { Loader() });
		loader:entryFilePath: entryNorm;
		if { !useSharedLoader } then {
			configureLoader(
				loader: loader, libDirs: libDirs, sourceDirs: sourceDirs,
				useLibCache: useLibCache, compFp: compFp, astFlags: astFlagsForOs(targetOs: targetOs), entryFilePath: entryNorm
			);
		}
		local ProgramNode is program: loader:loadProgramScoped(rootPath: inputPath, scope: scope, threads: threadCount);
		br:loadMs: Process:clockMs() - loadT0;

		scanLoadedProgram(program: program, br: br, report: report);
		local Int is classCount: br:classCount;
		local Int is methodCount: br:methodCount;
		local Int is loadedFiles: loader:loadedFileCount();
		local Int is loadPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 1, total: 6, label: "loading packages · {{loadedFiles}} files, {{classCount}} classes · {{loadPeakMb}} MB");
		report:substep(label: "Parsing across {{threadCount}} thread(s)");
		if { loader:astCacheHits > 0 } then {
			report:substep(label: "AST cache hit ({{loader:astCacheHits}}/{{loadedFiles}} files)", detail: 'cached');
		}
		report:substep(label: "Parsed {{methodCount}} methods & synthesized instance imports", detail: "{{br:loadMs}}ms");
		if { reportLoaderErrors(loader: loader, report: report) || report:isCancelled() } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			br:failed: true;
			return br;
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
				br: br, verifiedLibPaths: sharedVerifiedLibPaths,
				requireObjShards: !useIrSliceCache, entryFilePath: entryNorm
			);
		} else {
			reparseOmittedWithoutCache(program: program, loader: loader, scope: scope, threads: threadCount);
		}
		local TypeChecker is tc: ();
		tc:setPluginScopes(scopes: pluginScopes);
		local [TypeError] is typeErrors: tc:checkProgramScoped(program: program, scope: scope, threads: threadCount);
		br:checkMs: Process:clockMs() - checkT0;
		local Int is errCount: typeErrors:length();
		if { errCount == 0 && useLibCache && compFp != '' && speciCacheDir != '' && pendingSpeciKeys:keys():length() > 0 } then {
			captureLibrarySpeciBlobs(
				program: program, tc: tc, libDirs: libDirs,
				pendingKeys: pendingSpeciKeys, astDir: speciCacheDir, br: br,
				entryFilePath: entryNorm
			);
		}
		if { useSharedLoader && useLibCache && errCount == 0 } then {
			cacheVerifiedBatchLibraries(
				program: program, loader: loader, tc: tc, typeErrors: typeErrors,
				verifiedLibPaths: sharedVerifiedLibPaths
			);
		}
		tc:cleanup();
		local Int is checkPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 2, total: 6, label: "type checking · {{errCount}} errors · {{checkPeakMb}} MB");
		local Int is checkedNow: classCount - skippedTcClasses;
		report:substep(label: "checked {{checkedNow}} classes across {{threadCount}} thread(s)", detail: "{{br:checkMs}}ms");
		if { errCount > 0 || report:isCancelled() } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			if { errCount > 0 } then { reportTypeErrors(typeErrors: typeErrors, report: report); }
			br:failed: true;
			return br;
		}

		# 3. Entry resolution + IR construction.
		runIrBuildStage(
			program: program, inputPath: inputPath, loader: loader, useSharedLoader: useSharedLoader,
			useLibCache: useLibCache, useIrSliceCache: useIrSliceCache, libDirs: libDirs, libCacheFlags: libCacheFlags, compFp: compFp,
			targetOs: targetOs, emitOsShardsDir: emitOsShardsDir, debugMode: debugMode,
			retainThinAst: retainThinAst, scope: scope, threadCount: threadCount, br: br, report: report
		);
		return br;
	}

	local Function of String is astFlagsForOs(String is targetOs){
		local String is effOs: if({ targetOs != '' }, { targetOs }, { Process:osName() });
		return "ast|os={{effOs}}";
	}

	local Function is configureLoader(
		Loader is loader,
		[String] is libDirs,
		Array of String is sourceDirs,
		Boolean is useLibCache,
		String is compFp,
		String is astFlags,
		String is entryFilePath: ''
	){
		loader:setPluginScopes(scopes: pluginScopes);
		loader:entryFilePath: entryFilePath;
		loader:setLibDirs(dirs: libDirs);
		if { useLibCache && compFp != '' } then {
			loader:astCacheDir: PackageCacheKey:astCacheDir();
			loader:astCacheCompilerId: compFp;
			loader:astCacheFlags: astFlags;
		}
		sourceDirs:each(action: local Function(String is d){
			loader:addSourceDir(dir: d);
		});
	}

	local Function is scanLoadedProgram(ProgramNode is program, BuildResult is br, CompilationReport is report){
		local Int is classCount: program:classes:length();
		local Int is methodCount: 0;
		times classCount { (Int is ci)
			local ClassInfo is c: program:classes:get(index: ci);
			local String is qn: c:fullQualifiedName();
			if { qn == 'base:audio:Audio' } then { br:usesAudio: true; }
			if { qn == 'base:sys:Window' } then { br:usesWindow: true; }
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
		br:classCount: classCount;
		br:methodCount: methodCount;
	}

	local Function is rehydrateOmittedGenericTemplates(
		ProgramNode is program,
		Loader is loader,
		[String] is paths,
		ThreadScope is scope,
		Int is threads
	){
		if { paths:length() == 0 } then { return; }
		local [ClassInfo] is savedSpecs: [];
		each program:classes { (ClassInfo is pc)
			if { pc:isSpecializedGeneric } then {
				savedSpecs:push(item: pc);
			}
		}
		loader:reparseOmittedFiles(program: program, paths: paths, scope: scope, threads: threads);
		local Map of Boolean is pathSet: Map();
		each paths { (String is fp) pathSet:set(key: fp, value: true); }
		local [Boolean] is savedSkips: [];
		each program:classes { (ClassInfo is cls)
			savedSkips:push(item: cls:skipBodyCheck);
			cls:skipBodyCheck: !pathSet:has(key: cls:sourceFile);
		}
		local TypeChecker is reTc: ();
		reTc:skipAnnotateSkippedDefaults: true;
		reTc:setPluginScopes(scopes: pluginScopes);
		reTc:checkProgramScoped(program: program, scope: scope, threads: threads);
		reTc:cleanup();
		times savedSkips:length() { (Int is si)
			local ClassInfo is sc: program:classes:get(index: si);
			if { pathSet:has(key: sc:sourceFile) } then {
				sc:skipBodyCheck: false;
			} else {
				sc:skipBodyCheck: savedSkips:get(index: si);
			}
		}
		local Map of Boolean is presentSpecs: Map();
		each program:classes { (ClassInfo is pc2)
			if { pc2:isSpecializedGeneric } then {
				presentSpecs:set(key: "{{pc2:namespaceJoined()}}|{{pc2:qualifiedName()}}", value: true);
			}
		}
		each savedSpecs { (ClassInfo is sp)
			local String is sk: "{{sp:namespaceJoined()}}|{{sp:qualifiedName()}}";
			if { !presentSpecs:has(key: sk) } then {
				presentSpecs:set(key: sk, value: true);
				program:classes:push(item: sp);
			}
		}
	}

	local Function is runIrBuildStage(
		ProgramNode is program,
		String is inputPath,
		Loader is loader,
		Boolean is useSharedLoader,
		Boolean is useLibCache,
		Boolean is useIrSliceCache,
		[String] is libDirs,
		String is libCacheFlags,
		String is compFp,
		String is targetOs,
		String is emitOsShardsDir,
		Boolean is debugMode,
		Boolean is retainThinAst,
		ThreadScope is scope,
		Int is threadCount,
		BuildResult is br,
		CompilationReport is report
	){
		report:stageStart(n: 3, total: 6, phase: 'ir', label: 'building IR');
		local String is entryName: resolveEntryClass(program: program, inputPath: inputPath);
		if { entryName == '' } then {
			if { !useSharedLoader } then { loader:cleanup(); }
			br:failed: true;
			return;
		}
		br:irGenT0: Process:clockMs();
		local IrBuilder is irb: ();
		irb:targetOs: targetOs;
		irb:preserveAllOsBodies: emitOsShardsDir != '';
		irb:debugMode: debugMode;
		irb:threads: threadCount;
		irb:entryInitOwner: entryInitOwner;
		irb:entryInitOverloadIndex: entryInitOverloadIndex;
		irb:entryInitTakesMap: entryInitTakesMap;
		if { useLibCache && compFp != '' } then {
			irb:useLibCache: true;
			irb:useIrSliceCache: useIrSliceCache;
			irb:entryFilePath: LibCachePolicy:normPath(rawPath: inputPath);
			irb:libDirs: libDirs;
			irb:libCacheFlags: libCacheFlags;
			irb:libCacheCompilerId: compFp;
			irb:precomputedLibKeys: br:precomputedLibKeys;
			irb:preloadedMetaBySlice: br:preloadedMeta;
			irb:depMetaById: br:preloadedDepMeta;
			irb:merkleHasher: br:merkleHasher;
			irb:libColSuffix: br:libColSuffix;
			irb:onNeedReparseFiles: local Function([String] is rPaths){
				rehydrateOmittedGenericTemplates(
					program: program, loader: loader, paths: rPaths, scope: scope, threads: threadCount
				);
			};
		}
		local IrModule is irMod: irb:buildProgram(program: program, entryClass: entryName);
		if { emitOsShardsDir != '' } then {
			buildOsShardModules(
				irb: irb, entryName: entryName, mainMod: irMod,
				mainOs: irb:effectiveTargetOs(), br: br
			);
		}
		if { retainThinAst } then {
			br:astView:loadFromProgram(program: program, detachBodies: !useSharedLoader);
		}
		if { !useSharedLoader } then { loader:cleanup(); }
		br:irMod: irMod;
		br:cachedLibObjPaths: irb:cachedLibObjPaths;
		br:cachedIrSliceCount: irb:cachedIrSliceCount;
		br:pendingLibSlices: irb:pendingLibSlices;
		br:pendingLibFnNames: irb:pendingLibFnNames;
		local Map of Boolean is exportFns: Map();
		each irb:pendingLibFnNames:keys() { (String is ek)
			exportFns:set(key: ek, value: true);
		}
		irMod:cachedExportFns: exportFns;
		local Int is irBuildMs: Process:clockMs() - br:irGenT0;
		local Int is irPeakMb: Process:peakMemoryKb() / 1024;
		report:stage(n: 3, total: 6, label: "building IR · {{irMod:functions:length()}} functions, {{irMod:structs:length()}} structs · {{irPeakMb}} MB");
		report:substep(label: "entry '{{entryName}}' lowered to Spec IR", detail: "{{irBuildMs}}ms");
		if { reportIrBuilderDiagnostics(irb: irb, inputPath: inputPath, report: report) } then {
			br:failed: true;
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

	local Function of String is ensureConsolidatedLibArchive([String] is objPaths, String is tmpTok){
		if { objPaths:length() < 8 || Process:osName() == 'windows' } then { return ''; }
		local Array of String is sorted: Array();
		local Map of Boolean is seen: Map();
		each objPaths { (String is op)
			if { op != '' && !seen:has(key: op) } then {
				seen:set(key: op, value: true);
				sorted:add(item: op);
			}
		}
		if { sorted:length() < 8 } then { return ''; }
		Sort:sortStrings(values: sorted);
		local String is manifest: sorted:join(separator: "\n");
		local String is aKey: PackageCacheKey:fileAstCacheKey(
			compilerId: 'archive', flagsKey: 'v1', filePath: 'libbundle', source: manifest
		);
		local String is irDir: PackageCacheKey:irCacheDir();
		local String is dstA: "{{irDir}}/libbundle_{{aKey}}.a";
		if { fileExists(path: dstA) } then { return dstA; }
		local String is tmpA: "{{dstA}}.tmp.{{tmpTok}}.a";
		local Array of String is arArgs: Array(['rcs', tmpA]);
		sorted:each(action: local Function(String is op){ arArgs:add(item: op); });
		local Int is rc: Process:execute(command: 'ar', args: arArgs);
		if { rc == 0 && fileExists(path: tmpA) } then {
			if { replaceFileAtomically(src: tmpA, dst: dstA) } then { return dstA; }
			if { fileExists(path: dstA) } then { return dstA; }
		}
		fileRemove(path: tmpA);
		return '';
	}

	local Function is saveLibCacheSlice(LibCacheSlice is sl, String is tmpTag, BuildResult is br){
		if { sl:saveIrSlicePath != '' } then {
			if { sl:saveMetaPath != '' && fileExists(path: sl:saveMetaPath) } then { return; }
			if { sl:saveIrSliceData != '' } then {
				local String is tmpIr: "{{sl:saveIrSlicePath}}.tmp.{{tmpTag}}";
				if { !fileWrite(path: tmpIr, content: sl:saveIrSliceData) } then {
					fileRemove(path: tmpIr);
					return;
				}
				if { !replaceFileAtomically(src: tmpIr, dst: sl:saveIrSlicePath) } then {
					fileRemove(path: tmpIr);
					return;
				}
			} else if { !fileExists(path: sl:saveIrSlicePath) } then {
				return;
			}
			if { sl:saveInlineIrPath != '' && sl:saveInlineIrData != '' } then {
				local String is tmpInl: "{{sl:saveInlineIrPath}}.tmp.{{tmpTag}}";
				if { fileWrite(path: tmpInl, content: sl:saveInlineIrData) } then {
					if { !replaceFileAtomically(src: tmpInl, dst: sl:saveInlineIrPath) } then {
						fileRemove(path: tmpInl);
					}
				} else {
					fileRemove(path: tmpInl);
				}
			}
			if { sl:saveMetaPath != '' && sl:saveMetaData != '' } then {
				local String is tmpMeta: "{{sl:saveMetaPath}}.tmp.{{tmpTag}}";
				if { fileWrite(path: tmpMeta, content: sl:saveMetaData) } then {
					if { replaceFileAtomically(src: tmpMeta, dst: sl:saveMetaPath) } then {
						writeSliceCacheMarkers(sl: sl, tmpTag: tmpTag, br: br);
					}
				} else {
					fileRemove(path: tmpMeta);
				}
			}
			return;
		}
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
					writeSliceCacheMarkers(sl: sl, tmpTag: tmpTag, br: br);
				}
			} else {
				fileRemove(path: tmpMeta);
			}
		}
	}

	local Function is flushPendingSpeciBlobs(String is tmpTag, BuildResult is br){
		local Array of String is paths: br:pendingSpeciPaths:keys();
		if { paths:length() == 0 } then { return; }
		Dir:makeDirAll(path: PackageCacheKey:astCacheDir());
		each paths { (String is sp)
			local String is spDst: br:pendingSpeciPaths:get(key: sp, default: '');
			local String is spBlob: br:pendingSpeciBlobs:get(key: sp, default: '');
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

	local Function is writeSliceCacheMarkers(LibCacheSlice is sl, String is tmpTag, BuildResult is br){
		each sl:sourcePaths { (String is sp)
			if { br:pendingSpeciPaths:has(key: sp) } then {
				local String is spDst: br:pendingSpeciPaths:get(key: sp, default: '');
				local String is spBlob: br:pendingSpeciBlobs:get(key: sp, default: '');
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

	local Function is addTypeSurfaceDeps(Type is ty, Map of Boolean is seen, [String] is out){
		if { ty:name != '' && !seen:has(key: ty:name) } then {
			seen:set(key: ty:name, value: true);
			out:push(item: ty:name);
		}
		each ty:params { (Type is pt) addTypeSurfaceDeps(ty: pt, seen: seen, out: out); }
		each ty:fnParams { (Type is fp) addTypeSurfaceDeps(ty: fp, seen: seen, out: out); }
	}

	local Function is addExprSurfaceDeps(Expression is expr, Map of Boolean is seen, [String] is out){
		match expr when [
			Expression:Ident: local Function(String is nm){
				if { nm != '' && !seen:has(key: nm) } then {
					seen:set(key: nm, value: true);
					out:push(item: nm);
				}
			},
			Expression:UsingAs: local Function(String is clsName, [NamedArg] is args){
				if { clsName != '' && !seen:has(key: clsName) } then {
					seen:set(key: clsName, value: true);
					out:push(item: clsName);
				}
				each args { (NamedArg is na) addExprSurfaceDeps(expr: na:value, seen: seen, out: out); }
			},
			Expression:FieldAccess: local Function(Expression is obj, String is _f){
				addExprSurfaceDeps(expr: obj, seen: seen, out: out);
			},
			Expression:Call: local Function(CallData is cd){
				addExprSurfaceDeps(expr: cd:target, seen: seen, out: out);
				each cd:args { (NamedArg is na) addExprSurfaceDeps(expr: na:value, seen: seen, out: out); }
			},
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is it) addExprSurfaceDeps(expr: it, seen: seen, out: out); }
			},
			Expression:Binary: local Function(String is _op, Expression is lhs, Expression is rhs){
				addExprSurfaceDeps(expr: lhs, seen: seen, out: out);
				addExprSurfaceDeps(expr: rhs, seen: seen, out: out);
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				addExprSurfaceDeps(expr: operand, seen: seen, out: out);
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 } then {
					local String is rootSeg: segs:get(index: 0);
					if { rootSeg != '' && !seen:has(key: rootSeg) } then {
						seen:set(key: rootSeg, value: true);
						out:push(item: rootSeg);
					}
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				each keys { (Expression is k) addExprSurfaceDeps(expr: k, seen: seen, out: out); }
				each vals { (Expression is v) addExprSurfaceDeps(expr: v, seen: seen, out: out); }
			},
			Expression:Index: local Function(Expression is tgt, Expression is idx){
				addExprSurfaceDeps(expr: tgt, seen: seen, out: out);
				addExprSurfaceDeps(expr: idx, seen: seen, out: out);
			},
			Expression:AnonFn: local Function(Type is retTy, [Parameter] is params, [Statement] is _body){
				addTypeSurfaceDeps(ty: retTy, seen: seen, out: out);
				each params { (Parameter is ap)
					addTypeSurfaceDeps(ty: ap:paramType, seen: seen, out: out);
					if { ap:hasDefault } then { addExprSurfaceDeps(expr: ap:defaultExpr, seen: seen, out: out); }
				}
			},
			Expression:AnonClass: local Function(ClassInfo is acls, [NamedArg] is inArgs){
				collectClassSurfaceDeps(cls: acls, seen: seen, out: out);
				each inArgs { (NamedArg is ia) addExprSurfaceDeps(expr: ia:value, seen: seen, out: out); }
			},
			Expression:Cast: local Function(Expression is val, String is targetType, [Expression] is castArgs){
				addExprSurfaceDeps(expr: val, seen: seen, out: out);
				if { targetType != '' && !seen:has(key: targetType) } then {
					seen:set(key: targetType, value: true);
					out:push(item: targetType);
				}
				each castArgs { (Expression is ca) addExprSurfaceDeps(expr: ca, seen: seen, out: out); }
			},
			else: {}
		]
	}

	local Function is collectClassSurfaceDeps(ClassInfo is cls, Map of Boolean is seen, [String] is out){
		if { cls:baseClass != '' && !seen:has(key: cls:baseClass) } then {
			seen:set(key: cls:baseClass, value: true);
			out:push(item: cls:baseClass);
		}
		each cls:baseClasses { (String is bc)
			if { bc != '' && !seen:has(key: bc) } then {
				seen:set(key: bc, value: true);
				out:push(item: bc);
			}
		}
		each cls:baseTypeNodes { (Type is bt) addTypeSurfaceDeps(ty: bt, seen: seen, out: out); }
		each cls:members { (Member is m)
			if { m:kind == MemberKind:CLASS || m:kind == MemberKind:ENUM } then {
				collectClassSurfaceDeps(cls: m:nestedClass, seen: seen, out: out);
			} else if { m:kind == MemberKind:FIELD } then {
				if { m:name == 'using' && m:hasInit } then {
					addUsingAsSurfaceDeps(expr: m:initExpr, seen: seen, out: out);
				} else if { m:name != 'namespace' } then {
					addTypeSurfaceDeps(ty: m:memberType, seen: seen, out: out);
					if { m:hasInit } then { addExprSurfaceDeps(expr: m:initExpr, seen: seen, out: out); }
				}
			} else if { m:kind == MemberKind:METHOD } then {
				addTypeSurfaceDeps(ty: m:memberType, seen: seen, out: out);
				each m:params { (Parameter is p)
					addTypeSurfaceDeps(ty: p:paramType, seen: seen, out: out);
					if { p:hasDefault } then { addExprSurfaceDeps(expr: p:defaultExpr, seen: seen, out: out); }
				}
			}
		}
	}

	local Function is addUsingAsSurfaceDeps(Expression is expr, Map of Boolean is seen, [String] is out){
		match expr when [
			Expression:UsingAs: local Function(String is clsName, [NamedArg] is args){
				if { clsName != '' && !seen:has(key: clsName) } then {
					seen:set(key: clsName, value: true);
					out:push(item: clsName);
				}
				each args { (NamedArg is na) addExprSurfaceDeps(expr: na:value, seen: seen, out: out); }
			},
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is it) addUsingAsSurfaceDeps(expr: it, seen: seen, out: out); }
			},
			else: {}
		]
	}

	local Function is collectUsingIdents(Expression is expr, [String] is out){
		match expr when [
			Expression:Ident: local Function(String is nm){
				if { nm != '' } then { out:push(item: nm); }
			},
			Expression:UsingAs: local Function(String is clsName, [NamedArg] is _args){
				if { clsName != '' } then { out:push(item: clsName); }
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is _args){
				collectUsingIdents(expr: inner, out: out);
				if { target != '' } then { out:push(item: target); }
			},
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is sub) collectUsingIdents(expr: sub, out: out); }
			},
			else: {}
		]
	}

	local Function of Map of Boolean is computeUncachedNonGenDeps(
		ProgramNode is program,
		[String] is libPrefixes,
		String is entryFilePath: ''
	){
		local Map of Boolean is uncached: Map();
		local Map of [String] is importsByCls: Map();
		each program:classes { (ClassInfo is c0)
			if { !c0:isSpecializedGeneric && !c0:isAnonymous } then {
				local Boolean is isSysInt: c0:namespaceJoined() == 'base:sysinternal';
				local Boolean is isEntry: entryFilePath != '' && LibCachePolicy:normPath(rawPath: c0:sourceFile) == entryFilePath;
				local Boolean is nonLib: !isSysInt && c0:sourceFile != ''
					&& (isEntry || !LibCachePolicy:isLibraryPath(rawPath: c0:sourceFile, libDirPrefixes: libPrefixes));
				if { nonLib } then {
					uncached:set(key: c0:name, value: true);
				}
				local [String] is imps: [];
				each c0:members { (Member is m)
					if { m:kind == MemberKind:FIELD && m:name == 'using' && m:hasInit } then {
						collectUsingIdents(expr: m:initExpr, out: imps);
					}
				}
				importsByCls:set(key: c0:name, value: imps);
			}
		}
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			each program:classes { (ClassInfo is c1)
				if { !c1:isSpecializedGeneric && !c1:isAnonymous && !uncached:has(key: c1:name) } then {
					local [String] is imps1: importsByCls:get(key: c1:name, default: []);
					each imps1 { (String is depNm)
						if { !uncached:has(key: c1:name) && uncached:has(key: depNm) } then {
							uncached:set(key: c1:name, value: true);
							changed: true;
						}
					}
				}
			}
		}
		return uncached;
	}

	local Function is addUncachedUsingSurfaceDeps(ClassInfo is cls, Map of Boolean is uncachedDeps, Map of Boolean is seen, [String] is out){
		each cls:members { (Member is m)
			if { m:kind == MemberKind:FIELD && m:name == 'using' && m:hasInit } then {
				local [String] is imps: [];
				collectUsingIdents(expr: m:initExpr, out: imps);
				each imps { (String is nm)
					if { uncachedDeps:has(key: nm) && !seen:has(key: nm) } then {
						seen:set(key: nm, value: true);
						out:push(item: nm);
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
		String is astDir,
		BuildResult is br,
		String is entryFilePath: ''
	){
		local [String] is libPrefixes: LibCachePolicy:normalizeDirPrefixes(libDirs: libDirs);
		local Map of Boolean is blockedFiles: Map();
		each program:classes { (ClassInfo is cls0)
			if { cls0:sourceFile != '' && !cls0:isSpecializedGeneric && cls0:typeParams:length() > 0 && LibCachePolicy:hasGenericMethod(cls: cls0) } then {
				blockedFiles:set(key: cls0:sourceFile, value: true);
			}
		}
		local Map of String is eligibleKeys: Map();
		local Map of [ClassInfo] is byFile: Map();
		each program:classes { (ClassInfo is cls)
			local String is sf: cls:sourceFile;
			local Boolean is isEntry: entryFilePath != '' && LibCachePolicy:normPath(rawPath: sf) == entryFilePath;
			local Boolean is eligibleCls: sf != '' && !isEntry && !cls:bodiesOmitted && !cls:isAnonymous
				&& !cls:isSpecializedGeneric && !blockedFiles:has(key: sf) && pendingKeys:has(key: sf);
			if { eligibleCls && LibCachePolicy:isLibraryPath(rawPath: sf, libDirPrefixes: libPrefixes) } then {
				eligibleKeys:set(key: sf, value: pendingKeys:get(key: sf, default: ''));
				if { !byFile:has(key: sf) } then { byFile:set(key: sf, value: []); }
				byFile:get(key: sf, default: []):push(item: cls);
			}
		}
		local Array of String is files: eligibleKeys:keys();
		if { files:length() == 0 } then { return; }
		Sort:sortStrings(values: files);
		tc:cacheMethodPurities(program: program, fileKeys: eligibleKeys);
		local Map of Boolean is uncachedNonGenDeps: computeUncachedNonGenDeps(
			program: program, libPrefixes: libPrefixes, entryFilePath: entryFilePath
		);
		local AstBinaryCodec is codec: ();
		each files { (String is fp)
			local String is fKey: eligibleKeys:get(key: fp, default: '');
			local String is dst: "{{astDir}}/{{fKey}}.speci";
			if { !fileExists(path: dst) } then {
				local [ClassInfo] is fClasses: byFile:get(key: fp, default: []);
				if { fClasses:length() > 0 } then {
					each fClasses { (ClassInfo is fc)
						if { fc:typeParams:length() > 0 || LibCachePolicy:hasGenericMethod(cls: fc) } then {
							# Keep full using declarations on generic templates and classes with
							# generic methods so lazy rehydration or method specialization sees all deps.
							fc:hasSurfaceDeps: false;
							fc:surfaceDeps: [];
						} else {
							local Map of Boolean is sSeen: Map();
							local [String] is sDeps: [];
							collectClassSurfaceDeps(cls: fc, seen: sSeen, out: sDeps);
							addUncachedUsingSurfaceDeps(cls: fc, uncachedDeps: uncachedNonGenDeps, seen: sSeen, out: sDeps);
							fc:hasSurfaceDeps: true;
							fc:surfaceDeps: sDeps;
						}
					}
					br:pendingSpeciPaths:set(key: fp, value: dst);
					br:pendingSpeciBlobs:set(key: fp, value: codec:encodeClasses(classes: fClasses, includeMethodBodies: false));
				}
			}
		}
	}

	local Function of [String] is collectMerkleRoots([String] is libDirs, Loader is loader){
		local [String] is roots: [];
		local Map of Boolean is seen: Map();
		local Function is addRoot: local Function(String is r){
			if { r != '' && Dir:isDir(path: r) } then {
				local String is nr: LibCachePolicy:normPath(rawPath: r);
				if { !seen:has(key: nr) } then {
					seen:set(key: nr, value: true);
					roots:push(item: r);
				}
			}
		};
		local String is stdlibDir: ToolchainConfig:resolveStdlibDir(projectDir: '.');
		addRoot(r: stdlibDir);
		if { Dir:isDir(path: 'stdlib/src') } then {
			addRoot(r: 'stdlib/src');
		}
		local String is compDir: ToolchainConfig:resolveCompilerDir(projectDir: '.');
		if { compDir != '' } then {
			addRoot(r: "{{compDir}}/base/sysinternal");
		}
		if { Dir:isDir(path: 'compiler/src/base/sysinternal') } then {
			addRoot(r: 'compiler/src/base/sysinternal');
		}
		each loader:getExtraSourceDirs() { (String is sd)
			if { ToolchainConfig:isStdlibDir(dir: sd) } then {
				addRoot(r: sd);
			}
			if { Dir:isDir(path: "{{sd}}/base/sysinternal") } then {
				addRoot(r: "{{sd}}/base/sysinternal");
			}
		}
		each libDirs { (String is ld) addRoot(r: ld); }
		return roots;
	}

	local Function of [LibCacheProbeJob] is buildLibCacheProbeJobs(
		ProgramNode is program,
		Array of String is pkgNames,
		Map of [ClassInfo] is abiClassesByPkg,
		Map of [String] is pathsByPkg,
		NamespaceMerkleHasher is merkleHasher,
		String is colSuffix
	){
		local ClassAbiHash is abiHasher: ();
		local Boolean is abiPrepared: false;
		local [LibCacheProbeJob] is jobs: [];
		each pkgNames { (String is cName)
			local [ClassInfo] is abiClasses: abiClassesByPkg:get(key: cName, default: []);
			local [String] is tPaths: pathsByPkg:get(key: cName, default: []);
			if { tPaths:length() > 0 && abiClasses:length() > 0 } then {
				local String is ns: abiClasses:get(index: 0):namespaceJoined();
				local String is mHash: merkleHasher:hashForNamespace(ns: ns);
				local String is layout: '';
				if { mHash != '' } then {
					layout: "nsm:{{mHash}}{{colSuffix}}";
				} else {
					if { !abiPrepared } then {
						abiHasher:prepare(classes: program:classes);
						abiPrepared: true;
					}
					layout: abiHasher:hashClassGroup(clsName: cName, clsGroup: abiClasses);
				}
				jobs:push(item: LibCacheProbeJob(name: cName, layout: layout, paths: tPaths));
			}
		}
		return jobs;
	}

	local Function of Int is registerLibClassForCacheProbe(
		ClassInfo is cls,
		String is sf,
		Boolean is hasGenM,
		Map of Boolean is verifiedLibPaths,
		Map of Boolean is seenReparse,
		Map of [ClassInfo] is abiClassesByPkg,
		Map of [ClassInfo] is skipTcByPkg,
		Map of [String] is pathsByPkg,
		Map of [String] is omittedByPkg,
		Map of Map of Boolean is seenByPkg,
		Array of String is pkgNames
	){
		if { LibCachePolicy:isNoEmitBuiltin(cls: cls) } then {
			if { cls:bodiesOmitted && !cls:skipBodyCheck } then {
				cls:skipBodyCheck: true;
				return 1;
			}
			return 0;
		}
		local String is cName: LibCachePolicy:sliceNameForClass(cls: cls);
		if { !abiClassesByPkg:has(key: cName) } then {
			abiClassesByPkg:set(key: cName, value: []);
			skipTcByPkg:set(key: cName, value: []);
			pathsByPkg:set(key: cName, value: []);
			omittedByPkg:set(key: cName, value: []);
			seenByPkg:set(key: cName, value: Map());
			pkgNames:add(item: cName);
		}
		if { !hasGenM } then {
			abiClassesByPkg:get(key: cName, default: []):push(item: cls);
		}
		local Int is skippedNow: 0;
		if { cls:typeParams:length() == 0 } then {
			if { !hasGenM && !verifiedLibPaths:has(key: sf) } then {
				skipTcByPkg:get(key: cName, default: []):push(item: cls);
			}
		} else if { cls:bodiesOmitted && !hasGenM } then {
			# Generic stdlib templates loaded from interface-only .speci were
			# already verified when their .speci was written; skip Stage 2 check.
			cls:skipBodyCheck: true;
			skippedNow: 1;
		}
		if { cls:bodiesOmitted && !seenReparse:has(key: cls:sourceFile) && !hasGenM && cls:typeParams:length() == 0 } then {
			omittedByPkg:get(key: cName, default: []):push(item: cls:sourceFile);
		}
		local Map of Boolean is seenP: seenByPkg:get(key: cName, default: Map());
		if { !seenP:has(key: cls:sourceFile) } then {
			seenP:set(key: cls:sourceFile, value: true);
			pathsByPkg:get(key: cName, default: []):push(item: cls:sourceFile);
		}
		return skippedNow;
	}

	local Function of Int is prepareLibTypecheckCache(
		ProgramNode is program,
		Loader is loader,
		[String] is libDirs,
		String is compFp,
		String is libCacheFlags,
		ThreadScope is scope,
		Int is threads,
		BuildResult is br,
		Map of Boolean is verifiedLibPaths: Map(),
		Boolean is requireObjShards: true,
		String is entryFilePath: ''
	){
		local [String] is libPrefixes: LibCachePolicy:normalizeDirPrefixes(libDirs: libDirs);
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
		local NamespaceMerkleHasher is merkleHasher: ();
		merkleHasher:prepareScoped(roots: collectMerkleRoots(libDirs: libDirs, loader: loader), scope: scope, threads: threads);
		br:merkleHasher: merkleHasher;
		each program:classes { (ClassInfo is cls)
			if { cls:sourceFile != '' && !cls:isSpecializedGeneric && !cls:isAnonymous } then {
				local Boolean is hasGenM: cls:typeParams:length() > 0 && LibCachePolicy:hasGenericMethod(cls: cls);
				if { cls:bodiesOmitted && hasGenM && !seenReparse:has(key: cls:sourceFile) } then {
					seenReparse:set(key: cls:sourceFile, value: true);
					reparsePaths:push(item: cls:sourceFile);
				}
				local String is sf: LibCachePolicy:normPath(rawPath: cls:sourceFile);
				local Boolean is isEntry: entryFilePath != '' && sf == entryFilePath;
				if { !isEntry && LibCachePolicy:isLibraryPath(rawPath: cls:sourceFile, libDirPrefixes: libPrefixes) } then {
					skipped: skipped + registerLibClassForCacheProbe(
						cls: cls, sf: sf, hasGenM: hasGenM, verifiedLibPaths: verifiedLibPaths,
						seenReparse: seenReparse, abiClassesByPkg: abiClassesByPkg,
						skipTcByPkg: skipTcByPkg, pathsByPkg: pathsByPkg, omittedByPkg: omittedByPkg,
						seenByPkg: seenByPkg, pkgNames: pkgNames
					);
				} else if { cls:bodiesOmitted && !seenReparse:has(key: cls:sourceFile) } then {
					seenReparse:set(key: cls:sourceFile, value: true);
					reparsePaths:push(item: cls:sourceFile);
				}
			}
		}
		Sort:sortStrings(values: pkgNames);
		local String is colSuffix: LibCachePolicy:collidingSuffix(classes: program:classes);
		br:libColSuffix: colSuffix;
		local [LibCacheProbeJob] is jobs: buildLibCacheProbeJobs(
			program: program, pkgNames: pkgNames, abiClassesByPkg: abiClassesByPkg,
			pathsByPkg: pathsByPkg, merkleHasher: merkleHasher, colSuffix: colSuffix
		);
		local Map of Boolean is hitByPkg: Map();
		probeLibCacheKeys(
			jobs: jobs, compFp: compFp, libCacheFlags: libCacheFlags, irDir: irDir,
			scope: scope, threads: threads, br: br, hitByPkg: hitByPkg,
			requireObjShards: requireObjShards
		);
		each jobs { (LibCacheProbeJob is job2)
			local String is cName: job2:name;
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
			if { handleReparseCollisionDrift(program: program, loader: loader, oldCol: colSuffix, scope: scope, threads: threads, br: br) } then {
				skipped: 0;
			}
		}
		return skipped;
	}

	local Function of Boolean is handleReparseCollisionDrift(
		ProgramNode is program,
		Loader is loader,
		String is oldCol,
		ThreadScope is scope,
		Int is threads,
		BuildResult is br
	){
		local String is afterCol: LibCachePolicy:collidingSuffix(classes: program:classes);
		if { afterCol == oldCol } then { return false; }
		br:libColSuffix: afterCol;
		br:precomputedLibKeys: Map();
		br:preloadedMeta: Map();
		br:preloadedDepMeta: Map();
		local [String] is remOmitted: [];
		local Map of Boolean is seenRem: Map();
		each program:classes { (ClassInfo is rc)
			if { rc:bodiesOmitted && rc:sourceFile != '' && !seenRem:has(key: rc:sourceFile) } then {
				seenRem:set(key: rc:sourceFile, value: true);
				remOmitted:push(item: rc:sourceFile);
			}
			rc:skipBodyCheck: false;
		}
		if { remOmitted:length() > 0 } then {
			loader:reparseOmittedFiles(program: program, paths: remOmitted, scope: scope, threads: threads);
		}
		return true;
	}

	local Function is probeLibCacheKeys(
		[LibCacheProbeJob] is jobs,
		String is compFp,
		String is libCacheFlags,
		String is irDir,
		ThreadScope is scope,
		Int is threads,
		BuildResult is br,
		Map of Boolean is hitByPkg,
		Boolean is requireObjShards: true
	){
		if { threads > 1 && jobs:length() >= 8 } then {
			probeLibCacheKeysParallel(
				jobs: jobs, compFp: compFp, libCacheFlags: libCacheFlags, irDir: irDir,
				scope: scope, threads: threads, br: br, hitByPkg: hitByPkg,
				requireObjShards: requireObjShards
			);
			return;
		}
		local PackageCacheKey is pk: ();
		local IrBinaryCodec is bc: ();
		local Map of String is shaCache: Map();
		local Map of Boolean is verifiedDeps: Map();
		each jobs { (LibCacheProbeJob is job)
			local LibCacheProbeResult is res: LibCacheVerifier:probeJob(
				job: job, compFp: compFp, libCacheFlags: libCacheFlags,
				irDir: irDir, pk: pk, bc: bc, shaCache: shaCache,
				verifiedDeps: verifiedDeps, depSummaries: br:preloadedDepMeta,
				requireObjShards: requireObjShards
			);
			br:precomputedLibKeys:set(key: res:name, value: res:key);
			hitByPkg:set(key: res:name, value: res:hit);
			if { res:hit } then {
				br:preloadedMeta:set(key: res:name, value: res:summary);
			}
		}
	}

	local Function is probeLibCacheKeysParallel(
		[LibCacheProbeJob] is jobs,
		String is compFp,
		String is libCacheFlags,
		String is irDir,
		ThreadScope is scope,
		Int is threads,
		BuildResult is br,
		Map of Boolean is hitByPkg,
		Boolean is requireObjShards: true
	){
		local Int is nJobs: jobs:length();
		local >>LibCacheProbeJob<< is jobQ: ();
		local >>LibCacheProbeResult<< is resQ: ();
		each jobs { (LibCacheProbeJob is job)
			jobQ:push(item: job);
		}
		local Int is nWorkers: if({ threads < nJobs }, { threads }, { nJobs });
		local [Task of Map of LibMetaSummary] is tasks: [];
		times nWorkers { (Int is _wi)
			local Task of Map of LibMetaSummary is tk: scope:spawnTyped(task: local Function of Map of LibMetaSummary(){
				local PackageCacheKey is pk: ();
				local IrBinaryCodec is bc: ();
				local Map of String is shaCache: Map();
				local Map of Boolean is verifiedDeps: Map();
				local Map of LibMetaSummary is depSummaries: Map();
				local Boolean is running: true;
				while { running } {
					local LibCacheProbeJob is job: ();
					local Boolean is got: jobQ:tryPop(local Function(LibCacheProbeJob is v){ job: v; });
					if { !got || job:name == '' } then {
						running: false;
					} else {
						resQ:push(item: LibCacheVerifier:probeJob(
							job: job, compFp: compFp, libCacheFlags: libCacheFlags,
							irDir: irDir, pk: pk, bc: bc, shaCache: shaCache,
							verifiedDeps: verifiedDeps, depSummaries: depSummaries,
							requireObjShards: requireObjShards
						));
					}
				}
				return depSummaries;
			});
			tasks:push(item: tk);
		}
		each tasks { (Task of Map of LibMetaSummary is tk)
			local Map of LibMetaSummary is workerDeps: tk:await();
			each workerDeps:keys() { (String is dk)
				if { !br:preloadedDepMeta:has(key: dk) } then {
					br:preloadedDepMeta:set(key: dk, value: workerDeps:get(key: dk, default: LibMetaSummary()));
				}
			}
		}
		times nJobs { (Int is _ri)
			local LibCacheProbeResult is res: ();
			resQ:tryPop(local Function(LibCacheProbeResult is v){ res: v; });
			if { res:name != '' } then {
				br:precomputedLibKeys:set(key: res:name, value: res:key);
				hitByPkg:set(key: res:name, value: res:hit);
				if { res:hit } then {
					br:preloadedMeta:set(key: res:name, value: res:summary);
				}
			}
		}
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
			if { stdlibDir == '' && Dir:isDir(path: 'stdlib/src') } then { stdlibDir: 'stdlib/src'; }
			if { stdlibDir != '' } then { sourceDirs:add(item: stdlibDir); }
		}
		local Boolean is hasComp: false;
		each sourceDirs { (String is sd)
			if { ToolchainConfig:isCompilerDir(dir: sd) } then { hasComp: true; }
		}
		if { !hasComp } then {
			local String is compDir: ToolchainConfig:resolveCompilerDir(projectDir: '.');
			if { compDir == '' && Dir:isDir(path: 'compiler/src/base/sysinternal') } then {
				compDir: 'compiler/src/base/sysinternal';
			}
			if { compDir != '' } then {
				sourceDirs:add(item: compDir);
				local PluginRegistry is sysIntReg: PluginRegistry:coreOnly();
				sysIntReg:register(plugin: SpecObjPlugin());
				sysIntReg:register(plugin: SpecStructPlugin());
				pluginScopes:addRoot(dir: compDir, reg: sysIntReg);
			}
		}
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
					file: err:getLocation():file,
					lineNum: err:getLocation():line,
					col: err:getLocation():col,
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
			if { cls0:sourceFile != '' && !cls0:isSpecializedGeneric && cls0:typeParams:length() > 0 && LibCachePolicy:hasGenericMethod(cls: cls0) } then {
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
			local BuildResult is checkBr: ();
			skippedTcClasses: skippedTcClasses + prepareLibTypecheckCache(
				program: program, loader: loader, libDirs: libDirs, compFp: compFp,
				libCacheFlags: libCacheFlags, scope: scope, threads: threadCount,
				br: checkBr, verifiedLibPaths: verifiedLibPaths
			);
		}
		local TypeChecker is tc: ();
		tc:setPluginScopes(scopes: pluginScopes);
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
		if { !hasExplicitPlugins && plugins:isEmpty() && !plugins:explicitEmpty && !pluginScopes:hasScopedRoots() } then {
			plugins: PluginRegistry:coreOnly();
			pluginScopes:setDefault(reg: plugins);
		}
		local Boolean is useDiskCache: !cli:getBool(name: 'no-cache');
		local String is compFp: if({ useDiskCache }, { PackageCacheKey:compilerFingerprint(exePath: Dir:exePath()) }, { '' });
		local Boolean is dbgCheck: cli:getBool(name: 'debug');
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: dbgCheck);
		local String is libFlagsKey: LibCachePolicy:formatLibFlagsKey(
			optFlag: optFlag, useThinLto: cli:getBool(name: 'lto') && !dbgCheck, debugMode: dbgCheck,
			noOpt: cli:getBool(name: 'no-opt'), nativeCpu: cli:getString(name: 'cpu') == 'native',
			targetOs: cli:getString(name: 'target-os')
		);
		local Loader is loader: ();
		loader:setPluginScopes(scopes: pluginScopes);
		loader:setLibDirs(dirs: libDirs);
		if { useDiskCache && compFp != '' } then {
			loader:astCacheDir: PackageCacheKey:astCacheDir();
			loader:astCacheCompilerId: compFp;
			loader:astCacheFlags: astFlagsForOs(targetOs: cli:getString(name: 'target-os'));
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
		if { !hasExplicitPlugins && plugins:isEmpty() && !plugins:explicitEmpty && !pluginScopes:hasScopedRoots() } then {
			plugins: PluginRegistry:coreOnly();
			pluginScopes:setDefault(reg: plugins);
		}
		local Boolean is useDiskCache: !cli:getBool(name: 'no-cache');
		local String is compFp: if({ useDiskCache }, { PackageCacheKey:compilerFingerprint(exePath: Dir:exePath()) }, { '' });
		local Boolean is dbgCheck: cli:getBool(name: 'debug');
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: dbgCheck);
		local String is libFlagsKey: LibCachePolicy:formatLibFlagsKey(
			optFlag: optFlag, useThinLto: cli:getBool(name: 'lto') && !dbgCheck, debugMode: dbgCheck,
			noOpt: cli:getBool(name: 'no-opt'), nativeCpu: cli:getString(name: 'cpu') == 'native',
			targetOs: cli:getString(name: 'target-os')
		);
		local Loader is loader: ();
		loader:setPluginScopes(scopes: pluginScopes);
		loader:setLibDirs(dirs: libDirs);
		if { useDiskCache && compFp != '' } then {
			loader:astCacheDir: PackageCacheKey:astCacheDir();
			loader:astCacheCompilerId: compFp;
			loader:astCacheFlags: astFlagsForOs(targetOs: cli:getString(name: 'target-os'));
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
		if { !hasExplicitPlugins && plugins:isEmpty() && !plugins:explicitEmpty && !pluginScopes:hasScopedRoots() } then {
			plugins: PluginRegistry:coreOnly();
			pluginScopes:setDefault(reg: plugins);
		}
		local String is optFlag: resolveOptFlag(cli: cli, debugMode: debugMode);
		if { optFlag == '' } then { return 2; }
		local Boolean is useThinLto: cli:getBool(name: 'lto') && !debugMode;
		local Boolean is isReleaseOpt: useThinLto || optFlag == '-O2' || optFlag == '-O3' || optFlag == '-Os' || optFlag == '-Oz';
		local Boolean is useLibCache: !debugMode && !cli:getBool(name: 'no-cache') && !isReleaseOpt;
		local String is targetOs: args:getString(key: 'target-os');
		local String is compFp: if({ useLibCache }, { PackageCacheKey:compilerFingerprint(exePath: Dir:exePath()) }, { '' });
		local Loader is loader: ();
		loader:setPluginScopes(scopes: pluginScopes);
		local [String] is batchLibDirs: if({ useLibCache }, { buildCacheLibDirs(libDirs: libDirs, sourceDirs: sourceDirs) }, { libDirs });
		loader:setLibDirs(dirs: batchLibDirs);
		if { useLibCache && compFp != '' } then {
			loader:astCacheDir: PackageCacheKey:astCacheDir();
			loader:astCacheCompilerId: compFp;
			loader:astCacheFlags: astFlagsForOs(targetOs: targetOs);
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
			loader:entryFilePath: LibCachePolicy:normPath(rawPath: itemInput);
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
		configurePluginsFromCli(cli: cli);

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
			local String is rtOs: if({ Process:isLinux }, { 'linux' }, { if({ Process:isMacOs }, { 'macos' }, { 'windows' }) });
			local String is rtIr: activeBackend(targetOs: rtOs, buildMode: 'dev'):emitRuntimeText(targetOs: rtOs);
			fileWrite(path: emitRuntimePath, content: rtIr);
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
		CompilationReport is report,
		Boolean is devFast: false
	){
		report:stageStart(n: 4, total: 6, phase: 'opt', label: 'optimizing IR');
		local Int is optT0: Process:clockMs();
		if { !args:has(key: 'no-opt') } then {
			local OptimizerPipeline is optPipe: (assumeSimd: nativeCpu, debugMode: debugMode, devFast: devFast);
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

	local Function of Int is emitShardsAndPendingSlices(
		IBackendPlugin is backend,
		Boolean is debugMode,
		BuildResult is br,
		String is tmpTok,
		Int is threadCount,
		ThreadScope is scope,
		CompilationReport is report,
		Array of String is shardLlPaths
	){
		local Int is llLines: 0;
		local Int is definedFns: 0;
		each br:irMod:functions { (IrFunction is fn0)
			if { !fn0:isExternal && !br:pendingLibFnNames:has(key: fn0:name) } then {
				definedFns: definedFns + 1;
			}
		}
		local Int is maxShards: if({ definedFns <= 40 }, { 1 }, {
			if({ definedFns <= 120 }, { 2 }, {
				if({ definedFns <= 250 }, { 4 }, { 8 })
			})
		});
		local Int is nShards: if({ threadCount > maxShards }, { maxShards }, { threadCount });
		if { nShards < 1 } then { nShards: 1; }
		local Map of Boolean is skipFns: if({ br:pendingLibSlices:length() > 0 }, { br:pendingLibFnNames }, { Map() });
		local Boolean is allowSingle: br:cachedLibObjPaths:length() == 0 && br:pendingLibSlices:length() == 0;
		local [String] is shardTexts: backend:emitShardsScoped(
			mod: br:irMod, skipFnNames: skipFns, scope: scope, shards: nShards,
			allowSingleModule: allowSingle, debugMode: debugMode
		);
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
		if { br:pendingLibSlices:length() == 0 } then { return llLines; }
		local String is irDir: PackageCacheKey:irCacheDir();
		local [Map of Boolean] is sliceFnSets: [];
		each br:pendingLibSlices { (LibCacheSlice is sl0)
			sliceFnSets:push(item: sl0:fnNames);
		}
		local [Int] is sliceCounts: [];
		times br:pendingLibSlices:length() { (Int is _si) sliceCounts:push(item: 0); }
		backend:emitSlicesStreamScoped(
			mod: br:irMod, sliceFnSets: sliceFnSets, scope: scope, threads: threadCount, ownedBySlices: br:pendingLibFnNames,
			onSlice: local Function(Int is sli, String is stText){
				if { stText != '' } then {
					local LibCacheSlice is sl: br:pendingLibSlices:get(index: sli);
					sliceCounts:set(index: sli, item: 1);
					llLines: llLines + stText:countByte(byteVal: 10);
					local String is sLlPath: "{{Uri:systemTempDir()}}/_spec_lib_{{sl:name}}_{{tmpTok}}_0.ll";
					local String is sObjPath: "{{irDir}}/{{sl:name}}_{{sl:cacheKey}}_0.o";
					fileWrite(path: sLlPath, content: stText);
					shardLlPaths:add(item: sLlPath);
					sl:saveLls:push(item: sLlPath);
					sl:saveObjs:push(item: sObjPath);
				}
			},
			debugMode: debugMode
		);
		range 0 br:pendingLibSlices:length() { (Int is sli)
			local LibCacheSlice is sl: br:pendingLibSlices:get(index: sli);
			local Int is sCount: sliceCounts:get(index: sli);
			sl:saveMetaPath: "{{irDir}}/{{sl:name}}_{{sl:cacheKey}}.meta";
			sl:saveMetaData: IrBinaryCodec:encodeStdlibMeta(
				mod: br:irMod,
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
				unwindSummaries: sl:unwindSummaries,
				nonEscParams: sl:nonEscParams,
				extraStructs: sl:extraStructs,
				extraGlobalIndices: sl:extraGlobalIndices,
				specDeps: sl:specDeps,
				extCallees: sl:extCallees,
				linkLibs: sl:linkLibs,
				linkFrameworks: sl:linkFrameworks
			);
		}
		return llLines;
	}

	local Function of [IrFunction] is collectSliceFnsWithSynthesized(
		LibCacheSlice is sl,
		Map of IrFunction is definedByName,
		Map of Boolean is ownedBySlices
	){
		local [IrFunction] is out: [];
		local Map of Boolean is inSlice: Map();
		each sl:fnsList { (IrFunction is fn0)
			out:push(item: fn0);
			inSlice:set(key: fn0:name, value: true);
		}
		local Int is qi: 0;
		while { qi < out:length() } {
			local IrFunction is cur: out:get(index: qi);
			qi++;
			each cur:blocks { (IrBlock is blk)
				each blk:insts { (IrInst is inst)
					local String is rawSym: '';
					match inst when [
						IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _rt, String is callee, [IrType] is _at, [String] is _a){
							rawSym: callee;
						},
						IrInst:IrCallVariadic: local Function(
							String is _d, Boolean is _h, IrType is _rt, String is callee,
							[IrType] is _ft, [IrType] is _at, [String] is _a
						){
							rawSym: callee;
						},
						IrInst:GlobalAddr: local Function(String is _d, String is globalName){
							rawSym: globalName;
						},
						IrInst:AllocObj: local Function(String is _d, String is _st, String is destroyFn){
							rawSym: destroyFn;
						},
						else: {}
					]
					if { rawSym != '' } then {
						local String is sym: if({ rawSym:startsWith(prefix: '@') }, { rawSym:substring(start: 1, end: rawSym:length()) }, { rawSym });
						if { sym != '' && !inSlice:has(key: sym) && !ownedBySlices:has(key: sym) && definedByName:has(key: sym) } then {
							inSlice:set(key: sym, value: true);
							out:push(item: definedByName:get(key: sym, default: IrFunction()));
						}
					}
				}
			}
		}
		return out;
	}

	local Function of String is extractStructFromGlobal(String is rawSym){
		local String is sym: if({ rawSym:startsWith(prefix: '@') }, { rawSym:substring(start: 1, end: rawSym:length()) }, { rawSym });
		if { sym:startsWith(prefix: '.vtable.') } then { return sym:substring(start: 8, end: sym:length()); }
		if { sym:startsWith(prefix: '.typename.') } then { return sym:substring(start: 10, end: sym:length()); }
		if { sym:startsWith(prefix: '.rtti.') } then { return sym:substring(start: 6, end: sym:length()); }
		if { sym:startsWith(prefix: '.meta.') } then { return sym:substring(start: 6, end: sym:length()); }
		return '';
	}

	local Function is appendMissingSliceStructs(LibCacheSlice is sl, [IrFunction] is sliceFns, IrModule is mod){
		local Map of Boolean is haveSt: Map();
		range sl:startSt sl:endSt { (Int is si)
			if { si >= 0 && si < mod:structs:length() } then {
				haveSt:set(key: mod:structs:get(index: si):name, value: true);
			}
		}
		each sl:extraStructs { (IrStruct is es)
			haveSt:set(key: es:name, value: true);
		}
		each sliceFns { (IrFunction is fn)
			each fn:blocks { (IrBlock is blk)
				each blk:insts { (IrInst is inst)
					local String is stName: '';
					match inst when [
						IrInst:AllocObj: local Function(String is _d, String is sn, String is _df){ stName: sn; },
						IrInst:AllocaStruct: local Function(String is _s, String is sn){ stName: sn; },
						IrInst:InitStackObj: local Function(String is _d, String is sn){ stName: sn; },
						IrInst:FieldPtr: local Function(String is _d, String is _o, String is sn, Int is _fi){ stName: sn; },
						IrInst:GlobalAddr: local Function(String is _d, String is gn){
							stName: extractStructFromGlobal(rawSym: gn);
						},
						else: {}
					]
					if { stName != '' && !haveSt:has(key: stName) && mod:structMap:has(key: stName) } then {
						haveSt:set(key: stName, value: true);
						sl:extraStructs:push(item: mod:structMap:get(key: stName, default: IrStruct()));
					}
				}
			}
		}
	}

	local Function is loadCachedInlineSlices(BuildResult is br){
		local Int is n: br:cachedLibObjPaths:length();
		local Int is i: 0;
		while { i < n } {
			local String is ncPath: br:cachedLibObjPaths:get(index: i);
			if { ncPath:endsWith(suffix: '.specnc') } then {
				local String is irPath: ncPath:substring(start: 0, end: ncPath:length() - 7) . '.specir';
				if { fileExists(path: irPath) } then {
					local String is raw: fileReadResult(path: irPath):unwrapOr(default: '');
					if { raw != '' } then {
						local [IrFunction] is fns: IrBinaryCodec:decodeIrSlice(data: raw, targetMod: br:irMod);
						each fns { (IrFunction is fn)
							br:irMod:detachedPreOptFns:push(item: fn);
						}
					}
				}
			}
			i++;
		}
	}

	local Function is preparePendingIrSlices(BuildResult is br){
		if { br:pendingLibSlices:length() == 0 } then { return; }
		local String is irDir: PackageCacheKey:irCacheDir();
		local IrInlinePass is inlPass: ();
		local Map of IrFunction is definedByName: Map();
		each br:irMod:functions { (IrFunction is mf)
			if { !mf:isExternal } then {
				definedByName:set(key: mf:name, value: mf);
			}
		}
		each br:pendingLibSlices { (LibCacheSlice is sl)
			if { sl:fnsList:length() > 0 } then {
				local [IrFunction] is sliceFns: collectSliceFnsWithSynthesized(
					sl: sl, definedByName: definedByName, ownedBySlices: br:pendingLibFnNames
				);
				appendMissingSliceStructs(sl: sl, sliceFns: sliceFns, mod: br:irMod);
				sl:saveIrSlicePath: LibCachePolicy:nativeChunkPath(irDir: irDir, sliceName: sl:name, cacheKey: sl:cacheKey);
				sl:saveIrSliceData: '';
				local [IrFunction] is inlFns: [];
				each sliceFns { (IrFunction is sf)
					sl:fnNames:set(key: sf:name, value: true);
					if { inlPass:isEligibleCallee(fn: sf) || sf:isNoReturn } then {
						inlFns:push(item: sf);
					}
				}
				if { inlFns:length() > 0 } then {
					sl:saveInlineIrPath: LibCachePolicy:irSlicePath(irDir: irDir, sliceName: sl:name, cacheKey: sl:cacheKey);
					sl:saveInlineIrData: IrBinaryCodec:encodeIrSlice(fns: inlFns, strings: br:irMod:stringLiterals);
				}
				sl:saveMetaPath: LibCachePolicy:metaPath(irDir: irDir, sliceName: sl:name, cacheKey: sl:cacheKey);
				sl:saveMetaData: IrBinaryCodec:encodeStdlibMeta(
					mod: br:irMod,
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
					shardCount: 1,
					unwindCallees: sl:unwindCallees,
					unwindSummaries: sl:unwindSummaries,
					nonEscParams: sl:nonEscParams,
					extraStructs: sl:extraStructs,
					extraGlobalIndices: sl:extraGlobalIndices,
					specDeps: sl:specDeps,
					extCallees: sl:extCallees,
					linkLibs: sl:linkLibs,
					linkFrameworks: sl:linkFrameworks
				);
			}
		}
	}

	local Function is emitOsShardFiles(
		IBackendPlugin is backend,
		BuildResult is br,
		String is emitOsShardsDir,
		String is effOs,
		Map of String is args,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Int is threadCount,
		ThreadScope is scope,
		CompilationReport is report
	){
		local [String] is shardOses: ['linux', 'macos', 'windows'];
		each shardOses { (String is osNm)
			local IrModule is osMod: br:osShardMods:get(key: osNm, default: IrModule());
			if { osNm != effOs } then {
				runIrOptimization(args: args, debugMode: debugMode, nativeCpu: nativeCpu, irMod: osMod, scope: scope, threadCount: threadCount, report: report);
			}
			local String is osLl: backend:emitOsShardText(mod: osMod, debugMode: debugMode);
			fileWrite(path: "{{emitOsShardsDir}}/sysabi-{{osNm}}.ll", content: osLl);
			fileWrite(path: "{{emitOsShardsDir}}/runtime-{{osNm}}.ll", content: backend:emitRuntimeText(targetOs: osNm));
		}
	}

	local Function of Array of String is buildLinkFlags(IrModule is irMod){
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
		return llOsFlags;
	}

	local Function of Int is runBackendEmitStage(
		IBackendPlugin is backend,
		BuildResult is br,
		Boolean is useShards,
		Array of String is shardLlPaths,
		String is emitLlvmPath,
		String is tempLlPath,
		String is emitOsShardsDir,
		String is effOs,
		Map of String is args,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Int is threadCount,
		ThreadScope is scope,
		CompilationReport is report,
		String is tmpTok
	){
		local Boolean is emitTextIr: backend:supportsObjLibCache() || emitLlvmPath != '';
		local String is emitPhaseLabel: if({ emitTextIr }, { 'emitting LLVM IR' }, { 'preparing IR' });
		report:stageStart(n: 5, total: 6, phase: 'emit', label: emitPhaseLabel);
		local Int is emitT0: Process:clockMs();
		local Int is llLines: 0;
		if { useShards } then {
			llLines: emitShardsAndPendingSlices(
				backend: backend, debugMode: debugMode, br: br, tmpTok: tmpTok, threadCount: threadCount,
				scope: scope, report: report, shardLlPaths: shardLlPaths
			);
		} else if { emitTextIr } then {
			local String is llText: backend:emitModuleScoped(mod: br:irMod, scope: scope, threads: threadCount, debugMode: debugMode);
			llLines: llText:countByte(byteVal: 10);
			fileWrite(path: tempLlPath, content: llText);
		}
		if { br:cachedIrSliceCount > 0 } then {
			report:substep(label: "library IR cache hit ({{br:cachedIrSliceCount}} slices)", detail: 'cached');
		}
		if { emitOsShardsDir != '' } then {
			emitOsShardFiles(
				backend: backend, br: br, emitOsShardsDir: emitOsShardsDir, effOs: effOs,
				args: args, debugMode: debugMode, nativeCpu: nativeCpu, threadCount: threadCount,
				scope: scope, report: report
			);
		}
		local Int is emitMs: Process:clockMs() - emitT0;
		local Int is emitPeakMb: Process:peakMemoryKb() / 1024;
		if { emitTextIr } then {
			report:stage(n: 5, total: 6, label: "emitting LLVM IR · {{llLines}} lines · {{emitPeakMb}} MB");
			local String is shardLabel: if({ useShards }, { "{{shardLlPaths:length()}} parallel shard(s)" }, { 'single module' });
			report:substep(label: "wrote {{shardLabel}}", detail: "{{emitMs}}ms");
		} else {
			report:stage(n: 5, total: 6, label: "preparing IR · {{br:irMod:functions:length()}} functions · {{emitPeakMb}} MB");
		}
		return llLines;
	}

	local Function of [String] is buildCacheLibDirs([String] is libDirs, Array of String is sourceDirs){
		local [String] is out: [];
		local Map of Boolean is seen: Map();
		each libDirs { (String is ld)
			local String is norm: LibCachePolicy:normPath(rawPath: ld);
			if { norm != '' && !seen:has(key: norm) } then {
				seen:set(key: norm, value: true);
				out:push(item: ld);
			}
		}
		times sourceDirs:length() { (Int is si)
			local String is sd: sourceDirs:get(index: si, default: '');
			local String is norm: LibCachePolicy:normPath(rawPath: sd);
			if { norm != '' && !seen:has(key: norm) && !ToolchainConfig:isStdlibDir(dir: sd) && !LibCachePolicy:isStdlibPath(rawPath: "{{norm}}/base/x") } then {
				seen:set(key: norm, value: true);
				out:push(item: sd);
			}
		}
		return out;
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
		local String is targetOs: args:getString(key: 'target-os');
		local String is emitOsShardsDir: args:getString(key: 'emit-os-shards');
		local String is effOs: if({ targetOs != '' }, { targetOs }, { Process:osName() });
		local String is buildMode: resolveBuildMode(debugMode: debugMode, optFlag: optFlag, useThinLto: useThinLto);
		local String is peekedBackend: peekBackendName(targetOs: effOs, buildMode: buildMode);
		local Boolean is retainThinAst: peekedBackend != '' && backends:has(name: peekedBackend) && backends:get(name: peekedBackend):needsThinAst();
		local Boolean is peekSupportsObj: peekedBackend == ''
			|| (backends:has(name: peekedBackend) && backends:get(name: peekedBackend):supportsObjLibCache());
		local Boolean is useLibCache: useShardsCfg && !cli:getBool(name: 'debug') && !cli:getBool(name: 'no-cache') && !isReleaseOpt && emitOsShardsDir == '';
		local Boolean is useIrSliceCache: useLibCache && !peekSupportsObj;
		local String is cacheMode: if({ useIrSliceCache }, { 'nc' }, { '' });
		local String is libFlagsKey: LibCachePolicy:formatLibFlagsKey(
			optFlag: optFlag, useThinLto: useThinLto, debugMode: debugMode,
			noOpt: cli:getBool(name: 'no-opt'), nativeCpu: nativeCpu, targetOs: effOs,
			cacheMode: cacheMode, cpuMode: args:getString(key: 'cpu')
		);
		local [String] is effLibDirs: if({ useLibCache }, { buildCacheLibDirs(libDirs: libDirs, sourceDirs: sourceDirs) }, { libDirs });
		local BuildResult is br: loadCheckAndBuildIr(
			inputPath: inputPath, sourceDirs: sourceDirs, libDirs: effLibDirs, useLibCache: useLibCache,
			libCacheFlags: libFlagsKey, scope: scope, threadCount: threadCount, report: report,
			targetOs: targetOs, emitOsShardsDir: emitOsShardsDir,
			useSharedLoader: useSharedLoader, sharedLoader: sharedLoader,
			sharedVerifiedLibPaths: sharedVerifiedLibPaths, sharedCompFp: sharedCompFp,
			debugMode: debugMode, retainThinAst: retainThinAst, useIrSliceCache: useIrSliceCache
		);
		if { br:failed } then {
			return failPipeline(report: report, inputPath: inputPath, outputPath: outputPath, exitCode: 1, t0: t0, isCancelled: report:isCancelled());
		}

		# 4. IR optimization passes.
		local Boolean is devFastOpt: (!isReleaseOpt && optFlag == '-O0')
			|| (!isReleaseOpt && optFlag != '-O1' && emitLlvmPath == ''
				&& br:pendingLibSlices:length() == 0 && (br:cachedLibObjPaths:length() > 0 || br:cachedIrSliceCount > 0));
		if { !devFastOpt && useIrSliceCache && br:cachedLibObjPaths:length() > 0 } then {
			loadCachedInlineSlices(br: br);
		}
		runIrOptimization(
			args: args, debugMode: debugMode, nativeCpu: nativeCpu, irMod: br:irMod,
			scope: scope, threadCount: threadCount, report: report, devFast: devFastOpt
		);
		if { report:isCancelled() } then {
			return failPipeline(report: report, inputPath: inputPath, outputPath: outputPath, exitCode: 130, t0: t0, isCancelled: true);
		}
		if { useIrSliceCache && br:pendingLibSlices:length() > 0 } then {
			preparePendingIrSlices(br: br);
		}

		# 5. Backend IR emission.
		local String is effBuildMode: resolveBuildMode(debugMode: debugMode, optFlag: optFlag, useThinLto: useThinLto);
		local IBackendPlugin is backend: activeBackend(targetOs: effOs, buildMode: effBuildMode);
		local Boolean is useShards: useShardsCfg && backend:supportsObjLibCache()
			&& (br:irMod:functions:length() >= 32 || br:cachedLibObjPaths:length() > 0 || br:pendingLibSlices:length() > 0);
		local Array of String is shardLlPaths: Array();
		local String is tmpTok: makePipelineTmpToken(outputPath: outputPath);
		local String is tempLlPath: if({ emitLlvmPath != '' }, { emitLlvmPath }, { "{{Uri:systemTempDir()}}/_spec_stage_{{tmpTok}}.ll" });
		local Int is llLines: runBackendEmitStage(
			backend: backend, br: br, useShards: useShards, shardLlPaths: shardLlPaths,
			emitLlvmPath: emitLlvmPath, tempLlPath: tempLlPath, emitOsShardsDir: emitOsShardsDir,
			effOs: effOs, args: args, debugMode: debugMode, nativeCpu: nativeCpu,
			threadCount: threadCount, scope: scope, report: report, tmpTok: tmpTok
		);
		local Int is genMs: Process:clockMs() - br:irGenT0;

		if { outputPath == '' || outputPath == '/dev/null' || outputPath == 'nul' || outputPath == 'NUL' } then {
			return finishEmitOnlyPipeline(
				emitLlvmPath: emitLlvmPath, tempLlPath: tempLlPath, inputPath: inputPath,
				br: br, specLines: specLines, llLines: llLines, genMs: genMs, t0: t0, report: report
			);
		}

		# 6. Backend compilation & linking.
		return runBackendBuildStage(
			backend: backend, args: args, br: br, useShards: useShards, shardLlPaths: shardLlPaths, tempLlPath: tempLlPath,
			emitLlvmPath: emitLlvmPath, inputPath: inputPath, outputPath: outputPath, effOs: effOs, optFlag: optFlag,
			useThinLto: useThinLto, debugMode: debugMode, nativeCpu: nativeCpu, specLines: specLines,
			llLines: llLines, genMs: genMs, t0: t0, threadCount: threadCount, scope: scope, report: report
		);
	}

	local Function of Int is finishEmitOnlyPipeline(
		String is emitLlvmPath,
		String is tempLlPath,
		String is inputPath,
		BuildResult is br,
		Int is specLines,
		Int is llLines,
		Int is genMs,
		Int is t0,
		CompilationReport is report
	){
		if { emitLlvmPath == '' } then { fileRemove(path: tempLlPath); }
		report:stopControlLoop();
		Process:monitorStop();
		report:summary(
			inputPath: inputPath, outputPath: emitLlvmPath, classCount: br:classCount, methodCount: br:methodCount,
			specLines: specLines, cLines: llLines, totalMs: Process:clockMs() - t0, loadMs: br:loadMs, checkMs: br:checkMs,
			genMs: genMs, ccMs: -1, peakKb: Process:monitorPeakMemKb(), avgMemKb: Process:monitorAvgMemKb(),
			avgCpuPct: Process:monitorAvgCpuPct(), peakCpuPct: Process:monitorPeakCpuPct(), binKb: -1
		);
		return 0;
	}

	local Function of String is makePipelineTmpToken(String is outputPath){
		local Int is pathHash: 5381;
		times outputPath:length() { (Int is hi)
			pathHash: ((pathHash * 33) + outputPath:byteAt(index: hi)) & 2147483647;
		}
		return "{{Process:getPid()}}_{{Process:clockMs()}}_{{pathHash}}";
	}

	local Function of Int is failPipeline(
		CompilationReport is report,
		String is inputPath,
		String is outputPath,
		Int is exitCode,
		Int is t0,
		Boolean is isCancelled: false
	){
		report:stopControlLoop();
		Process:monitorStop();
		report:summaryFailed(inputPath: inputPath, outputPath: outputPath, exitCode: exitCode, totalMs: Process:clockMs() - t0, isCancelled: isCancelled);
		return exitCode;
	}

	local Function of Int is resolveOptLevel(Boolean is debugMode, String is optFlag, Boolean is useThinLto){
		if { debugMode || optFlag == '-O0' } then { return 0; }
		if { useThinLto || optFlag == '-O2' || optFlag == '-O3' || optFlag == '-Os' || optFlag == '-Oz' } then { return 2; }
		return 1;
	}

	local Function is collectBackendCacheInputs(
		IBackendPlugin is backend,
		BuildResult is br,
		CompilationReport is report,
		Array of String is extraLinkObjs,
		Array of String is cachedNcPaths,
		Array of String is pendingNcPaths,
		[Array of String] is pendingNcFnNames
	){
		if { br:cachedLibObjPaths:length() > 0 } then {
			if { backend:supportsObjLibCache() } then {
				local String is archivePath: ensureConsolidatedLibArchive(
					objPaths: br:cachedLibObjPaths, tmpTok: "{{Process:getPid()}}_{{Process:clockMs()}}"
				);
				if { archivePath != '' } then {
					extraLinkObjs:add(item: archivePath);
					report:substep(label: "library archive hit ({{br:cachedLibObjPaths:length()}} shards -> .a)", detail: 'cached');
				} else {
					each br:cachedLibObjPaths { (String is op)
						extraLinkObjs:add(item: op);
					}
					report:substep(label: "library cache hit ({{br:cachedLibObjPaths:length()}} shards)", detail: 'cached');
				}
			} else {
				each br:cachedLibObjPaths { (String is ncp)
					cachedNcPaths:add(item: ncp);
				}
				report:substep(label: "native chunk cache hit ({{cachedNcPaths:length()}} slices)", detail: 'cached');
			}
		}
		if { !backend:supportsObjLibCache() && br:pendingLibSlices:length() > 0 } then {
			local String is irDirNc: PackageCacheKey:irCacheDir();
			each br:pendingLibSlices { (LibCacheSlice is sl)
				pendingNcPaths:add(item: LibCachePolicy:nativeChunkPath(irDir: irDirNc, sliceName: sl:name, cacheKey: sl:cacheKey));
				pendingNcFnNames:push(item: sl:fnNames:keys());
			}
		}
	}

	local Function of Int is runBackendBuildStage(
		IBackendPlugin is backend,
		Map of String is args,
		BuildResult is br,
		Boolean is useShards,
		Array of String is shardLlPaths,
		String is tempLlPath,
		String is emitLlvmPath,
		String is inputPath,
		String is outputPath,
		String is effOs,
		String is optFlag,
		Boolean is useThinLto,
		Boolean is debugMode,
		Boolean is nativeCpu,
		Int is specLines,
		Int is llLines,
		Int is genMs,
		Int is t0,
		Int is threadCount,
		ThreadScope is scope,
		CompilationReport is report
	){
		local Int is resolvedOptLevel: resolveOptLevel(debugMode: debugMode, optFlag: optFlag, useThinLto: useThinLto);
		local String is nativeOptLabel: if({ resolvedOptLevel == 0 }, { '-O0' }, { '-O1' });
		local String is stageLbl: if({ backend:name() == 'specllvm' }, { "compiling (clang {{optFlag}})" }, { "compiling ({{backend:name()}} {{nativeOptLabel}})" });
		report:stageStart(n: 6, total: 6, phase: 'clang', label: stageLbl);
		if { Process:osName() == 'linux' && br:usesAudio && !fileExists(path: '/usr/include/alsa/asoundlib.h') } then {
			Stderr:line("Notice: Program uses base:audio. Install libasound2-dev (Debian/Ubuntu) or alsa-lib-devel (Fedora/RHEL) if headers are missing.");
		}
		local String is extraLinkArg: args:getString(key: 'link-arg');
		local String is linkObjRaw: args:getString(key: 'link-obj');
		local Array of String is extraLinkObjs: if({ linkObjRaw != '' }, { linkObjRaw:split(delimiter: "\n") }, { Array() });
		local Array of String is llOsFlags: buildLinkFlags(irMod: br:irMod);
		local Array of String is cachedNcPaths: Array();
		local Array of String is pendingNcPaths: Array();
		local [Array of String] is pendingNcFnNames: [];
		collectBackendCacheInputs(
			backend: backend, br: br, report: report, extraLinkObjs: extraLinkObjs,
			cachedNcPaths: cachedNcPaths, pendingNcPaths: pendingNcPaths, pendingNcFnNames: pendingNcFnNames
		);
		local BackendBuildConfig is cfg: (
			inputPath: inputPath,
			outputPath: outputPath,
			emitIrPath: emitLlvmPath,
			targetOs: effOs,
			optFlag: optFlag,
			optLevel: resolvedOptLevel,
			useThinLto: useThinLto,
			debugMode: debugMode,
			nativeCpu: nativeCpu,
			cpuMode: args:getString(key: 'cpu'),
			cleanCache: args:has(key: 'clean-cache'),
			usesWindow: br:usesWindow,
			jsonMode: report:jsonMode,
			useShards: useShards,
			singleIrPath: tempLlPath,
			shardIrPaths: shardLlPaths,
			extraLinkArg: extraLinkArg,
			extraLinkObjs: extraLinkObjs,
			cachedNativeChunkPaths: cachedNcPaths,
			pendingNativeChunkPaths: pendingNcPaths,
			pendingNativeChunkFnNames: pendingNcFnNames,
			linkFlags: llOsFlags,
			irCacheDir: PackageCacheKey:irCacheDir(),
			maxWorkers: threadCount,
			astView: br:astView
		);
		cfg:onSubstep: local Function(String is label, String is detail){
			report:substep(label: label, detail: detail);
		};
		cfg:onShardProgress: local Function(String is phase, Int is index, Int is total, String is path, String is status, Int is ms){
			report:shard(phase: phase, index: index, total: total, path: path, status: status, ms: ms);
		};
		cfg:onError: local Function(String is msg){
			report:diagnostic(severity: 'error', source: backend:name(), code: '', file: '', lineNum: 0, col: 0, message: msg, formatted: msg);
		};
		cfg:isCancelled: local Function of Boolean(){
			return report:isCancelled();
		};
		cfg:onLinkSuccess: local Function(){
			if { br:pendingLibSlices:length() > 0 || br:pendingSpeciPaths:keys():length() > 0 } then {
				Dir:makeDirAll(path: PackageCacheKey:irCacheDir());
				Dir:makeDirAll(path: PackageCacheKey:astCacheDir());
				local String is tmpTag: "{{Process:getPid()}}_{{Process:clockMs()}}";
				each br:pendingLibSlices { (LibCacheSlice is sl)
					saveLibCacheSlice(sl: sl, tmpTag: tmpTag, br: br);
				}
				flushPendingSpeciBlobs(tmpTag: tmpTag, br: br);
			}
		};
		local Int is llCcT0: Process:clockMs();
		local Int is llStat: backend:compileAndLink(mod: br:irMod, config: cfg, scope: scope);
		br:astView:clear();
		local Int is ccMs: Process:clockMs() - llCcT0;
		if { llStat != 0 } then {
			local String is failMsg: if({ cfg:errorMessage != '' }, { cfg:errorMessage }, { "{{backend:name()}} failed with exit status {{llStat}}" });
			report:diagnostic(severity: 'error', source: backend:name(), code: '', file: outputPath, lineNum: 0, col: 0, message: failMsg, formatted: "Error: {{failMsg}}");
			failPipeline(report: report, inputPath: inputPath, outputPath: outputPath, exitCode: llStat, t0: t0, isCancelled: report:isCancelled());
			return 1;
		}
		local String is buildInfoPath: args:getString(key: 'emit-build-info'):trim();
		if { buildInfoPath != '' } then {
			fileWrite(path: buildInfoPath, content: "{\"backend\":\"{{backend:name()}}\"}\n");
		}
		local Int is binBytes: Dir:fileSize(path: outputPath);
		report:stage(n: 6, total: 6, label: "{{stageLbl}} · {{ccMs}}ms");
		report:stopControlLoop();
		Process:monitorStop();
		report:summary(
			inputPath: inputPath, outputPath: outputPath, classCount: br:classCount, methodCount: br:methodCount,
			specLines: specLines, cLines: llLines, totalMs: Process:clockMs() - t0, loadMs: br:loadMs, checkMs: br:checkMs,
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
