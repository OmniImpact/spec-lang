# `base:sys:thread`

Structured, compiler-checked concurrency for Spec built on four language-level thread-safe type primitives and isolated anonymous classes.

## Language-Level Concurrency Primitives

Spec enforces thread safety in the type system without manual wrapper boilerplate:

| Syntax | Meaning | Operations |
|---|---|---|
| `<<T>>` | **Deeply read-only reference** | Field reads and pure methods only (recursively propagates `<<...>>` on nested fields/elements); mutation or impure calls fail to compile. |
| `>>T<<` | **Thread-safe FIFO message queue** | `push(item:)`, `pop(default:)` (non-blocking), `take(default:)` (blocking), `tryPop(action:)` / `tryTake(action:)` (no dummy default), `drain(action:)`, `close()`, `isClosed()`, `isEmpty()`, `length()`. Shorthand init: `local >>String<< is q: ();` or `local >>String<< is q: ('a', 'b');`. Bound method refs: `q:push`, `q:close`. |
| `\|Scalar\|` | **Lock-free atomic scalar cell** | `get()`, `set(value:)`, `add(delta:)`, `sub(delta:)`, `cas(expected:, desired:)`. Allowed for scalars (`Int`, `Float`, `Boolean`, `Byte`, fixed-width ints). |
| `\|\|T\|\|` | **Mutex-guarded shared mutable object** | `with(action:)` (inline unlock on normal return or unwind, value-returning for any `R`, compile-time escape checked for inline closures and statically resolved method references) and `set(value:)`. Allowed for non-scalar objects (`Array`, `[T]`, `Map`, domain classes); backed by `base:sys:Locked`. |
| `Class of Parent { (Type is field: expr, ...) ... }` | **Isolated anonymous class** | Self-contained anonymous class instance. Cannot implicitly capture outer variables; explicit header inputs must be thread-safe (`<<T>>`, `>>T<<`, `\|Scalar\|`, `\|\|T\|\|`, scalars, or `base:sys:thread` handles). Hidden from runtime reflection. |

---

## Core Package Types

- **`ThreadScope`** — Structured concurrency scope (`ThreadScope:open`). Guarantees all spawned tasks and background services are joined before scope exit, cancels active services on exit or failure, and routes unhandled `SpecError`s to `onError:`.
- **`Task` / `Task of R`** — Joinable handle to a spawned task (`await()`, `isDone()`, `isRunning()`, `isFailed()`).
- **`TaskWorker of R`** — Interface for one-shot isolated workers (`run() -> R`).
- **`ServiceWorker` / `ServiceHandle` / `ThreadControl`** — Interface and lifecycle handles for long-running background services (`run(ThreadControl is ctrl)` with `ctrl:isCancelled()`, `ctrl:sleep(ms:)`, `svc:stop()`, `svc:stopAndJoin()`).
- **`ThreadPool`** — Bounded worker pool with `ThreadPriority` (`LOW`, `NORMAL`, `HIGH`), supporting `forEach`, `map`, `mapFn`, `forEachIndex`, and `mapIndices`.
- **`ItemVisitor of T` / `ItemMapper[T, R]` / `QueueHandler of T`** — Worker interfaces for parallel visitors, mappers, and queue consumers.
- **`ThreadPriority`** — Scheduling priority enum (`LOW`, `NORMAL`, `HIGH`).
- **`ThreadError`** — Error kind enum (`POOL_SHUTDOWN`, `TASK_CANCELLED`, `TASK_FAILED`).
- **`Mutex`** — ARC-managed OS mutual exclusion lock (`lock()`, `unlock()`, `withLock(body:)`, `rawHandle()` for condition variables).
- **`RowSlice`** — Disjoint horizontal row-band descriptor (`RowSlice:split`) for lock-free parallel 2D buffer rasterization.

---

## Examples

### 1. Scoped Isolated Task with Priority (`TaskWorker`, `<<T>>`, `>>T<<`, `|Scalar|`)

```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, Task, TaskWorker, ThreadPriority]],
	['base', 'core', SpecError]
];

local <<WorkConfig>> is cfg: WorkConfig(label: 'compile', factor: 6);
local >>String<< is logs: ();
local |Int| is hits: 0;
local Int is answer: 0;

ThreadScope:open(
	onError: local Function of Boolean(SpecError is err){ return false; },
	body: { (ThreadScope is scope)
		local Task of Int is t: scope:spawn(
			priority: ThreadPriority:HIGH,
			worker: Class of TaskWorker of Int {
				(<<WorkConfig>> is cfg: cfg, >>String<< is logs: logs, |Int| is hits: hits)
				replace Function of Int is run(){
					logs:push(item: "running:{{cfg:label}}");
					hits:add(delta: 1);
					return cfg:factor * 7;
				}
			}
		);
		answer: t:await();
	}
);
# answer == 42, hits:get() == 1, logs:pop(default: '') == 'running:compile'
```

### 2. Long-Running Background Service (`ServiceWorker`, `ServiceHandle`, `ThreadControl`)

Background services run until explicitly stopped via `svc:stop()` / `svc:stopAndJoin()`, or automatically cancelled when their enclosing `ThreadScope` exits:

