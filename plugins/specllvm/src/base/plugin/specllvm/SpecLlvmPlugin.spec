#! Package base:plugin:specllvm
#! Built-in LLVM IR and clang native code-generation backend plugin.

Class of IBackendPlugin is SpecLlvmPlugin{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'plugin', [BackendBuildConfig, IBackendPlugin]],
		['base', 'plugin', 'specllvm', [LlvmEmitter, LlvmToolchainDriver]],
		['base', 'struct', Map],
		['base', 'sys', [as File(), as Process()]],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace Function of String is name(){
		return 'specllvm';
	}

	replace Function of String is description(){
		return 'LLVM IR + clang native code generation backend';
	}

	replace Function of Boolean is supports(String is targetOs, String is buildMode){
		local Boolean is osOk: targetOs == 'linux' || targetOs == 'macos' || targetOs == 'windows';
		local Boolean is modeOk: buildMode == 'debug' || buildMode == 'dev' || buildMode == 'release';
		return osOk && modeOk;
	}

	replace Function of Boolean is needsThinAst(){
		return false;
	}

	replace Function of Boolean is supportsObjLibCache(){
		return true;
	}

	replace Function of String is emitText(IrModule is mod, String is targetOs: ''){
		local LlvmEmitter is emitter: ();
		return emitter:emitModule(mod: mod);
	}

	replace Function of String is emitModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads, Boolean is debugMode: false){
		local LlvmEmitter is emitter: ();
		emitter:debugMode: debugMode;
		return emitter:emitModuleScoped(mod: mod, scope: scope, threads: threads);
	}

	replace Function of String is emitOsShardText(IrModule is mod, Boolean is debugMode: false){
		local LlvmEmitter is emitter: ();
		emitter:debugMode: debugMode;
		return emitter:emitOsShard(mod: mod);
	}

	replace Function of String is emitRuntimeText(String is targetOs: ''){
		return LlvmToolchainDriver:emitRuntimeForOs(targetOs: targetOs);
	}

	replace Function of [String] is emitShardsScoped(
		IrModule is mod,
		Map of Boolean is skipFnNames,
		ThreadScope is scope,
		Int is shards,
		Boolean is allowSingleModule,
		Boolean is debugMode: false
	){
		local LlvmEmitter is emitter: ();
		emitter:debugMode: debugMode;
		if { skipFnNames:length() > 0 } then {
			emitter:skipEmitFnNames: skipFnNames;
		}
		return emitter:emitShardsScoped(mod: mod, scope: scope, shards: shards, allowSingleModule: allowSingleModule);
	}

	replace Function is emitSlicesStreamScoped(
		IrModule is mod,
		[Map of Boolean] is sliceFnSets,
		ThreadScope is scope,
		Int is threads,
		Map of Boolean is ownedBySlices,
		Function of Void(Int, String) is onSlice,
		Boolean is debugMode: false
	){
		local LlvmEmitter is emitter: ();
		emitter:debugMode: debugMode;
		emitter:emitSlicesStreamScoped(
			mod: mod, sliceFnSets: sliceFnSets, scope: scope, threads: threads,
			ownedBySlices: ownedBySlices, onSlice: onSlice
		);
	}

	replace Function of Int is compileAndLink(IrModule is mod, BackendBuildConfig is config, ThreadScope is scope){
		local LlvmToolchainDriver is toolchain: ();
		local String is runtimeO: toolchain:ensureRuntimeObject(targetOs: config:targetOs, cleanCache: config:cleanCache, onSubstep: config:onSubstep);
		if { runtimeO == '' } then {
			config:shardIrPaths:each(action: local Function(String is sp){ fileRemove(path: sp); });
			if { config:emitIrPath == '' && config:singleIrPath != '' } then { fileRemove(path: config:singleIrPath); }
			config:errorMessage: 'Failed to prepare LLVM runtime object';
			return 1;
		}
		local Int is t0: Process:clockMs();
		local Int is rc: 0;
		if { config:useShards && config:shardIrPaths:length() > 0 } then {
			rc: toolchain:compileShards(cfg: config, runtimeO: runtimeO, scope: scope);
		} else {
			if { config:singleIrPath == '' } then {
				local String is llText: emitText(mod: mod, targetOs: config:targetOs);
				config:emittedLines: llText:countByte(byteVal: 10);
				local String is llPath: if({ config:emitIrPath != '' }, { config:emitIrPath }, { "{{config:outputPath}}.ll" });
				fileWrite(path: llPath, content: llText);
				config:singleIrPath: llPath;
			}
			rc: toolchain:compileSingle(cfg: config, runtimeO: runtimeO);
		}
		config:compileMs: Process:clockMs() - t0;
		return rc;
	}
}
