#! specunit: suite
#! Unit tests for Tier 1 safe concurrency primitives:
#! Shared of T, ReadOnly of T, RowSlice, and ParallelBatch of R.

Class of SpecUnitTest is TestSharedConcurrency{
	replace [[String]] is using: [
		['specunit', SpecUnitTest],
		['specunit', SpecUnitRunner],
		['specunit', as Assert()],
		['base', 'sys', 'thread', [ThreadScope, Task, Shared, ReadOnly, RowSlice, ParallelBatch]],
		['base', 'sys', as Loops()],
		['base', 'struct', Array]
	];

	## Concurrent mutations through Shared of T must be race-free.
	Function is testSharedConcurrentCounter(){
		local Shared of SharedCounter is counter: Shared(value: SharedCounter());
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Int is t: 0;
			while({ t < 4 }, {
				scope:spawn(task: local Function(){
					local Int is i: 0;
					while({ i < 250 }, {
						counter:with(action: local Function(SharedCounter is c){
							c:count: c:count + 1;
						});
						i: i + 1;
					});
				});
				t: t + 1;
			});
		});
		local Int is finalCount: 0;
		counter:with(action: local Function(SharedCounter is c){
			finalCount: c:count;
		});
		Assert:areEqualInt(1000, finalCount);
	}

	## Reentrant Shared:with on the same thread must not deadlock, and Shared:get/set work cleanly.
	Function is testSharedReentrantAndGetSet(){
		local Shared of SharedCounter is counter: Shared(value: SharedCounter());
		counter:with(action: local Function(SharedCounter is c){
			c:count: 10;
			counter:with(action: local Function(SharedCounter is inner){
				inner:count: inner:count + 5;
			});
		});
		Assert:areEqualInt(15, counter:get():count);

		local Shared of Int is num: Shared(value: 7);
		Assert:areEqualInt(7, num:get());
		num:set(value: 42);
		Assert:areEqualInt(42, num:get());
	}

	## Raising a SpecError inside Shared:with must release the mutex via Defer so subsequent calls do not deadlock.
	Function is testSharedUnlocksOnError(){
		local Shared of SharedCounter is counter: Shared(value: SharedCounter());
		local Boolean is caught: false;
		ThreadScope:open(
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					counter:with(action: local Function(SharedCounter is c){
						c:count: 1;
						:raiseError(error: SpecError:init(kind: SharedErrKind:BOOM, description: 'boom inside with'));
					});
				});
			},
			onError: local Function of Boolean(SpecError is _err){
				caught: true;
				return true;
			}
		);
		Assert:isTrue(caught);
		# Must acquire lock cleanly without deadlocking
		counter:with(action: local Function(SharedCounter is c){
			c:count: c:count + 10;
		});
		Assert:areEqualInt(11, counter:get():count);
	}

	## ReadOnly of T shares pre-built inputs across tasks cleanly.
	Function is testReadOnlySharing(){
		local Array of String is words: Array(['alpha', 'beta', 'gamma', 'delta']);
		local ReadOnly of Array of String is ro: ReadOnly(value: words);
		local Shared of Int is totalLen: Shared(value: 0);
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Int is i: 0;
			while({ i < 4 }, {
				local Int is idx: i;
				scope:spawn(task: local Function(){
					local String is w: ro:get():get(index: idx);
					totalLen:update(action: local Function of Int(Int is cur){ cur + w:length() });
				});
				i: i + 1;
			});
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

	## ParallelBatch:collect returns results in deterministic index order.
	Function is testParallelBatchCollect(){
		local ParallelBatch of String is batch: ParallelBatch();
		local Array of String is out: Array();
		ThreadScope:open(body: local Function(ThreadScope is scope){
			out: batch:collect(scope: scope, count: 6, worker: local Function of String(Int is i){
				return 'item_' . i;
			});
		});
		Assert:areEqualInt(6, out:length());
		Assert:areEqualString('item_0', out:get(index: 0));
		Assert:areEqualString('item_3', out:get(index: 3));
		Assert:areEqualString('item_5', out:get(index: 5));
	}

	## Tier 2: Capturing a mutable local class in ThreadScope:spawn must fail at compile time.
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

	## Tier 2: Capturing mutable `self` (`:`) in ThreadScope:spawn must fail at compile time.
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

Class is SharedCounter{
	Int is count: 0;
}

Enum is SharedErrKind{
	BOOM
}