```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, ServiceWorker, ServiceHandle, ThreadControl, ThreadPriority]],
	['base', 'core', SpecError]
];

local >>String<< is changes: ();
local |Int| is ticks: 0;

ThreadScope:open(
	onError: local Function of Boolean(SpecError is err){ return false; },
	body: { (ThreadScope is scope)
		local ServiceHandle is svc: scope:spawnService(
			priority: ThreadPriority:LOW,
			worker: Class of ServiceWorker { (>>String<< is out: changes, |Int| is count: ticks)
				replace Function is run(ThreadControl is ctrl){
					while { !ctrl:isCancelled() } {
						local Int is n: count:add(delta: 1) + 1;
						out:push(item: "tick-{{n}}");
						ctrl:sleep(ms: 25);
					}
				}
			}
		);

		# Wait for the first event, then stop and join cleanly
		local String is first: changes:take(default: '');
		svc:stopAndJoin();
	}
);
```

### 3. Parallel Collection Mapping (`ThreadPool:map` + `ItemMapper`)

`ThreadPool:map` distributes read-only input elements across a bounded `ThreadPool` and returns results in deterministic index order:

```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, ThreadPool, ItemMapper, ThreadPriority]],
	['base', 'struct', Array],
	['base', 'core', SpecError]
];

local <<Array of String>> is words: Array(['alpha', 'beta', 'gamma', 'delta']);
local ThreadPool is pool: (threads: 4, priority: ThreadPriority:NORMAL);

ThreadScope:open(
	onError: local Function of Boolean(SpecError is err){ return false; },
	body: { (ThreadScope is scope)
		local Array of Int is lengths: pool:map(
			scope: scope,
			items: words,
			worker: Class of ItemMapper[String, Int] {
				replace Function of Int is map(Int is index, <<String>> is item){
					return index * 10 + item:length();
				}
			}
		);
	}
);
pool:shutdown();
```

For short one-liners, `ThreadPool:mapFn`, `ThreadPool:forEachIndex`, and `ThreadPool:mapIndices` accept typed functions directly:

```spec
local Array of Int is lengths: pool:mapFn(
	scope: scope,
	items: words,
	fn: local Function of Int(Int is idx, <<String>> is w){ return w:length(); }
);

local Array of Int is squares: pool:mapIndices(
	scope: scope,
	count: 8,
	mapFn: local Function of Int(Int is i){ return i * i; }
);
```

### 4. Parallel Collection Visiting (`ThreadPool:forEach` + `ItemVisitor of T`)

```spec
local <<Array of String>> is words: Array(['a', 'bb', 'ccc', 'dddd']);
local |Int| is totalChars: 0;
local ThreadPool is pool: (threads: 4);

ThreadScope:open(
	onError: local Function of Boolean(SpecError is err){ return false; },
	body: { (ThreadScope is scope)
		pool:forEach(
			scope: scope,
			items: words,
			worker: Class of ItemVisitor of String { (|Int| is acc: totalChars)
				replace Function is visit(Int is index, <<String>> is item){
					acc:add(delta: item:length());
				}
			}
		);
	}
);
pool:shutdown();
# totalChars:get() == 10
```

### 5. Multi-Producer Queue & Barrier (`>>T<<`, `scope:awaitAll`)

```spec
local >>Int<< is q: ();
local Int is sum: 0;

ThreadScope:open(body: local Function(ThreadScope is scope){
	local Array of Task is producers: Array();
	times 4 { (Int is p)
		local Int is pIdx: p;
		producers:add(item: scope:spawn(task: local Function(){
			range 1 26 { (Int is k)
				q:push(item: (pIdx * 100) + k);
			}
		}));
	}

	local >>Array of Task<< is prodQ: (producers);
	scope:spawn(task: local Function(){
		prodQ:tryPop(action: local Function(Array of Task is group){
			scope:awaitAll(group: group);
		});
		q:close();
	});

	while { q:tryTake(action: local Function(Int is v){ sum: sum + v; }) } {}
});
```

### 6. Bridging Background Workers to `base:signal` (`Emitter` / `Collector`)

UI/coordinator threads stay single-threaded and race-free by draining a `>>T<<` queue on their own tick and forwarding events into `base:signal:Emitter`:

```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, ServiceWorker, ThreadControl]],
	['base', 'signal', [Emitter, Collector]],
	['base', 'core', SpecError]
];

local >>String<< is events: ();
local Emitter is em: ();

ThreadScope:open(
	onError: local Function of Boolean(SpecError is err){ return false; },
	body: { (ThreadScope is scope)
		scope:spawn(task: local Function(){
			events:push(item: 'loaded');
			events:push(item: 'ready');
			events:close();
		});
	}
);

# Drain on the coordinator/UI thread and emit into connected collectors
events:drain(action: local Function(String is msg){
	em:notifyCollectors(value: msg);
});
```

### 7. Error Supervision (`onError:` and Automatic Cancellation)

Unhandled `SpecError`s raised inside any worker automatically cancel the enclosing `ThreadScope` and are delivered to `onError:`. Return `true` to handle the error or `false` to re-raise it after scope exit:

```spec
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
```

### 8. Disjoint Parallel Rasterization (`RowSlice`)

```spec
local Array of RowSlice is strips: RowSlice:split(
	pixelsPtr: bufPtr,
	strideW: width,
	width: width,
	height: height,
	chunks: 4
);
ThreadScope:open(body: local Function(ThreadScope is scope){
	times strips:length() { (Int is si)
		local RowSlice is strip: strips:get(index: si);
		scope:spawn(task: local Function(){
			# Each worker writes exclusively to rows [strip:yStart .. strip:yEnd)
			renderRows(ptr: strip:pixelsPtr, y0: strip:yStart, y1: strip:yEnd);
		});
	}
});
```
