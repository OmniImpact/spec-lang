#! Package base:compiler:opt
#! Registers SpecOptimizer passes in a type-safe list and runs them in
#! deterministic (order, name) order over an IrModule.

Class is OptimizerPipeline{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', PluginOrder],
		['base', 'compiler', 'opt', [
			SpecOptimizer, ConstantFoldPass, ConstFieldPass, ClosureSpecPass, ArcPeepholePass, ArcBorrowPass, PoolElisionPass,
			IrInlinePass, WrapperUnwrapPass, ConcatFusionPass, AllocaPromoPass, InlineHintPass, DevirtPass
		]],
		['base', 'compiler', 'ir', IrModule],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope]
	];

	[SpecOptimizer] is passes: [];

	replace Function is init(Boolean is assumeSimd: false, Boolean is debugMode: false){
		local ConstantFoldPass is foldPass: ();
		if { assumeSimd } then {
			foldPass:foldSimdTrue: true;
		}
		local [SpecOptimizer] is defaults: [
			foldPass,
			DevirtPass(),
			ConstFieldPass(),
			ClosureSpecPass(),
			ArcPeepholePass(),
			ArcBorrowPass(passOrder: 19, passName: 'arc-borrow'),
			PoolElisionPass(passOrder: 20, passName: 'pool-elision'),
			IrInlinePass(),
			WrapperUnwrapPass(),
			ConcatFusionPass(),
			ArcBorrowPass(passOrder: 33, passName: 'arc-borrow-cleanup'),
			PoolElisionPass(passOrder: 34, passName: 'pool-elision-cleanup'),
			AllocaPromoPass(preserveDebugVars: debugMode),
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
		while { j > 0 && PluginOrder:precedes(
			aOrder: pass:order(), aName: pass:name(),
			bOrder: passes:get(index: j - 1):order(), bName: passes:get(index: j - 1):name()
		) } {
			passes:set(index: j, item: passes:get(index: j - 1));
			j--;
		}
		passes:set(index: j, item: pass);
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

	Function is runScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		times passes:length() { (Int is i)
			passes:get(index: i):runOnModuleScoped(mod: mod, scope: scope, threads: threads);
		}
	}
}
