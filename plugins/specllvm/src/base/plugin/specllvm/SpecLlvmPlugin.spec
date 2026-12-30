#! Package base:plugin:specllvm
#! Built-in LLVM IR and clang native code-generation backend plugin.

Class of IBackendPlugin is SpecLlvmPlugin{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'plugin', [BackendBuildConfig, IBackendPlugin]],
		['base', 'plugin', 'specllvm', [LlvmEmitter, LlvmLinuxRuntime, LlvmMacOsRuntime, LlvmWindowsRuntime]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as File(), as Process()]],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace Function of String is name(){
		return 'specllvm';
	}

	replace Function of String is description(){
		return 'LLVM IR + clang native code generation backend';
	}

	replace Function of String is emitText(IrModule is mod, String is targetOs: ''){
		local LlvmEmitter is emitter: ();
		if { targetOs != '' } then {
			return emitter:emitModule(mod: mod);
		}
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
		local String is os: if({ targetOs != '' }, { targetOs }, { Process:osName() });
		if { os == 'linux' } then { return LlvmLinuxRuntime:emit(); }
		if { os == 'macos' } then { return LlvmMacOsRuntime:emit(); }
		return LlvmWindowsRuntime:emit();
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
		local String is llText: emitText(mod: mod, targetOs: config:targetOs);
		config:emittedLines: llText:countByte(byteVal: 10);
		if { config:emitIrPath != '' } then {
			fileWrite(path: config:emitIrPath, content: llText);
			if { config:outputPath == '' } then { return 0; }
		}
		local String is llPath: if({ config:emitIrPath != '' }, { config:emitIrPath }, { "{{config:outputPath}}.ll" });
		if { config:emitIrPath == '' } then {
			fileWrite(path: llPath, content: llText);
		}
		local Array of String is cArgs: Array([config:optFlag, '-Wno-override-module', llPath, '-o', config:outputPath, '-lm']);
		if { Process:osName() != 'windows' } then { cArgs:add(item: '-pthread'); }
		local Int is rc: Process:execute(command: 'clang', args: cArgs);
		if { config:emitIrPath == '' } then { fileRemove(path: llPath); }
		return rc;
	}
}
