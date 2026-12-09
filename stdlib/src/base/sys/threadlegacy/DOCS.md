# `base:sys:thread` Symbol Guides

<!-- @before base:sys:thread:ThreadScope:open -->
Opens a structured concurrency scope; all tasks spawned inside `body` are joined before `open` returns.
<!-- @after base:sys:thread:ThreadScope:open -->
```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, Channel]]
];

local Channel of Int is results: Channel:bounded(capacity: 2);
ThreadScope:open(body: local Function(ThreadScope is scope){
	scope:spawn(task: local Function(){
		results:send(item: 42);
	});
	local Int is answer: results:receive(default: 0);
});
```

<!-- @before base:sys:thread:Channel:tryReceive -->
Non-blocking receive that returns `default` immediately when the channel is empty, ideal for UI-thread polling.
<!-- @end -->

<!-- @before base:sys:thread:Channel:bounded -->
Creates a bounded MPMC `Channel` with fixed `capacity`; `send` blocks when full and `receive` blocks until an item arrives or the channel closes.
<!-- @after base:sys:thread:Channel:bounded -->
```spec
local Channel of String is ch: Channel:bounded(capacity: 4);
ch:send(item: 'job-1');
local String is msg: ch:receive(default: '');
ch:close();
```

<!-- @before base:sys:thread:Shared -->
Wraps mutable state in a lock-protected `Shared of T` container so multiple tasks inside a `ThreadScope` can safely read or mutate it via `with` / `update`.
<!-- @after base:sys:thread:Shared -->
```spec
local Shared of Int is total: Shared(value: 0);
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _e){ return false; },
	body: local Function(ThreadScope is scope){
		scope:spawn(task: local Function(){
			total:update(action: local Function of Int(Int is cur){ return cur + 1; });
		});
	}
);
```

<!-- @before base:sys:thread:ReadOnly -->
Wraps an immutable or main-thread-owned reference in `ReadOnly of T` for safe capture by concurrent `scope:spawn` tasks.
<!-- @after base:sys:thread:ReadOnly -->
```spec
local ReadOnly of String is cfg: ReadOnly(value: 'release');
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _e){ return false; },
	body: local Function(ThreadScope is scope){
		scope:spawn(task: local Function(){
			local String is mode: cfg:get();
		});
	}
);
```

<!-- @before base:sys:thread:Flow:fromArray -->
Creates a cold asynchronous/pull stream `Flow` from an array and composes `map`, `filter`, `take`, and `collect`.
<!-- @after base:sys:thread:Flow:fromArray -->
```spec
Flow:fromArray(items: Array([1, 2, 3, 4, 5]))
	:filter(predicate: local Function of Boolean(Int is n){ return (n % 2) == 1; })
	:map(transform: local Function of Int(Int is n){ return n * 10; })
	:take(count: 2)
	:collect(onItem: local Function(Int is v){
		# Receives 10, then 30
	});
```

<!-- @before base:sys:thread:ParallelBatch:collect -->
Executes `count` worker invocations in parallel across `scope` and returns their ordered results in an `Array`.
<!-- @after base:sys:thread:ParallelBatch:collect -->
```spec
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _e){ return false; },
	body: local Function(ThreadScope is scope){
		local Array of Int is squares: ParallelBatch:collect(
			scope: scope,
			count: 4,
			worker: local Function of Int(Int is idx){ return idx * idx; }
		);
	}
);
```
<!-- @end -->

<!-- @before base:sys:thread:ThreadScope -->
`ThreadScope` is Spec's structured-concurrency boundary. Every concurrent task spawned via `scope:spawn(...)` or `scope:spawnTyped(...)` belongs to a `ThreadScope`, and `ThreadScope:open(...)` guarantees that all child tasks complete (or are cancelled on error) before the scope returns.

