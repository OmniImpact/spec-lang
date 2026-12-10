# `base:sys:thread`

Structured, thread-safe concurrency for Spec built on three language-level primitives and isolated anonymous classes:

- `<<T>>` — Deeply read-only reference. Methods and field reads are verified pure at compile time.
- `>>T<<` — Thread-safe FIFO message queue (`push`, `pop`, `take`, `drain`, `close`, `isClosed`, `length`).
- `|Scalar|` — Lock-free atomic scalar cell (`get`, `set`, `add`, `sub`, `cas`).
- `Class of Interface { (Type is field: outerExpr, ...) ... }` — Isolated anonymous class instance that only accepts thread-safe inputs (`<<T>>`, `>>T<<`, `|Scalar|`, or scalars).

## Core Types

- **`ThreadScope`** — Structured concurrency scope (`ThreadScope:open`). Guarantees all spawned tasks and background services are joined before scope exit, cancels active services on exit or failure, and routes unhandled `SpecError`s to `onError:`.
- **`Task` / `Task of R`** — Handle to a spawned task (`await()`, `isDone()`, `isRunning()`, `isFailed()`).
- **`TaskWorker of R`** — Interface for one-shot isolated workers (`run() -> R`).
- **`ServiceWorker` / `ServiceHandle` / `ThreadControl`** — Interface and handles for long-running background services (`run(ThreadControl is ctrl)` with `ctrl:isCancelled()`, `ctrl:sleep(ms:)`, `svc:stop()`, `svc:stopAndJoin()`).
- **`ThreadPool`** — Bounded worker pool with `ThreadPriority` (`LOW`, `NORMAL`, `HIGH`), supporting `forEach`, `forEachIndex`, and `mapIndices`.
- **`ParallelMapper[T, R]`** — Typed data-parallel mapper (`map` with `ItemMapper[T, R]`, `mapFn` with a typed function).
- **`ItemVisitor of T` / `ItemMapper[T, R]` / `QueueHandler of T`** — Worker interfaces for collection visits, maps, and queue consumers.
- **`RowSlice`** — Disjoint horizontal pixel-band handle for parallel rasterization.

## Examples

### Spawning an Isolated Task

```spec
local <<Config>> is cfg: loadConfig();
local >>String<< is logs: ();
local |Int| is hits: 0;

ThreadScope:open(onError: { (SpecError is err) return false; }, body: { (ThreadScope is scope)
	local Task of Int is t: scope:spawn(
		priority: ThreadPriority:HIGH,
		worker: Class of TaskWorker of Int {
			(<<Config>> is cfg: cfg, >>String<< is logs: logs, |Int| is hits: hits)
			replace Function of Int is run(){
				logs:push(item: cfg:label);
				hits:add(delta: 1);
				return cfg:factor * 2;
			}
		}
	);
	local Int is answer: t:await();
});
```

### Long-Running Background Service

```spec
local >>String<< is changes: ();

ThreadScope:open(onError: { (SpecError is err) return false; }, body: { (ThreadScope is scope)
	local ServiceHandle is svc: scope:spawnService(
		priority: ThreadPriority:LOW,
		worker: Class of ServiceWorker { (>>String<< is out: changes)
			replace Function is run(ThreadControl is ctrl){
				while { !ctrl:isCancelled() } {
					out:push(item: 'tick');
					ctrl:sleep(ms: 25);
				}
			}
		}
	);
	local String is first: changes:take(default: '');
	svc:stopAndJoin();
});
```

### Parallel Collection Processing

```spec
local <<Array of String>> is words: Array(['a', 'bb', 'ccc']);
local ThreadPool is pool: (threads: 4, priority: ThreadPriority:NORMAL);

ThreadScope:open(onError: { (SpecError is err) return false; }, body: { (ThreadScope is scope)
	local ParallelMapper[String, Int] is pm: ();
	local Array of Int is lens: pm:map(
		pool: pool,
		scope: scope,
		items: words,
		worker: Class of ItemMapper[String, Int] {
			replace Function of Int is map(Int is index, <<String>> is item){
				return item:length();
			}
		}
	);
});
pool:shutdown();
```
