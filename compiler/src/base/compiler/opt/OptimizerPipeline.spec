#! Package base:compiler:opt
#! Registers SpecOptimizer passes in a type-safe list and runs them in
#! deterministic (order, name) order over an IrModule.

Class is OptimizerPipeline{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [
			SpecOptimizer, ConstantFoldPass, ArcPeepholePass, PoolElisionPass,
			WrapperUnwrapPass, ConcatFusionPass, InlineHintPass, DevirtPass
		]],
		['base', 'compiler', 'ir', IrModule],
		['base', 'struct', Array]
	];

	[SpecOptimizer] is passes: [];

	replace Function is init(Boolean is assumeSimd: false){
		local ConstantFoldPass is foldPass: ConstantFoldPass();
		if { assumeSimd } then {
			foldPass:foldSimdTrue: true;
		}
		local [SpecOptimizer] is defaults: [
			foldPass,
			DevirtPass(),
			ArcPeepholePass(),
			PoolElisionPass(passOrder: 20, passName: 'pool-elision'),
			WrapperUnwrapPass(),
			ConcatFusionPass(),
			PoolElisionPass(passOrder: 34, passName: 'pool-elision-cleanup'),
			InlineHintPass()
		];
		times defaults:length() { (Int is i)
			register(pass: defaults:get(index: i));
		}
	}

	## Inserts [pass] into [passes] maintaining deterministic (order, name) order.
	Function is register(SpecOptimizer is pass){
		passes:push(item: pass);
		local Int is j: passes:length() - 1;
		while { j > 0 && precedes(a: pass, b: passes:get(index: j - 1)) } {
			passes:set(index: j, item: passes:get(index: j - 1));
			j--;
		}
		passes:set(index: j, item: pass);
	}

	local Function of Boolean is precedes(SpecOptimizer is a, SpecOptimizer is b){
		if { a:order() != b:order() } then { return a:order() < b:order(); }
		return a:name() < b:name();
	}

	## Returns a comma-separated summary of the active pass names in execution order.
	Function of String is passNames(){
		local Array of String is names: Array();
		times passes:length() { (Int is i)
			names:add(item: passes:get(index: i):name());
		}
		return names:join(separator: ', ');
	}

	Function is run(IrModule is mod){
		times passes:length() { (Int is i)
			passes:get(index: i):runOnModule(mod: mod);
		}
	}
}
