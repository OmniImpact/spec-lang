#! specunit: suite
#! Stress tests for cross-thread ARC refcount contention, thread-local Pool
#! ownership transfer, and cross-thread object destruction.

Class of SpecUnitTest is TestCrossThreadArcStress{
	replace [String] is namespace: ['tests', 'lang'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', 'thread', [ThreadScope, ThreadPool, Task]],
		['base', 'struct', Array]
	];

	replace List of Str is testGroup: ['lang', 'concurrency'];
	replace TestScope is testScope: TestScope:STRESS;

	## Producers allocate ARC graphs on worker threads, transfer via >>T<<,
	## drop producer refs, and consumers free them on separate threads.
	Function is testQueueCrossThreadTransferAndFree(){
		local |Int| is itemDestroyed: 0;
		local |Int| is nodeDestroyed: 0;
		local |Int| is consumedCount: 0;
		local |Int| is weightSum: 0;
		local |Int| is producersDone: 0;
		local Int is numProducers: 4;
		local Int is itemsPerProducer: 250;
		local Int is totalItems: numProducers * itemsPerProducer;
		local >>TrackedArcItem<< is q: ();

		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Int is p: 0;
			while { p < numProducers } {
				local Int is pid: p;
				scope:spawn(task: local Function(){
					local Int is i: 0;
					while { i < itemsPerProducer } {
						local Int is id: pid * itemsPerProducer + i;
						local TrackedArcNode is nd: (tag: 'node_' . id, weight: 3, destroyedCount: nodeDestroyed);
						local TrackedArcItem is it: (id: id, label: 'item_' . id, child: nd, destroyedCount: itemDestroyed);
						q:push(item: it);
						i++;
					}
					if { producersDone:add(delta: 1) + 1 == numProducers } then {
						q:close();
					}
				});
				p++;
			}

			local Int is c: 0;
			while { c < 4 } {
				scope:spawn(task: local Function(){
					while { q:tryTake(action: local Function(TrackedArcItem is it){
						if { it:label:startsWith(prefix: 'item_') && it:child:tag:startsWith(prefix: 'node_') } then {
							weightSum:add(delta: it:child:weight);
						}
						consumedCount:add(delta: 1);
					}) } {}
				});
				c++;
			}
		});

		Assert:areEqualInt(totalItems, consumedCount:get());
		Assert:areEqualInt(totalItems * 3, weightSum:get());
		Assert:areEqualInt(totalItems, itemDestroyed:get());
		Assert:areEqualInt(totalItems, nodeDestroyed:get());
	}

	local Function of Int is runSharedReadOnlyContention(|Int| is itemDestroyed, |Int| is nodeDestroyed){
		local |Int| is totalLen: 0;
		local Int is workers: 8;
		local Int is iters: 500;
		local TrackedArcNode is nd: (tag: 'shared_node', weight: 7, destroyedCount: nodeDestroyed);
		local <<TrackedArcItem>> is roItem: TrackedArcItem(id: 99, label: 'shared_item', child: nd, destroyedCount: itemDestroyed);
		local <<Array of String>> is roArr: Array(['alpha', 'beta', 'gamma', 'delta']);

		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Int is w: 0;
			while { w < workers } {
				local Int is wid: w;
				scope:spawn(task: local Function(){
					local Int is i: 0;
					local Int is acc: 0;
					while { i < iters } {
						local <<TrackedArcItem>> is alias: roItem;
						local String is s1: alias:label;
						local String is s2: roArr:get(index: (wid + i) % 4);
						acc: acc + s1:length() + s2:length();
						i++;
					}
					totalLen:add(delta: acc);
				});
				w++;
			}
		});
		return totalLen:get();
	}

	## Hammers atomic ARC retain/release on shared <<T>> graphs across 8 workers.
	Function is testSharedReadOnlyRefcountContention(){
		local |Int| is itemDestroyed: 0;
		local |Int| is nodeDestroyed: 0;
		local Int is totalLen: runSharedReadOnlyContention(itemDestroyed: itemDestroyed, nodeDestroyed: nodeDestroyed);

		Assert:isTrue(totalLen > 0);
		Assert:areEqualInt(1, itemDestroyed:get());
		Assert:areEqualInt(1, nodeDestroyed:get());
	}

	local Function of Int is runTaskAwaitPoolTransfer(Int is taskCount, |Int| is itemDestroyed, |Int| is nodeDestroyed){
		local Array of TrackedArcItem is collected: Array();
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Array of Task of TrackedArcItem is tasks: Array();
			local Int is i: 0;
			while { i < taskCount } {
				local Int is idx: i;
				local Task of TrackedArcItem is t: scope:spawnTyped(task: local Function of TrackedArcItem(){
					local TrackedArcNode is nd: (tag: 'pool_node_' . idx, weight: idx + 1, destroyedCount: nodeDestroyed);
					return TrackedArcItem(id: idx, label: 'pool_item_' . idx, child: nd, destroyedCount: itemDestroyed);
				});
				tasks:add(item: t);
				i++;
			}
			local Int is j: 0;
			while { j < taskCount } {
				local TrackedArcItem is got: tasks:get(index: j):await();
				collected:add(item: got);
				j++;
			}
		});

		# Workers have all exited; verify returned objects are still valid on main thread.
		local Int is okCount: 0;
		local Int is k: 0;
		while { k < taskCount } {
			local TrackedArcItem is it: collected:get(index: k);
			if { it:id == k && it:label == 'pool_item_' . k && it:child:weight == k + 1 } then {
				okCount++;
			}
			k++;
		}
		return okCount;
	}

	## Typed tasks allocate ARC objects in worker claim pools and return them
	## via Task:await(); objects must survive worker exit and free on main thread.
	Function is testTaskAwaitReturnsWorkerPoolAllocatedArcObjects(){
		local |Int| is itemDestroyed: 0;
		local |Int| is nodeDestroyed: 0;
		local Int is taskCount: 8;
		local Int is okCount: runTaskAwaitPoolTransfer(taskCount: taskCount, itemDestroyed: itemDestroyed, nodeDestroyed: nodeDestroyed);

		Assert:areEqualInt(taskCount, okCount);
		Assert:areEqualInt(taskCount, itemDestroyed:get());
		Assert:areEqualInt(taskCount, nodeDestroyed:get());
	}

	local Function of Int is runThreadPoolMapChurn(Int is count, |Int| is itemDestroyed, |Int| is nodeDestroyed){
		local ThreadPool is pool: (threads: 4);
		local Array of TrackedArcItem is results: Array();
		ThreadScope:open(body: local Function(ThreadScope is scope){
			results: pool:mapIndices(scope: scope, count: count, mapFn: local Function of TrackedArcItem(Int is idx){
				local TrackedArcNode is nd: (tag: 'map_node_' . idx, weight: 2, destroyedCount: nodeDestroyed);
				return TrackedArcItem(id: idx, label: 'map_item_' . idx, child: nd, destroyedCount: itemDestroyed);
			});
		});
		pool:shutdown();

		Assert:areEqualInt(count, results:length());
		local Int is validCount: 0;
		local Int is i: 0;
		while { i < count } {
			local TrackedArcItem is it: results:get(index: i);
			if { it:id == i && it:label == 'map_item_' . i && it:child:tag == 'map_node_' . i } then {
				validCount++;
			}
			i++;
		}
		return validCount;
	}

	## ThreadPool:mapIndices allocates 400 ARC items across pool workers and
	## returns them to the main thread for verification and destruction.
	Function is testThreadPoolMapHighChurnArcObjects(){
		local |Int| is itemDestroyed: 0;
		local |Int| is nodeDestroyed: 0;
		local Int is count: 400;
		local Int is validCount: runThreadPoolMapChurn(count: count, itemDestroyed: itemDestroyed, nodeDestroyed: nodeDestroyed);

		Assert:areEqualInt(count, validCount);
		Assert:areEqualInt(count, itemDestroyed:get());
		Assert:areEqualInt(count, nodeDestroyed:get());
	}

	## Two-stage cross-thread pipeline: stage-1 items free on stage-2 workers,
	## stage-2 items free on the main thread.
	Function is testTwoStagePipelineCrossThreadFrees(){
		local |Int| is stage1Destroyed: 0;
		local |Int| is stage1NodeDestroyed: 0;
		local |Int| is stage2Destroyed: 0;
		local |Int| is stage2NodeDestroyed: 0;
		local |Int| is stage2Done: 0;
		local Int is total: 200;
		local Int is midWorkers: 2;
		local >>TrackedArcItem<< is q1: ();
		local >>TrackedArcItem<< is q2: ();
		local Int is mainReceived: 0;

		ThreadScope:open(body: local Function(ThreadScope is scope){
			scope:spawn(task: local Function(){
				local Int is i: 0;
				while { i < total } {
					local TrackedArcNode is nd: (tag: 's1_' . i, weight: 1, destroyedCount: stage1NodeDestroyed);
					q1:push(item: TrackedArcItem(id: i, label: 'p1_' . i, child: nd, destroyedCount: stage1Destroyed));
					i++;
				}
				q1:close();
			});

			local Int is w: 0;
			while { w < midWorkers } {
				scope:spawn(task: local Function(){
					while { q1:tryTake(action: local Function(TrackedArcItem is s1){
						local TrackedArcNode is nd2: (tag: 's2_' . s1:child:tag, weight: 2, destroyedCount: stage2NodeDestroyed);
						q2:push(item: TrackedArcItem(id: s1:id, label: 'p2_' . s1:label, child: nd2, destroyedCount: stage2Destroyed));
					}) } {}
					if { stage2Done:add(delta: 1) + 1 == midWorkers } then {
						q2:close();
					}
				});
				w++;
			}

			while { q2:tryTake(action: local Function(TrackedArcItem is s2){
				if { s2:label:startsWith(prefix: 'p2_p1_') && s2:child:tag:startsWith(prefix: 's2_s1_') } then {
					mainReceived++;
				}
			}) } {}
		});

		Assert:areEqualInt(total, mainReceived);
		Assert:areEqualInt(total, stage1Destroyed:get());
		Assert:areEqualInt(total, stage1NodeDestroyed:get());
		Assert:areEqualInt(total, stage2Destroyed:get());
		Assert:areEqualInt(total, stage2NodeDestroyed:get());
	}
}

Class is TrackedArcNode{
	replace [String] is namespace: ['tests', 'lang'];

	String is tag: '';
	Int is weight: 0;
	|Int| is destroyedCount;

	replace Function is init(String is tag, Int is weight, |Int| is destroyedCount){
		:tag: tag;
		:weight: weight;
		:destroyedCount: destroyedCount;
	}

	replace Function is destroy(){
		destroyedCount:add(delta: 1);
	}
}

Class is TrackedArcItem{
	replace [String] is namespace: ['tests', 'lang'];

	Int is id: 0;
	String is label: '';
	TrackedArcNode is child;
	|Int| is destroyedCount;

	replace Function is init(Int is id, String is label, TrackedArcNode is child, |Int| is destroyedCount){
		:id: id;
		:label: label;
		:child: child;
		:destroyedCount: destroyedCount;
	}

	replace Function is destroy(){
		destroyedCount:add(delta: 1);
	}
}
