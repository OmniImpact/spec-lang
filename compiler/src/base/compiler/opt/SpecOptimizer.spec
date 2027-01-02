#! Package base:compiler:opt
#! Base class for pluggable IR optimization passes.
##
## Subclasses are discovered via Introspection at compiler startup, sorted
## deterministically by (order(), name()), and executed on the IR module.

Class is SpecOptimizer{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrModule, IrFunction]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	replace Function is init(){
		return;
	}

	## Human-readable pass identifier (also used as deterministic tie-breaker).
	Function of String is name(){
		return 'SpecOptimizer';
	}

	## Deterministic pipeline ordering key (lower runs earlier).
	Function of Int is order(){
		return 100;
	}

	## Module-level optimization hook. Default delegates to runOnFunction()
	## for each non-external function in [mod].
	Function is runOnModule(IrModule is mod){
		local Int is i: 0;
		while { i < mod:functions:length() } {
			local IrFunction is fn: mod:functions:get(index: i);
			if { !fn:isExternal && !fn:isPreOptimized } then {
				runOnFunction(fn: fn);
			}
			i++;
		}
	}

	## Module-level optimization hook with [ThreadScope]. Defaults to [runOnModule].
	Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		runOnModule(mod: mod);
	}

	local Function of Task of Int is spawnFunctionWorker(
		ThreadScope is scope,
		IrModule is mod,
		Int is sIdx,
		Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>SpecOptimizer<< is passQ: ();
		modQ:push(item: mod);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of Int(){
			local IrModule is m: modQ:pop(default: IrModule());
			local SpecOptimizer is p: passQ:pop(default: SpecOptimizer());
			range sIdx eIdx { (Int is k)
				local IrFunction is fn: m:functions:get(index: k);
				if { !fn:isExternal && !fn:isPreOptimized } then {
					p:runOnFunction(fn: fn);
				}
			}
			return 0;
		});
	}

	## Parallelizes [runOnFunction] across [threads] workers inside [scope].
	Function is runParallelFunctions(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			runOnModule(mod: mod);
			return;
		}
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of Int] is workerTasks: [];
		local Int is curStart: 0;
		local Int is w: 0;
		while { w < nWorkers } {
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			workerTasks:push(item: spawnFunctionWorker(scope: scope, mod: mod, sIdx: sIdx, eIdx: eIdx));
			w++;
		}
		times workerTasks:length() { (Int is wi)
			workerTasks:get(index: wi):await();
		}
	}

	## Function-level optimization hook.
	Function is runOnFunction(IrFunction is fn){
	}
}
