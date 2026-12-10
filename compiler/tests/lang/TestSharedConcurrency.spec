#! specunit: suite
#! Unit tests for safe concurrency primitives:
#! |Scalar| atomics, <<T>> deep read-only, >>T<< queues, RowSlice, ThreadPool, and compile-time capture checks.

Class of SpecUnitTest is TestSharedConcurrency{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', 'thread', [ThreadScope, ThreadPool, RowSlice]],
		['base', 'struct', Array]
	];

	replace List of Str is testGroup: ['lang', 'concurrency'];
	replace TestScope is testScope: TestScope:STRESS;

	## Concurrent increments through |Int| must be race-free.
	Function is testAtomicConcurrentCounter(){
		local |Int| is counter: 0;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Int is t: 0;
			while { t < 4 } {
				scope:spawn(task: local Function(){
					local Int is i: 0;
					while { i < 250 } {
						counter:add(delta: 1);
						i++;
					}
				});
				t++;
			}
		});
		Assert:areEqualInt(1000, counter:get());
	}

	## <<Array of String>> shares read-only inputs across tasks cleanly.
	Function is testReadOnlySharing(){
		local <<Array of String>> is ro: Array(['alpha', 'beta', 'gamma', 'delta']);
		local |Int| is totalLen: 0;
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Int is i: 0;
			while { i < 4 } {
				local Int is idx: i;
				scope:spawn(task: local Function(){
					local String is w: ro:get(index: idx);
					totalLen:add(delta: w:length());
				});
				i++;
			}
		});
		Assert:areEqualInt(19, totalLen:get());
	}

	## RowSlice:split partitions [0..height) into contiguous, non-overlapping strips.
	Function is testRowSliceSplit(){
		local Array of RowSlice is strips: RowSlice:split(pixelsPtr: 4096, strideW: 256, width: 256, height: 10, chunks: 4);
		Assert:areEqualInt(4, strips:length());
		Assert:areEqualInt(0, strips:get(index: 0):yStart);
		Assert:areEqualInt(3, strips:get(index: 0):yEnd);
		Assert:areEqualInt(3, strips:get(index: 1):yStart);
		Assert:areEqualInt(6, strips:get(index: 1):yEnd);
		Assert:areEqualInt(6, strips:get(index: 2):yStart);
		Assert:areEqualInt(8, strips:get(index: 2):yEnd);
		Assert:areEqualInt(8, strips:get(index: 3):yStart);
		Assert:areEqualInt(10, strips:get(index: 3):yEnd);

		# Fewer rows than chunks clamps strip count to height
		local Array of RowSlice is small: RowSlice:split(pixelsPtr: 4096, strideW: 16, width: 16, height: 2, chunks: 8);
		Assert:areEqualInt(2, small:length());
		Assert:areEqualInt(0, small:get(index: 0):yStart);
		Assert:areEqualInt(1, small:get(index: 0):yEnd);
		Assert:areEqualInt(1, small:get(index: 1):yStart);
		Assert:areEqualInt(2, small:get(index: 1):yEnd);

		# Zero pixelsPtr returns empty strip array cleanly
		local Array of RowSlice is empty: RowSlice:split(pixelsPtr: 0, strideW: 16, width: 16, height: 10, chunks: 4);
		Assert:areEqualInt(0, empty:length());
	}

	## ThreadPool:mapIndices returns results in deterministic index order.
	Function is testThreadPoolMapIndices(){
		local ThreadPool is pool: (threads: 3);
		local Array of String is out: Array();
		ThreadScope:open(body: local Function(ThreadScope is scope){
			out: pool:mapIndices(scope: scope, count: 6, mapFn: local Function of String(Int is i){
				return 'item_' . i;
			});
		});
		pool:shutdown();
		Assert:areEqualInt(6, out:length());
		Assert:areEqualString('item_0', out:get(index: 0));
		Assert:areEqualString('item_3', out:get(index: 3));
		Assert:areEqualString('item_5', out:get(index: 5));
	}

	## Capturing a mutable local class in ThreadScope:spawn must fail at compile time.
	Function is testRejectsMutableLocalCaptureInSpawn(){
		Assert:compilerRejects(
			source: '''
Class is UnsafeCounter{
	Int is count: 0;
}
Class is UnsafeSpawnApp{
	replace [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope]
	];
	replace Function is init(){
		local UnsafeCounter is c: UnsafeCounter();
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					c:count: c:count + 1;
				});
			}
		);
	}
}
''',
			expect: "Cannot capture mutable 'c' of type 'UnsafeCounter' in concurrent task"
		);
	}

	## Capturing mutable `self` (`:`) in ThreadScope:spawn must fail at compile time.
	Function is testRejectsMutableSelfCaptureInSpawn(){
		Assert:compilerRejects(
			source: '''
Class is MutableWorker{
	replace [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope]
	];
	Int is count: 0;
	replace Function is init(){
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					:count: :count + 1;
				});
			}
		);
	}
}
''',
			expect: "Cannot capture mutable 'self' ('MutableWorker') in concurrent task"
		);
	}
}
