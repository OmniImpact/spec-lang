#! Package base:plugin:specnative
#! Deterministic per-function native pass pipeline modeled on [OptimizerPipeline].
#! Holds stateless [INativePass] instances sorted by `(order, name)` so [planFunction]
#! can run safely across concurrent worker threads with zero shared mutable state.

Class is NativePipeline{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', PluginOrder],
		['base', 'compiler', 'ir', IrFunction],
		['base', 'plugin', 'specnative', [INativePass, NativeFnPlan]],
		['base', 'struct', Array]
	];

	[INativePass] is passes: [];

	replace Function is init(){
	}

	## Inserts [pass] into [passes] maintaining deterministic `(order, name)` order.
	Function is register(INativePass is pass){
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

	## Returns a comma-separated summary of registered pass names in execution order.
	Function of String is passNames(){
		local Array of String is names: Array();
		times passes:length() { (Int is i)
			names:add(item: passes:get(index: i):name());
		}
		return names:join(separator: ', ');
	}

	## Runs all registered passes over [fn] and returns a fresh [NativeFnPlan].
	Function of NativeFnPlan is planFunction(IrFunction is fn, Boolean is debugMode){
		local NativeFnPlan is plan: ();
		times passes:length() { (Int is i)
			passes:get(index: i):runOnFunction(fn: fn, plan: plan, debugMode: debugMode);
		}
		return plan;
	}
}
