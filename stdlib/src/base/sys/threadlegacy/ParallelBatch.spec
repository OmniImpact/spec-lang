#! Package base:sys:threadlegacy
#! Fork-join collector (`ParallelBatch of R`) that spawns [count] indexed tasks
#! on a [ThreadScope] and returns their results in deterministic index order.

Class is ParallelBatch of R{
	replace [String] is namespace: ['base', 'sys', 'threadlegacy'];

	merge [[String]] is using: [
		['base', 'sys', 'threadlegacy', [ThreadScope, Task]],
		['base', 'struct', Array]
	];

	local Function of R is invokeWorker(Function is worker, Int is index){
		return worker(index);
	}

	## Spawns [count] tasks in [scope], invoking `worker(index)` for `0 <= index < count`,
	## and returns an [Array] of results in deterministic index order.
	Function of Array of R is collect(ThreadScope is scope, Int is count, Function is worker){
		local Array of Task of R is tasks: Array();
		local Int is i: 0;
		while { i < count } {
			local Int is idx: i;
			local Task of R is t: scope:spawn(task: local Function of R(){
				return invokeWorker(worker: worker, index: idx);
			});
			tasks:add(item: t);
			i: i + 1;
		}
		local Array of R is results: Array();
		local Int is k: 0;
		while { k < tasks:length() } {
			local Task of R is tk: tasks:get(index: k);
			results:add(item: tk:await());
			k: k + 1;
		}
		return results;
	}
}
