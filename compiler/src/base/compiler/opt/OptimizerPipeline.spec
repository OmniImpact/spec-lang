#! Package base:compiler:opt
#! Registers SpecOptimizer passes in a type-safe list and runs them in
#! deterministic (order, name) order over an IrModule.

Class is OptimizerPipeline{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', PluginOrder],
		['base', 'compiler', 'opt', [
			SpecOptimizer, ConstantFoldPass, ConstFieldPass, ClosureSpecPass, ArcPeepholePass, ArcBorrowPass, PoolElisionPass,
			IrInlinePass, WrapperUnwrapPass, ConcatFusionPass, StackAllocPass, AllocaPromoPass, InlineHintPass, DevirtPass,
			IrSmallUnrollPass, IrLicmPass, IrSimdLoopPass, IrPrunePass, PanicAnalysis
		]],
		['base', 'compiler', 'ir', [IrFunction, IrModule]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', ThreadScope]
	];

	[SpecOptimizer] is passes: [];

	replace Function is init(Boolean is assumeSimd: false, Boolean is debugMode: false, Boolean is devFast: false){
		local ConstantFoldPass is foldPass: ();
		if { assumeSimd } then {
			foldPass:foldSimdTrue: true;
		}
		if { devFast } then {
			local [SpecOptimizer] is fastPasses: [
				foldPass,
				ArcPeepholePass(),
				AllocaPromoPass(preserveDebugVars: debugMode)
			];
			times fastPasses:length() { (Int is fi)
				register(pass: fastPasses:get(index: fi));
			}
			return;
		}
		local [SpecOptimizer] is defaults: [
			foldPass,
			DevirtPass(),
			ConstFieldPass(),
			ClosureSpecPass(),
			ArcPeepholePass(),
			ArcBorrowPass(passOrder: 19, passName: 'arc-borrow'),
			PoolElisionPass(passOrder: 20, passName: 'pool-elision'),
			WrapperUnwrapPass(),
			ConcatFusionPass(),
			StackAllocPass(),
			ArcBorrowPass(passOrder: 33, passName: 'arc-borrow-cleanup'),
			PoolElisionPass(passOrder: 34, passName: 'pool-elision-cleanup'),
			AllocaPromoPass(preserveDebugVars: debugMode)
		];
		if { !debugMode } then {
			defaults:push(item: IrInlinePass());
			defaults:push(item: InlineHintPass());
			defaults:push(item: IrSmallUnrollPass());
			defaults:push(item: IrLicmPass());
			defaults:push(item: IrSimdLoopPass());
			defaults:push(item: IrPrunePass());
		}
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

	local Function of [IrFunction] is detachExternFunctions(IrModule is mod, [Boolean] is wasDetachedOut){
		local [IrFunction] is externs: [];
		if { !mod:isLibCacheBuild && !mod:isOsShardOnly } then { return externs; }
		local [IrFunction] is defined: [];
		each mod:functions { (IrFunction is fn)
			if { fn:isExternal || fn:isPreOptimized } then {
				externs:push(item: fn);
				wasDetachedOut:push(item: true);
				if { fn:isPreOptimized && !fn:isExternal } then {
					mod:detachedPreOptFns:push(item: fn);
				}
			} else {
				defined:push(item: fn);
				wasDetachedOut:push(item: false);
			}
		}
		mod:functions: defined;
		return externs;
	}

	local Function is reattachExternFunctions(IrModule is mod, [IrFunction] is externs, [Boolean] is wasDetached){
		mod:detachedPreOptFns: [];
		if { externs:length() == 0 } then { return; }
		if { wasDetached:length() == externs:length() + mod:functions:length() } then {
			local [IrFunction] is merged: [];
			local Int is ei: 0;
			local Int is di: 0;
			each wasDetached { (Boolean is isDet)
				if { isDet } then {
					merged:push(item: externs:get(index: ei));
					ei++;
				} else {
					merged:push(item: mod:functions:get(index: di));
					di++;
				}
			}
			mod:functions: merged;
			return;
		}
		each externs { (IrFunction is fn)
			mod:functions:push(item: fn);
		}
	}

	Function is run(IrModule is mod){
		local Map of Boolean is nrFns: PanicAnalysis:markNoReturn(mod: mod);
		Process:mapFreeze(m: nrFns);
		mod:noReturnFns: nrFns;
		mod:noReturnComputed: true;
		local [Boolean] is wasDetached: [];
		local [IrFunction] is externs: detachExternFunctions(mod: mod, wasDetachedOut: wasDetached);
		times passes:length() { (Int is i)
			passes:get(index: i):runOnModule(mod: mod);
		}
		reattachExternFunctions(mod: mod, externs: externs, wasDetached: wasDetached);
	}

	## Runs all registered passes over [mod] using [scope] and [threads], invoking optional progress callbacks.
	Function is runScoped(
		IrModule is mod,
		ThreadScope is scope,
		Int is threads: 1,
		Function(Int, Int, String, Int) is onPassStart: local Function(Int is _idx, Int is _tot, String is _name, Int is _ord){},
		Function(Int, Int, String, Int, Int, Int) is onPassDone: local Function(Int is _idx, Int is _tot, String is _name, Int is _ord, Int is _ms, Int is _fns){},
		Function of Boolean() is isCancelled: local Function of Boolean(){ false }
	){
		local Map of Boolean is nrFns: PanicAnalysis:markNoReturnScoped(mod: mod, scope: scope, threads: threads);
		Process:mapFreeze(m: nrFns);
		mod:noReturnFns: nrFns;
		mod:noReturnComputed: true;
		local [Boolean] is wasDetached: [];
		local [IrFunction] is externs: detachExternFunctions(mod: mod, wasDetachedOut: wasDetached);
		local Int is total: passes:length();
		times total { (Int is i)
			if { isCancelled() } then {
				reattachExternFunctions(mod: mod, externs: externs, wasDetached: wasDetached);
				return;
			}
			local SpecOptimizer is p: passes:get(index: i);
			local String is pName: p:name();
			local Int is pOrd: p:order();
			onPassStart(i + 1, total, pName, pOrd);
			local Int is t0: Process:clockMs();
			p:runOnModuleScoped(mod: mod, scope: scope, threads: threads);
			local Int is elapsed: Process:clockMs() - t0;
			onPassDone(i + 1, total, pName, pOrd, elapsed, mod:functions:length());
		}
		reattachExternFunctions(mod: mod, externs: externs, wasDetached: wasDetached);
	}
}