Always prefer `ThreadScope:open` over raw OS threads (`base:sys:Thread`): the compiler enforces that raw thread creation is restricted to `base:sys:thread`, and `ThreadScope` automatically coordinates cancellation, error propagation, and `awaitAll` / `joinAll` barriers.
<!-- @after base:sys:thread:ThreadScope -->
```spec
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _err){ return false; },
	body: local Function(ThreadScope is scope){
		local Task of Int is t: scope:spawnTyped(task: local Function of Int(){ return 21 * 2; });
		local Int is answer: t:await();
	}
);
```

<!-- @before base:sys:thread:Task -->
`Task of T` is a handle to an asynchronous unit of work spawned inside a [ThreadScope]. You can poll completion (`isDone()`, `isFailed()`), block for the result (`await()`), or combine multiple tasks with `ThreadScope:awaitAll`.
<!-- @after base:sys:thread:Task -->
```spec
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _e){ return false; },
	body: local Function(ThreadScope is scope){
		local Task of String is job: scope:spawnTyped(task: local Function of String(){ return 'done'; });
		local String is res: job:await();
	}
);
```

<!-- @before base:sys:thread:Channel -->
`Channel of T` is a thread-safe MPMC (multi-producer, multi-consumer) queue for passing messages between tasks inside a [ThreadScope]. Use `Channel:unbounded()` for fire-and-forget work queues, or `Channel:bounded(capacity:)` to apply backpressure when producers outpace consumers.

UI threads should use non-blocking `tryReceive(default:)` during frame ticks, while background worker loops can block on `receive(default:)` until a sentinel or `close()` arrives.
<!-- @after base:sys:thread:Channel -->
```spec
local Channel of String is ch: Channel:bounded(capacity: 8);
ch:send(item: 'hello');
local String is got: ch:tryReceive(default: '');
ch:close();
```

<!-- @before base:sys:thread:Flow -->
`Flow of T` is a cold, composable asynchronous/pull data stream. Nothing executes until a terminal `collect(...)` call runs, allowing you to chain `map`, `filter`, `take`, `onEach`, `buffer`, and `merge` cleanly.

Use `Flow:fromArray(...)` for in-memory pipelines or `Flow:channelFlow(...)` when emitting values from concurrent producers.
<!-- @after base:sys:thread:Flow -->
```spec
Flow:fromArray(items: Array([1, 2, 3, 4]))
	:filter(predicate: local Function of Boolean(Int is x){ return x > 1; })
	:map(transform: local Function of Int(Int is x){ return x * 2; })
	:collect(onItem: local Function(Int is out){
		# Receives 4, 6, 8
	});
```

<!-- @before base:sys:thread:ParallelBatch -->
`ParallelBatch` runs `count` independent indexed worker invocations in parallel across a [ThreadScope] and collects their results into a pre-sized `Array` in deterministic index order.

Use `ParallelBatch:collect` whenever you have data-parallel work (like image rows or batch parsing) and need deterministic output order regardless of thread scheduling.
<!-- @after base:sys:thread:ParallelBatch -->
```spec
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _e){ return false; },
	body: local Function(ThreadScope is scope){
		local Array of Int is vals: ParallelBatch:collect(
			scope: scope,
			count: 4,
			worker: local Function of Int(Int is i){ return i + 10; }
		);
	}
);
```

<!-- @before base:sys:thread:RowSlice -->
`RowSlice` partitions a 2D pixel buffer (`width` × `height`, `strideW`) into contiguous horizontal row bands (`[yStart, yEnd)`) via `RowSlice:split(...)` for lock-free parallel rendering with [ParallelBatch].
<!-- @after base:sys:thread:RowSlice -->
```spec
local Array of RowSlice is slices: RowSlice:split(
	pixelsPtr: bufAddr,
	strideW: 800,
	width: 800,
	height: 600,
	chunks: 4
);
```

<!-- @before base:sys:thread:ThreadScopeRegistry -->
`ThreadScopeRegistry` maintains the thread-local stack of active [ThreadScope] addresses so nested scopes and `ThreadScope:inScope()` / `ThreadScope:dispatch(...)` resolve the enclosing scope on any OS thread.
<!-- @after base:sys:thread:ThreadScopeRegistry -->
```spec
local Boolean is active: ThreadScope:inScope();
```
<!-- @end -->
