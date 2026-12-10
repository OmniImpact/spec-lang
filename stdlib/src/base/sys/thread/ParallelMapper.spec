#! Package base:sys:thread
#! Typed data-parallel mapper (`ParallelMapper[T, R]`) over a [ThreadPool] and [ThreadScope].

Class is ParallelMapper[T, R]{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [ThreadScope, ThreadPool, Task, ItemMapper, ThreadError]],
		['base', 'struct', Array],
		['base', 'core', SpecError]
	];

	## Maps every element of read-only [items] in parallel using [worker], returning results in index order.
	Function of Array of R is map(ThreadPool is pool, ThreadScope is scope, <<Array of T>> is items, ItemMapper[T, R] is worker){
		if { pool:isShutdown() } then {
			raiseError(error: SpecError(kind: ThreadError:POOL_SHUTDOWN, description: 'ThreadPool has been shut down.'));
		}
		local Int is count: items:length();
		local Array of R is results: Array();
		if { count == 0 } then { return results; }
		local Int is workerCount: pool:threadCount();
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
			tasks:add(item: scope:spawn(priority: pool:threadPriority(), task: local Function of Int(){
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

	## Convenience overload: maps every element of [items] using a typed function or method reference [fn].
	Function of Array of R is mapFn(ThreadPool is pool, ThreadScope is scope, <<Array of T>> is items, Function of R(Int, <<T>>) is fn){
		if { pool:isShutdown() } then {
			raiseError(error: SpecError(kind: ThreadError:POOL_SHUTDOWN, description: 'ThreadPool has been shut down.'));
		}
		local Int is count: items:length();
		local Array of R is results: Array();
		if { count == 0 } then { return results; }
		local Int is workerCount: pool:threadCount();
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
			tasks:add(item: scope:spawn(priority: pool:threadPriority(), task: local Function of Int(){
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
