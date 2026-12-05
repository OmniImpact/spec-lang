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

	replace [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', MemberKind],
		['base', 'compiler', 'checker', TypeChecker],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'driver', CompilationReport],
		['base', 'compiler', 'driver', OsLinkFlags],
		['base', 'compiler', 'pal', RuntimePrelude],
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'opt', ConstantFoldPass],
		['base', 'compiler', 'opt', OptimizerPipeline],
		['base', 'compiler', 'llvm', IrBuilder],
		['base', 'compiler', 'llvm', LlvmEmitter],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'iterator'],
		['base', 'sys', as Output()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Uri()],
		['base', 'compiler', 'ast', Parameter],
		['base', 'compiler', 'lexer', Token],
		['base', 'compiler', 'checker', TypeError],
		['base', 'compiler', Error],
		['base', 'core', SpecError],
		['base', 'sys', 'thread', [ThreadScope, Task, ReadOnly]],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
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
	local Int is builtCheckMs: 0;
	local Int is builtIrGenT0: 0;
	local Boolean is builtUsesAudio: false;
	local Boolean is builtUsesWindow: false;
	local Boolean is builtFailed: false;

	## Runs Stages 1–3a (load, typecheck, entry resolution, IR construction) in
	## its own frame so the AST (`program`) and `IrBuilder` (and their claim-pool
	## entries) are reclaimed before optimization and LLVM IR emission begin.
	local Function of IrModule is loadCheckAndBuildIr(String is inputPath, Array of String is sourceDirs, ThreadScope is scope, Int is threadCount, CompilationReport is report){
		:builtClassCount: 0;
		:builtMethodCount: 0;
		:builtLoadMs: 0;
		:builtCheckMs: 0;
		:builtIrGenT0: 0;
		:builtUsesAudio: false;
		:builtUsesWindow: false;
		:builtFailed: false;

		# 1. Multi-file module loading and dependency resolution.
		local Int is loadT0: Process:clockMs();
		local Loader is loader: Loader:init();
		sourceDirs:each(action: local Function(String is d){
			loader:addSourceDir(dir: d);
		});
		local ProgramNode is program: loader:loadProgram(rootPath: inputPath);
		:builtLoadMs: Process:clockMs() - loadT0;

		local Int is classCount: program:classes:length();
		local Int is methodCount: 0;
		times(count: classCount, worker: local Function(Int is ci){
			local ClassInfo is c: program:classes:get(index: ci);
			if({ c:name == 'Audio' }, {
				:builtUsesAudio: true;
			});
			if({ c:name == 'Window' }, {
				:builtUsesWindow: true;
			});
			times(count: c:members:length(), worker: local Function(Int is mi){
				if({ c:members:get(index: mi):kind == MemberKind:METHOD }, {
					methodCount: methodCount + 1;
				});
			});
		});
		:builtClassCount: classCount;
		:builtMethodCount: methodCount;
		report:stage(n: 1, total: 4, label: 'loading packages · ' . (loader:loadedFileCount() as String) . ' files, ' . (classCount as String) . ' classes · ' . ((Process:peakMemoryKb() / 1024) as String) . ' MB');
		if({ loader:getParseErrors():length() > 0 }, {
			Stderr:line('Compilation errors encountered during loading:');
			local [String] is loadErrors: loader:getParseErrors();
			each(list: loadErrors, action: local Function(String is err){
				Stderr:line(err);
			});
			Stderr:line('Compilation aborted due to syntax or load errors.');
			loader:cleanup();
			:builtFailed: true;
			return IrModule:init();
		});
		loader:cleanup();

		# 2. Semantic static type checking.
		local Int is checkT0: Process:clockMs();
		local TypeChecker is tc: TypeChecker:init();
		local [TypeError] is typeErrors: tc:checkProgramScoped(program: program, scope: scope, threads: threadCount);
		:builtCheckMs: Process:clockMs() - checkT0;
		local Int is errCount: typeErrors:length();
		tc:cleanup();
		report:stage(n: 2, total: 4, label: 'type checking · ' . (errCount as String) . ' errors · ' . ((Process:peakMemoryKb() / 1024) as String) . ' MB');
		if({ errCount > 0 }, {
			Stderr:line('Type errors encountered during compilation:');
			times(count: errCount, worker: local Function(Int is tei){
				Stderr:line(typeErrors:get(index: tei):toString());
			});
			Stderr:line('Compilation aborted due to type errors.');
			:builtFailed: true;
			return IrModule:init();
		});

		# 3. Entry class — scoped to the ROOT FILE's classes.
		if({ classCount == 0 }, {
			Stderr:line('Error: No class definitions found in source file.');
			:builtFailed: true;
			return IrModule:init();
		});
		local [ClassInfo] is rootClasses: [];
		times(count: program:classes:length(), worker: local Function(Int is rci){
			local ClassInfo is c: program:classes:get(index: rci);
			if({ c:sourceFile == inputPath }, {
				rootClasses:push(item: c);
			});
		});
		if({ rootClasses:length() == 0 }, {
			Stderr:line('Error: No entry class found in ' . inputPath . '; a runnable program declares at least one non-enum class.');
			:builtFailed: true;
			return IrModule:init();
		});
		local String is entryName: '';
		local ClassInfo is entryClassInfo: rootClasses:get(index: 0);
		while([Int is eci: 0], { entryName == '' && eci < rootClasses:length() }, {
			local ClassInfo is c: rootClasses:get(index: eci);
			while([Int is mi: 0], { entryName == '' && mi < c:members:length() }, {
				local Member is m: c:members:get(index: mi);
				if({ m:name == 'init' && m:kind == MemberKind:METHOD && m:params:length() == 1 }, {
					local Parameter is p: m:params:get(index: 0);
					if({ p:paramType:name == 'Map' && !p:isVariadic }, {
						entryName: c:name;
						entryClassInfo: c;
					});
				});
				mi++;
			});
			eci++;
		});
		if({ entryName == '' }, {
			while([Int is eci: 0], { entryName == '' && eci < rootClasses:length() }, {
				local ClassInfo is c: rootClasses:get(index: eci);
				if({ c:baseClass != 'Enum' }, {
					entryName: c:name;
					entryClassInfo: c;
				});
				eci++;
			});
		});
		if({ entryName == '' }, {
			Stderr:line('Error: No entry class found in ' . inputPath . '; a runnable program declares at least one non-enum class.');
			:builtFailed: true;
			return IrModule:init();
		});

		:entryInitOwner: '';
		:entryInitParams: 0;
		:entryInitFirstParam: '';
		:entryInitOverloadIndex: 0;
		:entryInitTakesMap: false;
		:entryInitSawAny: false;
		local Array of String is latticeVisited: Array();
		:resolveEntryInit(c: entryClassInfo, all: program:classes, visited: latticeVisited);
		if({ :entryInitOwner == '' && :entryInitSawAny }, {
			Stderr:line("Error: Entry class '" . entryName . "' requires an init that takes 'Map of String to String' or an empty init.");
			:builtFailed: true;
			return IrModule:init();
		});

		# 4a. LLVM IR construction over the FULL loaded class set.
		:builtIrGenT0: Process:clockMs();
		local IrBuilder is irb: IrBuilder:init();
		irb:entryInitOwner: :entryInitOwner;
		irb:entryInitOverloadIndex: :entryInitOverloadIndex;
		irb:entryInitTakesMap: :entryInitTakesMap;
		local IrModule is irMod: irb:buildProgram(program: program, entryClass: entryName);
		if({ irb:errors:length() > 0 }, {
			Stderr:line('Code generation errors encountered during compilation:');
			times(count: irb:errors:length(), worker: local Function(Int is iei){
				Stderr:line(irb:errors:get(index: iei):toString());
			});
			Stderr:line('Compilation aborted due to code generation errors.');
			:builtFailed: true;
			return IrModule:init();
		});
		return irMod;
	}

	replace Function is init(Map of String to String is args){
		local Cli is cli: Cli();
		if({ cli:options:length() <= 1 }, {
			local String is cliFb: Dir:exeDir() . '/../spec/base/compiler/driver/cli.json';
			if({ !fileExists(path: cliFb) }, {
				cliFb: 'spec/base/compiler/driver/cli.json';
			});
			if({ fileExists(path: cliFb) }, {
				cli:loadSchema(jsonText: fileRead(path: cliFb, default: ''));
			});
		});
		cli:parseOrExitMap(args: args, failStatus: 2);

		local String is inputPath: cli:getString(name: 'input', default: '');
		local String is outputPath: cli:getString(name: 'output', default: '');
		local Boolean is releaseMode: (cli:getBool(name: 'release') || cli:getBool(name: 'prod')) && !cli:getBool(name: 'debug');
		local Boolean is debugMode: !releaseMode;
		local Boolean is nativeCpu: cli:getString(name: 'cpu', default: '') == 'native';
		local Boolean is quiet: cli:getBool(name: 'quiet');
		local Int is defaultThreads: Process:threadCount() / 2;
		if({ defaultThreads < 1 }, {
			defaultThreads: 1;
		});
		local Int is threadCount: if({ cli:has(name: 'threads') }, {
			cli:getInt(name: 'threads', default: defaultThreads)
		}, {
			defaultThreads
		});
		if({ threadCount < 1 }, {
			threadCount: 1;
		});
		local Array of String is sourceDirs: Array();
		local Function is addSourceDirString: local Function(String is raw){
			if({ raw != '' }, {
				raw:split(delimiter: "\n"):each(action: local Function(String is line){
					line:split(delimiter: ','):each(action: local Function(String is item){
						local String is trimmed: item:trim();
						if({ trimmed != '' }, {
							sourceDirs:add(item: trimmed);
						});
					});
				});
			});
		};
		addSourceDirString(raw: cli:getString(name: 'source-dir', default: ''));
		addSourceDirString(raw: cli:getString(name: 'source-dirs', default: ''));

		if({ inputPath == '' && cli:getString(name: 'emit-runtime', default: '') == '' }, {
			cli:printHelp();
			Process:exit(status: 2);
		});

		if({ !fileExists(path: inputPath) }, {
			Stderr:line('Error: Source file not found: ' . inputPath);
			Process:exit(status: 1);
		});

		local String is source: fileRead(path: inputPath, default: '');
		local Int is specLines: source:lines():length();
		local Int is t0: Process:clockMs();
		local Int is loadMs: 0;
		local Int is checkMs: 0;
		local Int is genMs: 0;
		local Int is ccMs: -1;
		local CompilationReport is report: CompilationReport:init(quiet: quiet);

		local String is emitLlvmPath: args:getString(key: 'emit-llvm', default: '');
		local String is emitRuntimePath: args:getString(key: 'emit-runtime', default: '');
		if({ emitRuntimePath != '' }, {
			local RuntimePrelude is rpOut: RuntimePrelude:init();
			fileWrite(path: emitRuntimePath, content: rpOut:emitRuntime());
		});

		if({ outputPath == '' && emitLlvmPath == '' && emitRuntimePath == '' }, {
			Stderr:line('Error: Missing output binary path (-o <output_binary>)');
			Process:exit(status: 2);
		});
		if({ outputPath == '' && emitLlvmPath == '' && emitRuntimePath != '' }, {
			return;
		});

		local Int is exitCode: 0;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			Process:monitorStart(scope: scope);

			local IrModule is irMod: :loadCheckAndBuildIr(inputPath: inputPath, sourceDirs: sourceDirs, scope: scope, threadCount: threadCount, report: report);
			if({ :builtFailed }, {
				Process:monitorStop();
				exitCode: 1;
				return;
			});
			loadMs: :builtLoadMs;
			checkMs: :builtCheckMs;
			local Int is classCount: :builtClassCount;
			local Int is methodCount: :builtMethodCount;
			local Int is llvmGenT0: :builtIrGenT0;
			local Boolean is usesAudio: :builtUsesAudio;
			local Boolean is usesWindow: :builtUsesWindow;

			if({ !args:has(key: 'no-opt') }, {
				local OptimizerPipeline is optPipe: OptimizerPipeline:init(assumeSimd: nativeCpu);
				optPipe:run(mod: irMod);
			});
			local LlvmEmitter is emitter: LlvmEmitter:init();
			emitter:debugMode: debugMode;
			local Boolean is useShards: emitLlvmPath == '' && outputPath != '' && outputPath != '/dev/null' && outputPath != 'nul' && outputPath != 'NUL' && threadCount > 1 && irMod:functions:length() >= 32;
			local Int is llLines: 0;
			local String is tempLlPath: emitLlvmPath;
			local Array of String is shardLlPaths: Array();
			if({ useShards }, {
				local Int is nShards: if({ threadCount > 8 }, { 8 }, { threadCount });
				local [String] is shardTexts: emitter:emitShardsScoped(mod: irMod, scope: scope, shards: nShards);
				genMs: Process:clockMs() - llvmGenT0;
				local String is shardPrefix: Uri:systemTempDir() . '/_spec_shard_' . (Process:getPid() as String) . '_';
				range(start: 0, end: shardTexts:length(), worker: local Function(Int is si){
					local String is sText: shardTexts:get(index: si);
					llLines: llLines + sText:countByte(byteVal: 10);
					local String is sPath: shardPrefix . (si as String) . '.ll';
					fileWrite(path: sPath, content: sText);
					shardLlPaths:add(item: sPath);
				});
			}, {
				local String is llText: emitter:emitModuleScoped(mod: irMod, scope: scope, threads: threadCount);
				genMs: Process:clockMs() - llvmGenT0;
				llLines: llText:countByte(byteVal: 10);
				if({ tempLlPath == '' }, {
					tempLlPath: Uri:systemTempDir() . '/_spec_stage_' . (Process:getPid() as String) . '.ll';
				});
				fileWrite(path: tempLlPath, content: llText);
			});
			report:stage(n: 3, total: 4, label: 'generating LLVM IR · ' . (llLines as String) . ' lines · ' . ((Process:peakMemoryKb() / 1024) as String) . ' MB');

			if({ outputPath == '' || outputPath == '/dev/null' || outputPath == 'nul' || outputPath == 'NUL' }, {
				if({ emitLlvmPath == '' }, { fileRemove(path: tempLlPath, onError: local Function(SpecError of FileError is e){}); });
				Process:monitorStop();
				report:summary(inputPath: inputPath, outputPath: emitLlvmPath, classCount: classCount, methodCount: methodCount, specLines: specLines, cLines: llLines, totalMs: Process:clockMs() - t0, loadMs: loadMs, checkMs: checkMs, genMs: genMs, ccMs: -1, peakKb: Process:monitorPeakMemKb(), avgMemKb: Process:monitorAvgMemKb(), avgCpuPct: Process:monitorAvgCpuPct(), peakCpuPct: Process:monitorPeakCpuPct(), binKb: -1);
				return;
			});

			# 5. Ensure spec_runtime.o exists and compile/link via clang.
			local String is cacheDir: Uri:runtimeCacheDir();
			local String is runtimeC: cacheDir . '/spec_runtime.c';
			local String is runtimeO: cacheDir . '/spec_runtime.o';
			if({ args:has(key: 'clean-cache') }, {
				fileRemove(path: runtimeO, onError: local Function(SpecError of FileError is e){});
				fileRemove(path: runtimeC, onError: local Function(SpecError of FileError is e){});
			});
			local RuntimePrelude is rp: RuntimePrelude:init();
			local String is rtText: rp:emitRuntime();
			if({ !fileExists(path: runtimeO) || Dir:fileSize(path: runtimeC) != rtText:length() || args:has(key: 'clean-cache') }, {
				local String is pidStr: Process:getPid() as String;
				local String is tmpC: cacheDir . '/spec_runtime_tmp_' . pidStr . '.c';
				Process:execute(command: 'mkdir', args: Array(['-p', cacheDir]));
				if({ !fileWrite(path: tmpC, content: rtText) }, {
					cacheDir: Uri:systemTempDir() . '/spec_cache/runtime';
					runtimeC: cacheDir . '/spec_runtime.c';
					runtimeO: cacheDir . '/spec_runtime.o';
					tmpC: cacheDir . '/spec_runtime_tmp_' . pidStr . '.c';
					Process:execute(command: 'mkdir', args: Array(['-p', cacheDir]));
					fileWrite(path: tmpC, content: rtText);
				});
				local String is tmpO: cacheDir . '/spec_runtime_tmp_' . pidStr . '.o';
				local Int is rtCc: Process:execute(command: 'clang', args: Array(['-O2', '-ffunction-sections', '-fdata-sections', '-c', tmpC, '-o', tmpO, '-pthread']));
				if({ rtCc == 0 }, {
					Process:execute(command: 'mv', args: Array(['-f', tmpC, runtimeC]));
					Process:execute(command: 'mv', args: Array(['-f', tmpO, runtimeO]));
				});
			});

			if({ Process:osName() == 'linux' }, {
				if({ usesAudio && !fileExists(path: '/usr/include/alsa/asoundlib.h') }, {
					Stderr:line('Notice: Program uses base:audio. If ALSA development headers are missing, please install:\n  Debian/Ubuntu: sudo apt-get install libasound2-dev\n  Fedora/RHEL:   sudo dnf install alsa-lib-devel');
				});
			});

			local String is optFlag: if({ debugMode }, { '-O0' }, { '-O2' });
			local String is extraLinkArg: args:getString(key: 'link-arg', default: '');
			local Array of String is llOsFlags: OsLinkFlags:init(noPie: true):flags();
			local Int is llCcT0: Process:clockMs();
			local Int is llStat: 0;
			if({ useShards }, {
				local Array of String is shardObjPaths: Array();
				local [Task of Int] is ccTasks: [];
				local Int is ci: 0;
				while({ ci < shardLlPaths:length() }, {
					local String is sLl: shardLlPaths:get(index: ci, default: '');
					local String is sObj: sLl . '.o';
					shardObjPaths:add(item: sObj);
					local Array of String is cArgs: Array([optFlag, '-Wno-override-module', '-c', sLl, '-o', sObj]);
					if({ !debugMode }, {
						cArgs:add(item: '-ffunction-sections');
						cArgs:add(item: '-fdata-sections');
					});
					if({ nativeCpu }, {
						cArgs:add(item: '-march=native');
					});
					if({ debugMode }, {
						cArgs:add(item: '-g');
					});
					local ReadOnly of Array of String is roCArgs: ReadOnly(value: cArgs);
					local Task of Int is ct: scope:spawn(task: local Function of Int(){
						return Process:execute(command: 'clang', args: roCArgs:get());
					});
					ccTasks:push(item: ct);
					ci++;
				});
				times(count: ccTasks:length(), worker: local Function(Int is wi){
					local Int is stCode: ccTasks:get(index: wi):await();
					if({ stCode != 0 && llStat == 0 }, {
						llStat: stCode;
					});
				});
				shardLlPaths:each(action: local Function(String is sp){
					fileRemove(path: sp, onError: local Function(SpecError of FileError is e){});
				});
				if({ llStat == 0 }, {
					local Array of String is linkArgs: Array();
					shardObjPaths:each(action: local Function(String is op){
						linkArgs:add(item: op);
					});
					linkArgs:add(item: runtimeO);
					linkArgs:add(item: '-o');
					linkArgs:add(item: outputPath);
					linkArgs:add(item: '-pthread');
					linkArgs:add(item: '-lm');
					llOsFlags:each(action: local Function(String is fl){
						linkArgs:add(item: fl);
					});
					if({ usesWindow && Process:osName() == 'windows' }, {
						linkArgs:add(item: '-mwindows');
					});
					if({ extraLinkArg != '' }, {
						linkArgs:add(item: extraLinkArg);
					});
					if({ debugMode }, {
						linkArgs:add(item: '-g');
					}, {
						if({ Process:osName() == 'macos' }, {
							linkArgs:add(item: '-Wl,-dead_strip');
						}, {
							linkArgs:add(item: '-Wl,--gc-sections');
						});
					});
					llStat: Process:execute(command: 'clang', args: linkArgs);
				});
				shardObjPaths:each(action: local Function(String is op){
					fileRemove(path: op, onError: local Function(SpecError of FileError is e){});
				});
			}, {
				local Array of String is llArgs: Array([optFlag, '-Wno-override-module', tempLlPath, runtimeO, '-o', outputPath, '-pthread', '-lm']);
				if({ nativeCpu }, {
					llArgs:add(item: '-march=native');
				});
				llOsFlags:each(action: local Function(String is fl){
					llArgs:add(item: fl);
				});
				if({ usesWindow && Process:osName() == 'windows' }, {
					llArgs:add(item: '-mwindows');
				});
				if({ extraLinkArg != '' }, {
					llArgs:add(item: extraLinkArg);
				});
				if({ debugMode }, {
					llArgs:add(item: '-g');
				}, {
					llArgs:add(item: '-ffunction-sections');
					llArgs:add(item: '-fdata-sections');
					if({ Process:osName() == 'macos' }, {
						llArgs:add(item: '-Wl,-dead_strip');
					}, {
						llArgs:add(item: '-Wl,--gc-sections');
					});
				});
				llStat: Process:execute(command: 'clang', args: llArgs);
				if({ emitLlvmPath == '' }, { fileRemove(path: tempLlPath, onError: local Function(SpecError of FileError is e){}); });
			});
			ccMs: Process:clockMs() - llCcT0;
			if({ llStat != 0 }, {
				Process:monitorStop();
				Stderr:line('Error: clang failed on LLVM IR with exit status ' . (llStat as String));
				exitCode: 1;
				return;
			});

			local Int is binBytes: Dir:fileSize(path: outputPath);
			report:stage(n: 4, total: 4, label: 'compiling (clang) · ' . (ccMs as String) . 'ms');
			Process:monitorStop();
			report:summary(inputPath: inputPath, outputPath: outputPath, classCount: classCount, methodCount: methodCount, specLines: specLines, cLines: llLines, totalMs: Process:clockMs() - t0, loadMs: loadMs, checkMs: checkMs, genMs: genMs, ccMs: ccMs, peakKb: Process:monitorPeakMemKb(), avgMemKb: Process:monitorAvgMemKb(), avgCpuPct: Process:monitorAvgCpuPct(), peakCpuPct: Process:monitorPeakCpuPct(), binKb: binBytes);
		});
		if({ exitCode != 0 }, {
			Process:exit(status: exitCode);
		});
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
		if({ visited:indexOf(search: cKey, default: -1) >= 0 || :entryInitTakesMap }, {
			return;
		});
		if({ c:name == 'Loadable' || c:name == 'Class' || c:name == 'Stringable' || c:name == 'Any' || c:name == 'Enum' }, {
			return;
		});
		visited:add(item: cKey);
		local Int is initSeen: 0;
		times(count: c:members:length(), worker: local Function(Int is mi){
			local Member is m: c:members:get(index: mi);
			if({ m:name == 'init' && m:kind == MemberKind:METHOD }, {
				:entryInitSawAny: true;
				local Int is arity: m:params:length();
				local String is first: '';
				if({ arity == 1 }, {
					local Parameter is p: m:params:get(index: 0);
					first: p:paramType:name;
				});
				if({ arity == 1 && first == 'Map' && !:entryInitTakesMap }, {
					# The argv-capable form: overrides any empty choice.
					:entryInitOwner: c:qualifiedName();
					:entryInitParams: arity;
					:entryInitFirstParam: first;
					:entryInitOverloadIndex: initSeen;
					:entryInitTakesMap: true;
				}, {
					if({ arity == 0 && :entryInitOwner == '' }, {
						# Empty fallback: provisional until an argv-capable
						# init appears further along the lattice.
						:entryInitOwner: c:qualifiedName();
						:entryInitParams: arity;
						:entryInitFirstParam: first;
						:entryInitOverloadIndex: initSeen;
					});
				});
				# The declaration-order index among the owner's init
				# overloads rides the chosen member: the C symbol for an
				# overload is the owner's base symbol with an (idx+1)
				# suffix, first overload unsuffixed — the generator's
				# overloadIndexOf counts exactly this order.
				initSeen: initSeen + 1;
			});
		});
		if({ !:entryInitTakesMap }, {
			each(list: c:baseClasses, action: local Function(String is baseName){
				while([Int is ai: 0], { !:entryInitTakesMap && ai < all:length() }, {
					local ClassInfo is cand: all:get(index: ai);
					if({ cand:name == baseName && (cand:namespaceJoined() . ':' . cand:qualifiedName()) != cKey }, {
						:resolveEntryInit(c: cand, all: all, visited: visited);
					});
					ai++;
				});
			});
		});
	}
}
