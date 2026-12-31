#! Package base:plugin:specllvm
#! LLVM runtime object caching and parallel `clang` shard/link driver for [SpecLlvmPlugin].

Class is LlvmToolchainDriver{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'driver', OsLinkFlags],
		['base', 'compiler', 'plugin', BackendBuildConfig],
		['base', 'plugin', 'specllvm', [LlvmLinuxRuntime, LlvmMacOsRuntime, LlvmWindowsRuntime]],
		['base', 'struct', Array],
		['base', 'sys', [ProcessPipe, as Dir(), as File(), as Process(), as Stderr(), as Uri()]],
		['base', 'sys', 'thread', [Task, ThreadScope]]
	];

	local Function of Boolean is replaceFileAtomically(String is src, String is dst){
		if { fileRename(src: src, dst: dst) } then { return true; }
		fileRemove(path: src);
		return false;
	}

	## Emits the target OS pure-LLVM runtime IR text.
	held Function of String is emitRuntimeForOs(String is targetOs){
		local String is os: if({ targetOs != '' }, { targetOs }, { Process:osName() });
		if { os == 'linux' } then { return LlvmLinuxRuntime:emit(); }
		if { os == 'macos' } then { return LlvmMacOsRuntime:emit(); }
		return LlvmWindowsRuntime:emit();
	}

	## Compiles (or reuses cached) pure-LLVM OS runtime object (`spec_runtime_<os>.o`).
	Function of String is ensureRuntimeObject(String is targetOs, Boolean is cleanCache, Function is onSubstep){
		local String is os: if({ targetOs != '' }, { targetOs }, {
			if({ Process:isLinux }, { 'linux' }, { if({ Process:isMacOs }, { 'macos' }, { 'windows' }) })
		});
		local String is cacheDir: Uri:runtimeCacheDir();
		local String is runtimeLl: "{{cacheDir}}/spec_runtime_{{os}}.ll";
		local String is runtimeO: "{{cacheDir}}/spec_runtime_{{os}}.o";
		local String is runtimeVer: "{{cacheDir}}/spec_runtime_macos.minver";
		local String is minVer: if({ os == 'macos' }, { OsLinkFlags:macosMinVersion() }, { '' });
		if { cleanCache } then {
			fileRemove(path: runtimeO);
			fileRemove(path: runtimeLl);
			if { os == 'macos' } then { fileRemove(path: runtimeVer); }
		}
		local String is rtText: LlvmToolchainDriver:emitRuntimeForOs(targetOs: os);
		local Boolean is verStale: os == 'macos' && fileRead(path: runtimeVer, default: '') != minVer;
		if { !fileExists(path: runtimeO) || Dir:fileSize(path: runtimeLl) != rtText:length() || verStale || cleanCache } then {
			local Int is rtT0: Process:clockMs();
			local String is rtTok: "{{Process:getPid()}}_{{rtT0}}";
			local String is tmpLl: "{{cacheDir}}/spec_runtime_{{os}}_tmp_{{rtTok}}.ll";
			Dir:makeDirAll(path: cacheDir);
			if { !fileWrite(path: tmpLl, content: rtText) } then {
				cacheDir: "{{Uri:systemTempDir()}}/spec_cache/runtime";
				runtimeLl: "{{cacheDir}}/spec_runtime_{{os}}.ll";
				runtimeO: "{{cacheDir}}/spec_runtime_{{os}}.o";
				runtimeVer: "{{cacheDir}}/spec_runtime_macos.minver";
				tmpLl: "{{cacheDir}}/spec_runtime_{{os}}_tmp_{{rtTok}}.ll";
				Dir:makeDirAll(path: cacheDir);
				fileWrite(path: tmpLl, content: rtText);
			}
			local String is tmpO: "{{cacheDir}}/spec_runtime_{{os}}_tmp_{{rtTok}}.o";
			local Array of String is rtCcArgs: Array([
				'-O2', '-Wno-override-module', '-ffunction-sections', '-fdata-sections',
				'-x', 'ir', '-c', tmpLl, '-o', tmpO
			]);
			if { os == 'macos' } then {
				local String is minFlag: OsLinkFlags:macosMinFlag();
				if { minFlag != '' } then { rtCcArgs:add(item: minFlag); }
			}
			local Int is rtCc: Process:execute(command: 'clang', args: rtCcArgs);
			if { rtCc != 0 } then {
				fileRemove(path: tmpLl);
				fileRemove(path: tmpO);
				Stderr:line("Error: Failed to compile pure-LLVM {{os}} runtime (exit {{rtCc}}).");
				return '';
			}
			if { os == 'windows' } then {
				fileRename(src: tmpLl, dst: runtimeLl);
				fileRename(src: tmpO, dst: runtimeO);
			} else {
				replaceFileAtomically(src: tmpLl, dst: runtimeLl);
				replaceFileAtomically(src: tmpO, dst: runtimeO);
			}
			if { os == 'macos' } then { fileWrite(path: runtimeVer, content: minVer); }
			local Int is rtMs: Process:clockMs() - rtT0;
			onSubstep(label: "runtime cache rebuilt (spec_runtime_{{os}}.o, 0-C)", detail: "{{rtMs}}ms");
		} else {
			onSubstep(label: "runtime cache hit (spec_runtime_{{os}}.o, 0-C)", detail: 'cached');
		}
		return runtimeO;
	}

	held Function of Int is execClang(Array of String is cArgs, BackendBuildConfig is cfg){
		if { !cfg:jsonMode } then {
			return Process:execute(command: 'clang', args: cArgs);
		}
		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: 'clang', args: cArgs) } then {
			cfg:onError(msg: 'Failed to spawn clang');
			return 1;
		}
		local String is errBuf: '';
		while { pipe:isAlive() } {
			if { cfg:isCancelled() } then {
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
			cfg:onError(msg: errBuf:trim());
		}
		return if({ rc >= 0 }, { rc }, { 1 });
	}

	local Function is appendCommonLinkFlags(
		Array of String is args,
		Array of String is linkFlags,
		Boolean is usesWindow,
		String is extraLinkArg,
		Boolean is debugMode,
		Boolean is withSections,
		Boolean is stripSymbols: false
	){
		linkFlags:each(action: local Function(String is fl){ args:add(item: fl); });
		if { Process:osName() == 'windows' } then {
			args:add(item: '-Wl,--stack,16777216');
			if { usesWindow } then { args:add(item: '-mwindows'); }
		}
		if { extraLinkArg != '' } then { args:add(item: extraLinkArg); }
		if { debugMode } then {
			args:add(item: '-g');
		} else {
			if { Process:osName() != 'windows' } then {
				if { withSections } then {
					args:add(item: '-ffunction-sections');
					args:add(item: '-fdata-sections');
				}
				local String is gcFlag: if({ Process:osName() == 'macos' }, { '-Wl,-dead_strip' }, { '-Wl,--gc-sections' });
				args:add(item: gcFlag);
			}
			if { stripSymbols } then {
				local String is stripFlag: if({ Process:osName() == 'macos' }, { '-Wl,-x' }, { '-Wl,-s' });
				args:add(item: stripFlag);
			}
		}
	}

	local Function is appendThinLtoLinkFlags(Array of String is args, String is irCacheDir){
		args:add(item: '-flto=thin');
		local String is ltoCache: if({ irCacheDir != '' }, { "{{irCacheDir}}/thinlto" }, { "{{Uri:systemTempDir()}}/spec_thinlto" });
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

	local Function of Array of String is buildShardClangFlags(BackendBuildConfig is cfg){
		local Array of String is baseFlags: Array([cfg:optFlag, '-Wno-override-module', '-c']);
		if { !cfg:debugMode && Process:osName() != 'windows' } then {
			baseFlags:add(item: '-ffunction-sections');
			baseFlags:add(item: '-fdata-sections');
		}
		if { cfg:nativeCpu } then { baseFlags:add(item: '-march=native'); }
		if { cfg:debugMode } then { baseFlags:add(item: '-g'); }
		if { cfg:useThinLto } then { baseFlags:add(item: '-flto=thin'); }
		if { Process:osName() == 'macos' } then {
			local String is minFlag: OsLinkFlags:macosMinFlag();
			if { minFlag != '' } then { baseFlags:add(item: minFlag); }
		}
		return baseFlags;
	}

	local held Function of Int is spawnShardWorker(
		>>Int<< is jobQ,
		Array of String is baseFlags,
		Array of String is shardLlPaths,
		Array of String is shardObjPaths,
		BackendBuildConfig is cfg
	){
		local Int is firstErr: 0;
		local Int is tot: shardLlPaths:length();
		while { true } {
			local Int is idx: jobQ:pop(default: -1);
			if { idx < 0 } then { return firstErr; }
			local String is llp: shardLlPaths:get(index: idx, default: '');
			local String is objp: shardObjPaths:get(index: idx, default: '');
			local Array of String is a: Array();
			baseFlags:each(action: local Function(String is fl){ a:add(item: fl); });
			a:add(item: llp);
			a:add(item: '-o');
			a:add(item: objp);
			local Int is st0: Process:clockMs();
			cfg:onShardProgress(phase: 'clang', index: idx + 1, total: tot, path: llp, status: 'start', ms: 0);
			local Int is rc: LlvmToolchainDriver:execClang(cArgs: a, cfg: cfg);
			local Int is sMs: Process:clockMs() - st0;
			cfg:onShardProgress(phase: 'clang', index: idx + 1, total: tot, path: llp, status: if({ rc == 0 }, { 'done' }, { 'failed' }), ms: sMs);
			if { rc != 0 && firstErr == 0 } then { firstErr: rc; }
		}
		return firstErr;
	}

	local Function of Int is linkObjects(
		Array of String is objPaths,
		String is runtimeO,
		BackendBuildConfig is cfg,
		Boolean is withSections,
		Boolean is usePipe
	){
		local Array of String is linkObjs: Array();
		objPaths:each(action: local Function(String is op){ linkObjs:add(item: op); });
		cfg:extraLinkObjs:each(action: local Function(String is obj){ if { obj != '' } then { linkObjs:add(item: obj); } });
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
		linkArgs:add(item: cfg:outputPath);
		if { Process:osName() != 'windows' } then { linkArgs:add(item: '-pthread'); }
		linkArgs:add(item: '-lm');
		local Boolean is stripSyms: !cfg:debugMode
			&& (cfg:useThinLto || cfg:optFlag == '-O2' || cfg:optFlag == '-O3' || cfg:optFlag == '-Os' || cfg:optFlag == '-Oz');
		appendCommonLinkFlags(
			args: linkArgs, linkFlags: cfg:linkFlags, usesWindow: cfg:usesWindow,
			extraLinkArg: cfg:extraLinkArg, debugMode: cfg:debugMode, withSections: withSections, stripSymbols: stripSyms
		);
		if { cfg:useThinLto } then { appendThinLtoLinkFlags(args: linkArgs, irCacheDir: cfg:irCacheDir); }
		local Int is rc: if({ usePipe }, {
			LlvmToolchainDriver:execClang(cArgs: linkArgs, cfg: cfg)
		}, {
			Process:execute(command: 'clang', args: linkArgs)
		});
		if { linkRspPath != '' } then { fileRemove(path: linkRspPath); }
		return rc;
	}

	## Compiles sharded LLVM IR files in parallel with `clang` and links the native binary.
	Function of Int is compileShards(BackendBuildConfig is cfg, String is runtimeO, ThreadScope is scope){
		local Int is ccT0: Process:clockMs();
		local Array of String is shardLlPaths: cfg:shardIrPaths;
		local Int is totalShards: shardLlPaths:length();
		local Array of String is shardObjPaths: Array();
		times totalShards { (Int is ci0) shardObjPaths:add(item: "{{shardLlPaths:get(index: ci0, default: '')}}.o"); }
		local Int is maxWorkers: Process:threadCount() - 2;
		if { maxWorkers < 1 } then { maxWorkers: 1; }
		if { maxWorkers > totalShards } then { maxWorkers: totalShards; }
		local >>Int<< is jobQ: ();
		times totalShards { (Int is ji) jobQ:push(item: ji); }
		times maxWorkers { (Int is _si) jobQ:push(item: -1); }
		local Array of String is baseFlags: buildShardClangFlags(cfg: cfg);
		local [Task of Int] is ccTasks: [];
		times maxWorkers { (Int is _wi)
			local >>Array of String<< is flagsQ: ();
			flagsQ:push(item: baseFlags);
			local >>Array of String<< is llsQ: ();
			llsQ:push(item: shardLlPaths);
			local >>Array of String<< is objsQ: ();
			objsQ:push(item: shardObjPaths);
			local >>BackendBuildConfig<< is cfgQ: ();
			cfgQ:push(item: cfg);
			local >> >>Int<< << is qRef: ();
			qRef:push(item: jobQ);
			local Task of Int is ct: scope:spawnTyped(task: local Function of Int(){
				local BackendBuildConfig is c: cfgQ:pop(default: BackendBuildConfig());
				local Array of String is flags: flagsQ:pop(default: Array());
				local Array of String is lls: llsQ:pop(default: Array());
				local Array of String is objs: objsQ:pop(default: Array());
				local >>Int<< is emptyQ: ();
				local >>Int<< is q: qRef:pop(default: emptyQ);
				return LlvmToolchainDriver:spawnShardWorker(
					jobQ: q, baseFlags: flags, shardLlPaths: lls, shardObjPaths: objs, cfg: c
				);
			});
			ccTasks:push(item: ct);
		}
		local Int is llStat: 0;
		times ccTasks:length() { (Int is wi)
			local Int is stCode: ccTasks:get(index: wi):await();
			if { stCode != 0 && llStat == 0 } then { llStat: stCode; }
		}
		shardLlPaths:each(action: local Function(String is sp){ fileRemove(path: sp); });
		local Int is objMs: Process:clockMs() - ccT0;
		cfg:onSubstep(label: "compiled {{shardLlPaths:length()}} LLVM shard(s) with clang {{cfg:optFlag}}", detail: "{{objMs}}ms");
		if { llStat == 0 } then {
			local Int is linkT0: Process:clockMs();
			llStat: linkObjects(objPaths: shardObjPaths, runtimeO: runtimeO, cfg: cfg, withSections: false, usePipe: true);
			local Int is linkMs: Process:clockMs() - linkT0;
			cfg:onSubstep(label: "linked native binary -> {{cfg:outputPath}}", detail: "{{linkMs}}ms");
		}
		if { llStat == 0 && cfg:debugMode && Process:osName() == 'macos' } then {
			Process:execute(command: 'dsymutil', args: Array([cfg:outputPath]));
		}
		if { llStat == 0 } then {
			cfg:onLinkSuccess();
		}
		shardObjPaths:each(action: local Function(String is op){ fileRemove(path: op); });
		return llStat;
	}

	## Compiles a single LLVM IR file with `clang` and links the native binary.
	Function of Int is compileSingle(BackendBuildConfig is cfg, String is runtimeO){
		local String is tempLlPath: cfg:singleIrPath;
		local String is tempObjPath: "{{tempLlPath}}.o";
		local Array of String is cArgs: buildShardClangFlags(cfg: cfg);
		cArgs:add(item: tempLlPath);
		cArgs:add(item: '-o');
		cArgs:add(item: tempObjPath);
		local Int is llStat: Process:execute(command: 'clang', args: cArgs);
		if { cfg:emitIrPath == '' } then { fileRemove(path: tempLlPath); }
		if { llStat == 0 } then {
			llStat: linkObjects(objPaths: Array([tempObjPath]), runtimeO: runtimeO, cfg: cfg, withSections: true, usePipe: false);
		}
		if { llStat == 0 && cfg:debugMode && Process:osName() == 'macos' } then {
			Process:execute(command: 'dsymutil', args: Array([cfg:outputPath]));
		}
		fileRemove(path: tempObjPath);
		return llStat;
	}
}
