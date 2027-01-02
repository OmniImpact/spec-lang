#! Package tests:plugin:specllvm
#! Unit tests for [IBackendPlugin], [BackendRegistry], [SpecLlvmPlugin], and custom backend plugins.

Class of SpecUnitTest is TestBackendPlugin{
	replace [String] is namespace: ['tests', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrModule, IrType]],
		['base', 'compiler', 'plugin', [BackendBuildConfig, BackendRegistry, IBackendPlugin]],
		['base', 'plugin', 'specllvm', SpecLlvmPlugin],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace TestScope is testScope: TestScope:SURFACE;

	Function is testBackendRegistryAndMockBackend(){
		local BackendRegistry is reg: BackendRegistry:empty();
		Assert:isTrue(reg:isEmpty());

		reg:register(plugin: SpecLlvmPlugin());
		reg:register(plugin: MockTextBackend());
		Assert:isFalse(reg:isEmpty());
		Assert:isTrue(reg:has(name: 'specllvm'));
		Assert:isTrue(reg:has(name: 'mocktext'));
		Assert:isFalse(reg:has(name: 'missing'));
		Assert:areEqualInt(2, reg:names():length());

		local IrModule is mod: ();
		local IrFunction is fn: (name: 'demo_fn', retType: IrType:Void);
		local IrBlock is blk: fn:addBlock(label: 'entry');
		blk:append(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		mod:addFunction(fn: fn);

		local IBackendPlugin is mock: reg:get(name: 'mocktext');
		Assert:areEqualString('mocktext', mock:name());
		Assert:areEqualString('MOCK(linux):demo_fn', mock:emitText(mod: mod, targetOs: 'linux'));
		Assert:areEqualString('MOCK_RT(macos)', mock:emitRuntimeText(targetOs: 'macos'));

		local BackendBuildConfig is cfg: (targetOs: 'linux');
		local Int is rc: -1;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			rc: mock:compileAndLink(mod: mod, config: cfg, scope: scope);
		});
		Assert:areEqualInt(0, rc);
		Assert:isTrue(cfg:emittedLines > 0);
	}

	Function is testSpecLlvmPluginEmitsLlvmAndRuntime(){
		local SpecLlvmPlugin is llvm: ();
		Assert:areEqualString('specllvm', llvm:name());
		Assert:isTrue(llvm:description():length() > 0);

		local IrModule is mod: ();
		local IrFunction is fn: (name: 'hello_ir', retType: IrType:Void);
		local IrBlock is blk: fn:addBlock(label: 'entry');
		blk:append(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		mod:addFunction(fn: fn);

		local String is ll: llvm:emitText(mod: mod);
		Assert:isTrue(ll:contains(needle: 'define void @hello_ir()'));
		Assert:isTrue(llvm:emitRuntimeText(targetOs: 'linux'):contains(needle: 'spec_rt_os_name'));
		Assert:isTrue(llvm:emitRuntimeText(targetOs: 'macos'):contains(needle: 'spec_rt_os_name'));
		Assert:isTrue(llvm:emitRuntimeText(targetOs: 'windows'):contains(needle: 'spec_rt_os_name'));
		Assert:isTrue(llvm:supports(targetOs: 'linux', buildMode: 'dev'));
		Assert:isTrue(llvm:supports(targetOs: 'macos', buildMode: 'release'));
		Assert:isTrue(llvm:supports(targetOs: 'windows', buildMode: 'debug'));
		Assert:isFalse(llvm:supports(targetOs: 'unknown', buildMode: 'dev'));
		Assert:isFalse(llvm:supports(targetOs: 'linux', buildMode: 'unknown'));
	}
}

Class of IBackendPlugin is MockTextBackend{
	replace [String] is namespace: ['tests', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrFunction, IrModule]],
		['base', 'compiler', 'plugin', [BackendBuildConfig, IBackendPlugin]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace Function of String is name(){
		return 'mocktext';
	}

	replace Function of String is description(){
		return 'Mock text backend for unit tests';
	}

	replace Function of Boolean is supports(String is _targetOs, String is _buildMode){
		return true;
	}

	replace Function of Boolean is needsThinAst(){
		return false;
	}

	replace Function of Boolean is supportsObjLibCache(){
		return false;
	}

	replace Function of String is emitText(IrModule is mod, String is targetOs: ''){
		local Array of String is fnNames: Array();
		each mod:functions { (IrFunction is fn)
			fnNames:add(item: fn:name);
		}
		return "MOCK({{targetOs}}):{{fnNames:join(separator: ';')}}";
	}

	replace Function of String is emitModuleScoped(IrModule is mod, ThreadScope is _scope, Int is _threads, Boolean is _debugMode: false){
		return emitText(mod: mod, targetOs: 'scoped');
	}

	replace Function of String is emitOsShardText(IrModule is mod, Boolean is _debugMode: false){
		return emitText(mod: mod, targetOs: 'shard');
	}

	replace Function of String is emitRuntimeText(String is targetOs: ''){
		return "MOCK_RT({{targetOs}})";
	}

	replace Function of [String] is emitShardsScoped(
		IrModule is mod,
		Map of Boolean is _skipFnNames,
		ThreadScope is _scope,
		Int is _shards,
		Boolean is _allowSingleModule,
		Boolean is _debugMode: false
	){
		return [emitText(mod: mod, targetOs: 'shards')];
	}

	replace Function is emitSlicesStreamScoped(
		IrModule is _mod,
		[Map of Boolean] is _sliceFnSets,
		ThreadScope is _scope,
		Int is _threads,
		Map of Boolean is _ownedBySlices,
		Function of Void(Int, String) is _onSlice,
		Boolean is _debugMode: false
	){}

	replace Function of Int is compileAndLink(IrModule is mod, BackendBuildConfig is config, ThreadScope is _scope){
		local String is txt: emitText(mod: mod, targetOs: config:targetOs);
		config:emittedLines: txt:length();
		return 0;
	}
}
