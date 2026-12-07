#! Package base:compiler:opt
#! Registers SpecOptimizer passes explicitly and runs them in deterministic
#! (order, name) order over an IrModule.

Class is OptimizerPipeline{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [
			SpecOptimizer, ConstantFoldPass, ArcPeepholePass, PoolElisionPass,
			WrapperUnwrapPass, ConcatFusionPass, InlineHintPass, DevirtPass
		]],
		['base', 'compiler', 'ir', IrModule],
		['base', 'struct', Array],
		['base', 'struct', as Sort()]
	];

	[SpecOptimizer] is passes: [];

	replace Function is init(Boolean is assumeSimd: false){
		local ConstantFoldPass is foldPass: ConstantFoldPass();
		if({ assumeSimd }, {
			foldPass:foldSimdTrue: true;
		});
		local Array of Any is found: Array([
			foldPass,
			ArcPeepholePass(),
			PoolElisionPass(),
			WrapperUnwrapPass(),
			ConcatFusionPass(),
			InlineHintPass(),
			DevirtPass()
		]);
		Sort:sortBy(values: found, compare: local Function of Int(Any is a, Any is b){
			local SpecOptimizer is pa: a as SpecOptimizer;
			local SpecOptimizer is pb: b as SpecOptimizer;
			if({ pa:order() != pb:order() }, { return pa:order() - pb:order(); });
			if({ pa:name() < pb:name() }, { return -1; });
			if({ pa:name() > pb:name() }, { return 1; });
			return 0;
		});
		local Int is i: 0;
		while({ i < found:length() }, {
			local SpecOptimizer is p: found:get(index: i) as SpecOptimizer;
			passes:push(item: p);
			i++;
		});
	}

	## Returns a comma-separated summary of the active pass names in execution order.
	Function of String is passNames(){
		local Array of String is names: Array();
		local Int is i: 0;
		while({ i < passes:length() }, {
			names:add(item: passes:get(index: i):name());
			i++;
		});
		return names:join(separator: ', ');
	}

	Function is run(IrModule is mod){
		local Int is i: 0;
		while({ i < passes:length() }, {
			local SpecOptimizer is pass: passes:get(index: i);
			pass:runOnModule(mod: mod);
			i++;
		});
		local PoolElisionPass is cleanupPool: PoolElisionPass();
		cleanupPool:runOnModule(mod: mod);
	}
}
