#! specunit: suite
#! Tests for Structured Concurrency: ThreadScope, Task of T, >>T<< queues,
#! Parallel:run, and compile-time scope enforcement.

Class of SpecUnitTest is TestThreads{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'sys', as Process()],
		['base', 'sys', as Time()],
		['base', 'struct', Array]
	];

	replace List of Str is testGroup: ['lang', 'concurrency'];
	replace TestScope is testScope: TestScope:STRESS;

	## 1. ThreadScope:open joins all unawaited tasks before returning, and Task:await returns typed results.
	Function is testThreadScopeLifecycleAndTypedAwait(){
		Process:atomicPut(slot: 200, value: 0);

		ThreadScope:open(body: local Function(ThreadScope is scope){
			# Spawn unawaited background task; ThreadScope:open must join it before returning
			scope:spawn(task: local Function(){
				Time:sleepMs(ms: 15);
				Process:atomicAdd(slot: 200, value: 10);
			});

			# Spawn typed String task and Int task
			local Task of String is strTask: scope:spawnTyped(task: {
				'hello-' . 'structured'
			});
			local Task of Int is intTask: scope:spawnTyped(task: {
				21 * 2
			});

			# Multi-waiter / repeated await() returns the same result safely
			Assert:areEqualString('hello-structured', strTask:await());
			Assert:areEqualString('hello-structured', strTask:await());
			Assert:isTrue(strTask:isDone());

			Assert:areEqualInt(42, intTask:await());
			Assert:areEqualInt(42, intTask:await());
			Assert:isTrue(intTask:isDone());
		});

		# Because ThreadScope:open joined all tasks before exiting, slot 200 is guaranteed to be 10
		Assert:areEqualInt(10, Process:atomicGet(slot: 200));
	}

	## 2. Dynamic nested task spawning, cancellation, and awaitAll barriers.
	Function is testCancellationAndBarriers(){
		Process:atomicPut(slot: 201, value: 0);
		Process:atomicPut(slot: 202, value: 0);

		ThreadScope:open(body: local Function(ThreadScope is scope){
			Assert:isFalse(scope:isCancelled());

			local Task of Int is t1: scope:spawnTyped(task: {
				Process:atomicAdd(slot: 201, value: 1);
				return 10;
			});
			local Task of Int is t2: scope:spawnTyped(task: {
				# Dynamically spawn a child task onto the same scope
				scope:spawn(task: local Function(){
					Process:atomicAdd(slot: 201, value: 100);
				});
				Process:atomicAdd(slot: 201, value: 2);
				return 20;
			});

			local Array of Task is group: Array([t1, t2]);
			scope:awaitAll(group: group, then: local Function(){
				# Both t1 and t2 have finished when `then` runs
				Process:atomicPut(slot: 202, value: t1:await() + t2:await());
			});

			scope:cancel();
			Assert:isTrue(scope:isCancelled());
		});

		Assert:areEqualInt(103, Process:atomicGet(slot: 201));
		Assert:areEqualInt(30, Process:atomicGet(slot: 202));
	}

	## 3. Multi-producer >>Int<< queue with dynamic growth and blocking take/close.
	Function is testMultiProducerQueue(){
		local >>Int<< is intQ: ();
		local Int is sum: 0;
		local Int is count: 0;

		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Array of Task is producers: Array();
			local Int is p: 0;
			while { p < 4 } {
				local Int is pIdx: p;
				local Task is pt: scope:spawn(task: local Function(){
					local Int is k: 1;
					while { k <= 25 } {
						intQ:push(item: (pIdx * 100) + k);
						k++;
					}
				});
				producers:add(item: pt);
				p++;
			}

			local >>Array of Task<< is prodQ: ();
			prodQ:push(item: producers);
			scope:spawn(task: local Function(){
				scope:awaitAll(group: prodQ:pop(default: Array()));
				intQ:close();
			});

			local Int is v: intQ:take(default: -1);
			while { v >= 0 } {
				sum: sum + v;
				count++;
				v: intQ:take(default: -1);
			}
		});

		# Each producer sends sum(1..25) = 325 plus 25 * (pIdx * 100)
		# Total = 4 * 325 + 25 * (0 + 100 + 200 + 300) = 1300 + 15000 = 16300
		Assert:areEqualInt(100, count);
		Assert:areEqualInt(16300, sum);
		Assert:isTrue(intQ:isClosed());
	}

	## 4. Producer-consumer >>String<< queue with close + default sentinel.
	Function is testStringQueueOrderAndClose(){
		local >>String<< is strQ: ();
		local Array of String is received: Array();

		ThreadScope:open(body: local Function(ThreadScope is scope){
			scope:spawn(task: local Function(){
				strQ:push(item: 'msg-1');
				strQ:push(item: 'msg-2');
				strQ:push(item: 'msg-3');
				strQ:push(item: 'msg-4');
				strQ:close();
			});

			local String is msg: strQ:take(default: '');
			while { msg != '' } {
				received:add(item: msg);
				msg: strQ:take(default: '');
			}
		});

		Assert:areEqualInt(4, received:length());
		Assert:areEqualString('msg-1', received:get(index: 0, default: ''));
		Assert:areEqualString('msg-2', received:get(index: 1, default: ''));
		Assert:areEqualString('msg-3', received:get(index: 2, default: ''));
		Assert:areEqualString('msg-4', received:get(index: 3, default: ''));
		Assert:areEqualString('empty', strQ:take(default: 'empty'));
	}

	## 5. Compile-time enforcement: threads cannot be spawned or scopes constructed outside ThreadScope:open.
	Function is testCompilerEnforcesThreadScope(){
		Assert:compilerRejects(
			source: '''
Class is BadDirectScopeInit{
	replace [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope]
	];
	replace Function is init(){
		local ThreadScope is s: ThreadScope:init();
	}
}
''',
			expect: "Cannot construct 'ThreadScope' directly"
		);

		Assert:compilerRejects(
			source: '''
Class is BadRawThreadSpawn{
	replace [[String]] is using: [
		['base', 'sys', as Thread()]
	];
	replace Function is init(){
		Thread:threadSpawn(task: local Function(){});
	}
}
''',
			expect: "Member 'threadSpawn' does not exist on 'Thread'"
		);

		Assert:compilerRejects(
			source: '''
Class is BadDirectTaskInit{
	replace [[String]] is using: [
		['base', 'sys', 'thread', Task]
	];
	replace Function is init(){
		local Task is t: Task:init();
	}
}
''',
			expect: "Missing required argument 'core' in 'Task:init'"
		);

		Assert:compilerRejects(
			source: '''
Class is BadScopeFieldEscape{
	replace [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope]
	];
	local ThreadScope is leakedScope;
	replace Function is init(){
	}
}
''',
			expect: "Cannot store 'ThreadScope' in field"
		);

		Assert:compilerRejects(
			source: '''
Class is BadScopeReturnEscape{
	replace [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope]
	];
	Function of ThreadScope is leak(ThreadScope is scope){
		return scope;
	}
	replace Function is init(){
	}
}
''',
			expect: "cannot return 'ThreadScope'"
		);

		Assert:compilerRejects(
			source: '''
Class is BadUnscopedParallelRun{
	replace [[String]] is using: [
		['base', 'sys', as Parallel()]
	];
	replace Function is init(){
		Parallel:run(threads: 2, iterations: 10, worker: local Function of Int(Int is idx, Int is cnt){ return 0; });
	}
}
''',
			expect: "Missing required argument 'scope' in 'Parallel:run'"
		);
	}

	Function is testCompilerEnforcesContainedTypes(){
		Assert:compilerRejects(
			source: '''
Class is BadContainedClassAccess{
	replace [[String]] is using: [
		['base', 'sys', 'thread', ThreadScopeRegistry]
	];
	replace Function is init(){
		local ThreadScopeRegistry is r: ();
	}
}
''',
			expect: "is 'contained' to package 'base:sys:thread'"
		);

		Assert:compilerRejects(
			source: '''
Class is BadContainedTaskCoreAccess{
	replace [[String]] is using: [
		['base', 'sys', 'thread', TaskCore]
	];
	replace Function is init(){
		local TaskCore is c: ();
	}
}
''',
			expect: "is 'contained' to package 'base:sys:thread'"
		);
	}
}
