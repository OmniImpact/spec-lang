#! Package base:sys:thread
#! Data-parallel worker pool supporting `forEach`, `map`, `mapFn`, `forEachIndex`, and `mapIndices` over bounded [ThreadScope]s.
##
## Uses lock-free atomic work-stealing (`|Int|`) across [threads] workers
## bounded by the caller's [ThreadScope], preserving deterministic index order
## in `map` / `mapFn` / `mapIndices` results and propagating worker errors
## cleanly to the enclosing scope.

Class is ThreadPool{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [ThreadScope, Task, ThreadPriority, ItemVisitor, ItemMapper, ThreadError]],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'core', SpecError]
	];

	local Int is workerCount: 1;
	local ThreadPriority is priority: ThreadPriority:NORMAL;
	local |Boolean| is closed: false;

	## Creates a [ThreadPool] with [threads] workers (defaults to hardware core count when `<= 0`).
	replace Function is init(Int is threads: 0, ThreadPriority is priority: ThreadPriority:NORMAL){
		local Int is n: if({ threads <= 0 }, { Process:threadCount() }, { threads });
		if { n < 1 } then { n: 1; }
		workerCount: n;
		:priority: priority;
	}

	## Returns the configured worker concurrency of this pool.
	Function of Int is threadCount(){
		return workerCount;
	}

	## Returns the scheduling priority configured for this pool.
	Function of ThreadPriority is threadPriority(){
		return priority;
	}

	## Marks this pool shut down; subsequent dispatches raise [ThreadError:POOL_SHUTDOWN].
	Function is shutdown(){
		closed:set(value: true);
	}

	## True once [shutdown] has been called.
	Function of Boolean is isShutdown(){
		return closed:get();
	}

	## Visits every index `0 .. count - 1` in parallel using [visit].
	Function is forEachIndex(ThreadScope is scope, Int is count, Function(Int) is visit){
		if { closed:get() } then {
			raiseError(error: SpecError(kind: ThreadError:POOL_SHUTDOWN, description: 'ThreadPool has been shut down.'));
		}
		if { count <= 0 } then { return; }
		if { workerCount <= 1 || count == 1 } then {
			times count { (Int is i)
				visit(i);
			}
			return;
		}
		local Int is nWorkers: if({ workerCount < count }, { workerCount }, { count });
		local |Int| is nextIdx: 0;
		local Array of Task of Int is tasks: Array();
		times nWorkers { (Int is w)
			tasks:add(item: scope:spawn(priority: priority, task: local Function of Int(){
				while { true } {
					local Int is idx: nextIdx:add(delta: 1);
					if { idx >= count } then { return 0; }
					visit(idx);
				}
				return 0;
			}));
		}
		times tasks:length() { (Int is ti)
			tasks:get(index: ti):await();
		}
	}

	## Visits every element of read-only [items] in parallel using [worker].
	Function is forEach(ThreadScope is scope, <<Array of T>> is items, ItemVisitor of T is worker){
		if { closed:get() } then {
			raiseError(error: SpecError(kind: ThreadError:POOL_SHUTDOWN, description: 'ThreadPool has been shut down.'));
		}
		local Int is count: items:length();
		if { count == 0 } then { return; }
		if { workerCount <= 1 || count == 1 } then {
			times count { (Int is i)
				worker:visit(index: i, item: items:get(index: i));
			}
			return;
		}
		local Int is nWorkers: if({ workerCount < count }, { workerCount }, { count });
		local |Int| is nextIdx: 0;
		local Array of Task of Int is tasks: Array();
		times nWorkers { (Int is w)
			tasks:add(item: scope:spawn(priority: priority, task: local Function of Int(){
				while { true } {
					local Int is idx: nextIdx:add(delta: 1);
					if { idx >= count } then { return 0; }
					worker:visit(index: idx, item: items:get(index: idx));
				}
				return 0;
			}));
		}
		times tasks:length() { (Int is ti)
			tasks:get(index: ti):await();
		}
	}

	## Maps every index `0 .. count - 1` in parallel using [mapFn], returning results in index order.
	Function of Array of R is mapIndices(ThreadScope is scope, Int is count, Function of R(Int) is mapFn){
		local Function of R(Int) is idxFn: mapFn;
		if { closed:get() } then {
			raiseError(error: SpecError(kind: ThreadError:POOL_SHUTDOWN, description: 'ThreadPool has been shut down.'));
		}
		local Array of R is results: Array();
		if { count <= 0 } then { return results; }
		if { workerCount <= 1 || count == 1 } then {
			times count { (Int is i)
				results:add(item: idxFn(i));
			}
			return results;
		}
		local Int is nWorkers: if({ workerCount < count }, { workerCount }, { count });
		local |Int| is nextIdx: 0;
		local [Array of Int] is idxBuckets: [];
		local [Array of R] is valBuckets: [];
		times nWorkers { (Int is w)
			idxBuckets:push(item: Array());
			valBuckets:push(item: Array());
		}
		local Array of Task of Int is tasks: Array();
		times nWorkers { (Int is w)
			local Array of Int is myIdxs: idxBuckets:get(index: w);
			local Array of R is myVals: valBuckets:get(index: w);
			tasks:add(item: scope:spawn(priority: priority, task: local Function of Int(){
				while { true } {
					local Int is idx: nextIdx:add(delta: 1);
					if { idx >= count } then { return 0; }
					local R is out: idxFn(idx);
					myIdxs:add(item: idx);
					myVals:add(item: out);
				}
				return 0;
			}));
		}
		times tasks:length() { (Int is ti)
			tasks:get(index: ti):await();
		}
		local Int is seedBucket: 0;
		while { seedBucket < nWorkers && valBuckets:get(index: seedBucket):length() == 0 } {
			seedBucket++;
		}
		local R is seed: valBuckets:get(index: seedBucket):get(index: 0);
		times count { (Int is i)
			results:add(item: seed);
		}
		times nWorkers { (Int is w)
			local Array of Int is idxs: idxBuckets:get(index: w);
			local Array of R is vals: valBuckets:get(index: w);
			times idxs:length() { (Int is k)
				results:set(index: idxs:get(index: k), item: vals:get(index: k));
			}
		}
		return results;
	}

	## Maps every element of read-only [items] in parallel using [worker], returning results in index order.
	Function of Array of R is map(ThreadScope is scope, <<Array of T>> is items, ItemMapper[T, R] is worker){
		if { closed:get() } then {
			raiseError(error: SpecError(kind: ThreadError:POOL_SHUTDOWN, description: 'ThreadPool has been shut down.'));
		}
		local Int is count: items:length();
		local Array of R is results: Array();
		if { count == 0 } then { return results; }
		if { workerCount <= 1 || count == 1 } then {
			times count { (Int is i)
				results:add(item: worker:map(index: i, item: items:get(index: i)));
			}
			return results;
		}
		local Int is nWorkers: if({ workerCount < count }, { workerCount }, { count });
		local |Int| is nextIdx: 0;
		local [Array of Int] is idxBuckets: [];
		local [Array of R] is valBuckets: [];
		times nWorkers { (Int is w)
			idxBuckets:push(item: Array());
			valBuckets:push(item: Array());
		}
		local Array of Task of Int is tasks: Array();
		times nWorkers { (Int is w)
			local Array of Int is myIdxs: idxBuckets:get(index: w);
			local Array of R is myVals: valBuckets:get(index: w);
			tasks:add(item: scope:spawn(priority: priority, task: local Function of Int(){
				while { true } {
					local Int is idx: nextIdx:add(delta: 1);
					if { idx >= count } then { return 0; }
					local R is out: worker:map(index: idx, item: items:get(index: idx));
					myIdxs:add(item: idx);
					myVals:add(item: out);
				}
				return 0;
			}));
		}
		times tasks:length() { (Int is ti)
			tasks:get(index: ti):await();
		}
		local Int is seedBucket: 0;
		while { seedBucket < nWorkers && valBuckets:get(index: seedBucket):length() == 0 } {
			seedBucket++;
		}
		local R is seed: valBuckets:get(index: seedBucket):get(index: 0);
		times count { (Int is i)
			results:add(item: seed);
		}
		times nWorkers { (Int is w)
			local Array of Int is idxs: idxBuckets:get(index: w);
			local Array of R is vals: valBuckets:get(index: w);
			times idxs:length() { (Int is k)
				results:set(index: idxs:get(index: k), item: vals:get(index: k));
			}
		}
		return results;
	}

	## Convenience overload: maps every element of [items] in parallel using a typed function or method reference [fn].
	Function of Array of R is mapFn(ThreadScope is scope, <<Array of T>> is items, Function of R(Int, <<T>>) is fn){
		if { closed:get() } then {
			raiseError(error: SpecError(kind: ThreadError:POOL_SHUTDOWN, description: 'ThreadPool has been shut down.'));
		}
		local Int is count: items:length();
		local Array of R is results: Array();
		if { count == 0 } then { return results; }
		if { workerCount <= 1 || count == 1 } then {
			times count { (Int is i)
				results:add(item: fn(i, items:get(index: i)));
			}
			return results;
		}
		local Int is nWorkers: if({ workerCount < count }, { workerCount }, { count });
		local |Int| is nextIdx: 0;
		local [Array of Int] is idxBuckets: [];
		local [Array of R] is valBuckets: [];
		times nWorkers { (Int is w)
			idxBuckets:push(item: Array());
			valBuckets:push(item: Array());
		}
		local Array of Task of Int is tasks: Array();
		times nWorkers { (Int is w)
			local Array of Int is myIdxs: idxBuckets:get(index: w);
			local Array of R is myVals: valBuckets:get(index: w);
			tasks:add(item: scope:spawn(priority: priority, task: local Function of Int(){
				while { true } {
					local Int is idx: nextIdx:add(delta: 1);
					if { idx >= count } then { return 0; }
					local R is out: fn(idx, items:get(index: idx));
					myIdxs:add(item: idx);
					myVals:add(item: out);
				}
				return 0;
			}));
		}
		times tasks:length() { (Int is ti)
			tasks:get(index: ti):await();
		}
		local Int is seedBucket: 0;
		while { seedBucket < nWorkers && valBuckets:get(index: seedBucket):length() == 0 } {
			seedBucket++;
		}
		local R is seed: valBuckets:get(index: seedBucket):get(index: 0);
		times count { (Int is i)
			results:add(item: seed);
		}
		times nWorkers { (Int is w)
			local Array of Int is idxs: idxBuckets:get(index: w);
			local Array of R is vals: valBuckets:get(index: w);
			times idxs:length() { (Int is k)
				results:set(index: idxs:get(index: k), item: vals:get(index: k));
			}
		}
		return results;
	}
}
