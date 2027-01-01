#! Package base:plugin:specnative
#! Placeholder pure-Spec native code-generation backend plugin.
#! Reports no supported OS or build mode so configured fallback backends (e.g. `specllvm`) handle compilation.

Class of IBackendPlugin is SpecNativePlugin{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'plugin', [BackendBuildConfig, IBackendPlugin]],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace Function of String is name(){
		return 'specnative';
	}

	replace Function of String is description(){
		return 'Pure-Spec native code generation backend (placeholder)';
	}

	replace Function of Boolean is supports(String is targetOs, String is buildMode){
		return false;
	}

	replace Function of String is emitText(IrModule is mod, String is targetOs: ''){
		return '';
	}

	replace Function of String is emitModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads, Boolean is debugMode: false){
		return '';
	}

	replace Function of String is emitOsShardText(IrModule is mod, Boolean is debugMode: false){
		return '';
	}

	replace Function of String is emitRuntimeText(String is targetOs: ''){
		return '';
	}

	replace Function of [String] is emitShardsScoped(
		IrModule is mod,
		Map of Boolean is skipFnNames,
		ThreadScope is scope,
		Int is shards,
		Boolean is allowSingleModule,
		Boolean is debugMode: false
	){
		return [];
	}

	replace Function is emitSlicesStreamScoped(
		IrModule is mod,
		[Map of Boolean] is sliceFnSets,
		ThreadScope is scope,
		Int is threads,
		Map of Boolean is ownedBySlices,
		Function of Void(Int, String) is onSlice,
		Boolean is debugMode: false
	){}

	replace Function of Int is compileAndLink(IrModule is mod, BackendBuildConfig is config, ThreadScope is scope){
		config:errorMessage: 'specnative does not yet support this OS or build mode.';
		return 1;
	}
}
