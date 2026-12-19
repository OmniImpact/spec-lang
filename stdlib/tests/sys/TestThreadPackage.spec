#! specunit: suite
#! Tests for the rebuilt base:sys:thread package (ThreadScope, ThreadPool,
#! ServiceHandle, ThreadControl, ThreadPriority, TaskWorker, ServiceWorker,
#! ItemMapper, ItemVisitor, and <<T>> / >>T<< / |Scalar| integration).

Class of SpecUnitTest is TestThreadPackage{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'sys', [SpinLock, as Thread()]],
		['base', 'sys', 'thread', [Mutex, ThreadScope, ThreadPool, Task, ThreadPriority, TaskWorker, ServiceWorker, ServiceHandle, ThreadControl, ItemMapper, ItemVisitor, RowSlice]],
		['base', 'signal', [Emitter, Collector]],
		['base', 'struct', [Array, Map]],
		['base', 'core', [SpecError, Result]]
	];

	replace [Str] is testGroup: ['stdlib', 'thread'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testScopedTaskWorkerAndPriority(){
		local <<WorkConfig>> is cfg: WorkConfig(label: 'compile', factor: 6);
		local >>String<< is logs: ();
		local |Int| is hits: 0;

		local Int is exitCode: -1;
		ThreadScope:open(onError: local Function of Boolean(SpecError is err){ return false; }, body: { (ThreadScope is scope)
			local Task of Int is t: scope:spawn(
				priority: ThreadPriority:HIGH,
				worker: Class of TaskWorker of Int { (<<WorkConfig>> is config: cfg, >>String<< is out: logs, |Int| is counter: hits)
					replace Function of Int is run(){
						out:push(item: "done:{{config:label}}");
						counter:add(delta: 1);
						return config:factor * 7;
					}
				}
			);
			exitCode: t:await();
		});

		Assert:areEqualInt(42, exitCode);
		Assert:areEqualInt(1, hits:get());
		Assert:areEqualString('done:compile', logs:pop(default: ''));
	}

	Function is testLongRunningServiceAndCancellation(){
		local >>Int<< is ticks: ();
		local |Int| is tickCount: 0;

		ThreadScope:open(onError: local Function of Boolean(SpecError is err){ return false; }, body: { (ThreadScope is scope)
			local ServiceHandle is svc: scope:spawnService(
				priority: ThreadPriority:LOW,
				worker: Class of ServiceWorker { (>>Int<< is out: ticks, |Int| is n: tickCount)
					replace Function is run(ThreadControl is ctrl){
						while { !ctrl:isCancelled() } {
							local Int is next: n:add(delta: 1) + 1;
							out:push(item: next);
							if { next >= 3 } then {
								ctrl:cancel();
							} else {
								ctrl:sleepMs(ms: 5);
							}
						}
					}
				}
			);
			# Wait until at least 3 ticks arrive, then stop cleanly.
			local Int is got: 0;
			while { got < 3 } {
				local Int is v: ticks:take(default: -1);
				if { v > 0 } then { got++; }
			}
			svc:stopAndJoin();
			Assert:isTrue(svc:isCancelled());
			Assert:isFalse(svc:isRunning());
		});

		Assert:isTrue(tickCount:get() >= 3);
	}

	Function is testThreadPoolMapAndForEach(){
		local <<Array of String>> is words: Array(['a', 'bb', 'ccc', 'dddd', 'eeeee', 'ffffff']);
		local ThreadPool is pool: (threads: 3, priority: ThreadPriority:NORMAL);
		local |Int| is visitedLen: 0;

		ThreadScope:open(onError: local Function of Boolean(SpecError is err){ return false; }, body: { (ThreadScope is scope)
			local Array of Int is lens: pool:map(
				scope: scope,
				items: words,
				worker: Class of ItemMapper[String, Int] {
					replace Function of Int is map(Int is index, <<String>> is item){
						return index * 10 + item:length();
					}
				}
			);
			Assert:areEqualInt(6, lens:length());
			Assert:areEqualInt(1, lens:get(index: 0));
			Assert:areEqualInt(12, lens:get(index: 1));
			Assert:areEqualInt(23, lens:get(index: 2));
			Assert:areEqualInt(34, lens:get(index: 3));
			Assert:areEqualInt(45, lens:get(index: 4));
			Assert:areEqualInt(56, lens:get(index: 5));

			pool:forEach(
				scope: scope,
				items: words,
				worker: Class of ItemVisitor of String { (|Int| is acc: visitedLen)
					replace Function is visit(Int is index, <<String>> is item){
						acc:add(delta: item:length());
					}
				}
			);
		});

		Assert:areEqualInt(21, visitedLen:get());
		pool:shutdown();
		Assert:isTrue(pool:isShutdown());
	}

	Function is testErrorBubblingToOnError(){
		local Array of String is caught: Array();
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is err){
				caught:add(item: err:description);
				return true;
			},
			body: { (ThreadScope is scope)
				scope:spawn(worker: Class of TaskWorker of Int {
					replace Function of Int is run(){
						raiseError(error: SpecError(kind: 'boom', description: 'worker_failed'));
						return 0;
					}
				});
			}
		);
		Assert:areEqualInt(1, caught:length());
		Assert:areEqualString('worker_failed', caught:get(index: 0));
	}

	Function is testPoolIndexOpsAndMapFn(){
		local ThreadPool is pool: (threads: 3, priority: ThreadPriority:NORMAL);
		local |Int| is indexSum: 0;
		local <<Array of String>> is words: Array(['one', 'two', 'three', 'four']);

		ThreadScope:open(onError: local Function of Boolean(SpecError is err){ return false; }, body: { (ThreadScope is scope)
			Assert:isTrue(ThreadScope:inScope());
			pool:forEachIndex(scope: scope, count: 6, visit: local Function(Int is i){
				indexSum:add(delta: i);
			});
			local Array of Int is squares: pool:mapIndices(scope: scope, count: 5, mapFn: local Function of Int(Int is i){
				return i * i;
			});
			Assert:areEqualInt(5, squares:length());
			Assert:areEqualInt(0, squares:get(index: 0));
			Assert:areEqualInt(1, squares:get(index: 1));
			Assert:areEqualInt(4, squares:get(index: 2));
			Assert:areEqualInt(9, squares:get(index: 3));
			Assert:areEqualInt(16, squares:get(index: 4));

			local Array of Int is lens: pool:mapFn(
				scope: scope,
				items: words,
				fn: local Function of Int(Int is idx, <<String>> is w){
					return idx + w:length();
				}
			);
			Assert:areEqualInt(4, lens:length());
			Assert:areEqualInt(3, lens:get(index: 0));
			Assert:areEqualInt(4, lens:get(index: 1));
			Assert:areEqualInt(7, lens:get(index: 2));
			Assert:areEqualInt(7, lens:get(index: 3));

			local Task of Int is tTyped: scope:spawnTyped(task: local Function of Int(){
				return 99;
			});
			Assert:areEqualInt(99, tTyped:await());
		});

		Assert:areEqualInt(15, indexSum:get());
		Assert:isFalse(ThreadScope:inScope());
		pool:shutdown();
	}

	Function is testSignalQueueBridgeAndDispatch(){
		local >>String<< is events: ();
		local >>String<< is delivered: ();
		local Emitter is em: ();
		local Collector is col: Class of Collector { (>>String<< is out: delivered)
			replace Function is onSignal(Any is value){
				out:push(item: value as String);
			}
		};
		em:attach(collector: col);

		ThreadScope:open(onError: local Function of Boolean(SpecError is err){ return false; }, body: { (ThreadScope is scope)
			ThreadScope:dispatch(task: local Function(){
				events:push(item: 'alpha');
				events:push(item: 'beta');
				events:close();
			});
		});

		events:drain(action: local Function(String is msg){
			em:notifyCollectors(value: msg);
		});
		Assert:areEqualString('alpha', delivered:pop(default: ''));
		Assert:areEqualString('beta', delivered:pop(default: ''));

		local Array of RowSlice is strips: RowSlice:split(pixelsPtr: 1000, strideW: 16, width: 16, height: 10, chunks: 3);
		Assert:areEqualInt(3, strips:length());
		Assert:areEqualInt(0, strips:get(index: 0):yStart);
		Assert:areEqualInt(4, strips:get(index: 0):yEnd);
		Assert:areEqualInt(10, strips:get(index: 2):yEnd);
	}

	Function is testMutexWithLockAndSpinLock(){
		local Mutex is mtx: ();
		local Int is count: 0;
		mtx:withLock(body: local Function(){
			count: count + 1;
		});
		Assert:areEqualInt(1, count);

		local SpinLock is spin: ();
		spin:withLock(body: local Function(){
			count: count + 2;
		});
		Assert:areEqualInt(3, count);
		Thread:yield();
	}

	Function is testLockedSharedContainersAcrossThreads(){
		local ||Array of String|| is sharedArr: Array();
		local ||[Int]|| is sharedList: [];
		local ||Map[String, Int]|| is sharedMap: Map();

		ThreadScope:open(onError: local Function of Boolean(SpecError is err){ return false; }, body: { (ThreadScope is scope)
			times 4 { (Int is tid)
				scope:spawn(task: local Function(){
					times 25 { (Int is k)
						sharedArr:with(action: local Function(Array of String is a){
							a:add(item: "t{{tid}}_{{k}}");
						});
						sharedList:with(action: local Function([Int] is xs){
							xs:push(item: tid * 100 + k);
						});
					}
					sharedMap:with(action: local Function(Map[String, Int] is m){
						m:set(key: "worker_{{tid}}", value: tid + 1);
					});
				});
			}
		});

		local Int is arrLen: sharedArr:with(action: local Function of Int(Array of String is a){
			return a:length();
		});
		Assert:areEqualInt(100, arrLen);

		local Int is listLen: sharedList:with(action: local Function of Int([Int] is xs){
			return xs:length();
		});
		Assert:areEqualInt(100, listLen);

		local Int is mapSum: sharedMap:with(action: local Function of Int(Map[String, Int] is m){
			return m:get(key: 'worker_0', default: 0)
				+ m:get(key: 'worker_1', default: 0)
				+ m:get(key: 'worker_2', default: 0)
				+ m:get(key: 'worker_3', default: 0);
		});
		Assert:areEqualInt(10, mapSum);

		sharedArr:set(value: Array(['replaced']));
		local String is firstItem: sharedArr:with(action: local Function of String(Array of String is a){
			return a:get(index: 0, default: '');
		});
		Assert:areEqualString('replaced', firstItem);
	}

	Function is testLockedWithReturnTypesMethodRefsAndUnwind(){
		local ||Array of String|| is sharedArr: Array(['alpha', 'beta']);

		## Value returns across Int, String, Boolean, Float, Result, and freshly constructed objects
		local Int is count: sharedArr:with(action: { (Array of String is a) a:length() });
		Assert:areEqualInt(2, count);

		local String is joined: sharedArr:with(action: local Function of String(Array of String is a){
			return "{{a:get(index: 0, default: '')}}-{{a:get(index: 1, default: '')}}";
		});
		Assert:areEqualString('alpha-beta', joined);

		local Boolean is nonEmpty: sharedArr:with(action: local Function of Boolean(Array of String is a){
			return a:length() > 0;
		});
		Assert:isTrue(nonEmpty);

		local Float is half: sharedArr:with(action: local Function of Float(Array of String is a){
			return Float(a:length()) / 2.0;
		});
		Assert:isTrue(half > 0.9 && half < 1.1);

		local Result[Int, String] is res: sharedArr:with(action: local Function of Result[Int, String](Array of String is a){
			return Result:Ok(value: a:length());
		});
		Assert:areEqualInt(2, res:unwrapOr(default: -1));

		local WorkConfig is snap: sharedArr:with(action: local Function of WorkConfig(Array of String is a){
			local Array of String is alias: a;
			return WorkConfig(label: alias:get(index: 0, default: ''), factor: alias:length());
		});
		Assert:areEqualString('alpha', snap:label);
		Assert:areEqualInt(2, snap:factor);

		## Statically resolved method references (held and instance, arbitrary method names)
		sharedArr:with(action: LockOps:appendMarker);
		local LockOps is ops: (prefix: 'item');
		local Int is afterAppend: sharedArr:with(action: ops:countWithPrefix);
		Assert:areEqualInt(3, afterAppend);

		## Nested ||T||:with across two distinct locks
		local ||[Int]|| is nums: [10, 20];
		local Int is combined: sharedArr:with(action: local Function of Int(Array of String is a){
			return nums:with(action: local Function of Int([Int] is xs){
				return a:length() + xs:length();
			});
		});
		Assert:areEqualInt(5, combined);

		## SpecError raised inside ||T||:with must unconditionally release the lock
		local Boolean is caught: false;
		try {
			sharedArr:with(action: local Function of Int(Array of String is a){
				a:add(item: 'before-fail');
				raiseError(error: SpecError(kind: 'LOCK_TEST', description: 'boom inside lock'));
				return 0;
			});
		} guard { (SpecError is err)
			caught: err:description == 'boom inside lock';
		}
		Assert:isTrue(caught);

		## Subsequent with call must succeed without deadlocking
		local Int is afterUnwind: sharedArr:with(action: local Function of Int(Array of String is a){
			return a:length();
		});
		Assert:areEqualInt(4, afterUnwind);

		## Enclosing helper calling value-returning with that unwinds must propagate SpecError
		local Boolean is helperCaught: false;
		try {
			local Int is _ignored: ops:failingRead(shared: sharedArr);
		} guard { (SpecError is err)
			helperCaught: err:description == 'boom from helper';
		}
		Assert:isTrue(helperCaught);
		Assert:areEqualInt(4, sharedArr:with(action: { (Array of String is a) a:length() }));
	}
}

Class is WorkConfig{
	String is label: '';
	Int is factor: 0;
}

Class is LockOps{
	String is prefix: '';

	held Function is appendMarker(Array of String is arr){
		arr:add(item: 'marked');
	}

	Function of Int is countWithPrefix(Array of String is arr){
		if { prefix == '' } then { return 0; }
		return arr:length();
	}

	Function of Int is failingRead(||Array of String|| is shared){
		return shared:with(action: local Function of Int(Array of String is _a){
			raiseError(error: SpecError(kind: 'LOCK_HELPER', description: 'boom from helper'));
			return 0;
		});
	}
}
