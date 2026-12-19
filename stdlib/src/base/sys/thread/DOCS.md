# Package `base:sys:thread`

Structured concurrency, worker pools, background services, mutexes, and data-parallel helpers built on Spec's language-level `<<T>>`, `>>T<<`, `|Scalar|`, `||T||`, and isolated anonymous classes.

> Direct OS thread creation (`base:sys:Thread:threadSpawn` / `threadJoin`) is restricted by the compiler to `base:sys:thread`, and raw OS mutex handle management (`base:sys:Thread:mutexCreate` / `mutexDestroy` / `mutexLock` / `mutexUnlock`) is restricted to `base:sys`. User and library code runs concurrent work inside `ThreadScope:open` and uses `||T||` or `Mutex` for mutual exclusion.

## Types Overview

| Type | Kind | Role |
|---|---|---|
| [`ThreadScope`](ThreadScope.spec) | `Class` | Structured concurrency scope (`open`, `spawn`, `spawnTyped`, `spawnService`, `cancel`, `isCancelled`, `awaitAll`, `inScope`, `dispatch`). |
| [`Task of T`](Task.spec) | `Class` | Joinable handle to a spawned task (`await`, `isDone`, `isFailed`, `getError`, `getErrorAddr`). |
| [`TaskWorker of R`](TaskWorker.spec) | `Interface` | One-shot isolated worker interface (`run() -> R`). |
| [`ServiceWorker`](ServiceWorker.spec) | `Interface` | Long-running background service interface (`run(ThreadControl is ctrl)`). |
| [`ServiceHandle`](ServiceHandle.spec) | `Class` | Lifecycle handle for a spawned service (`stop`, `stopAndJoin`, `isRunning`, `isCancelled`). |
| [`ThreadControl`](ThreadControl.spec) | `Class` | Cooperative cancellation and sleep token passed to `ServiceWorker:run` (`isCancelled`, `sleep(ms:)`). |
| [`ThreadPool`](ThreadPool.spec) | `Class` | Bounded worker pool (`forEach`, `map`, `mapFn`, `forEachIndex`, `mapIndices`, `threadCount`, `threadPriority`, `shutdown`, `isShutdown`). |
| [`ItemVisitor of T`](ItemVisitor.spec) | `Interface` | Element visitor interface for `ThreadPool:forEach` (`visit(Int is index, <<T>> is item)`). |
| [`ItemMapper[T, R]`](ItemMapper.spec) | `Interface` | Element mapper interface for `ThreadPool:map` (`map(Int is index, <<T>> is item) -> R`). |
| [`QueueHandler of T`](QueueHandler.spec) | `Interface` | Queue item consumer interface (`onItem(T is item)`). |
| [`ThreadPriority`](ThreadPriority.spec) | `Enum of Int` | Scheduling priority (`LOW: -1`, `NORMAL: 0`, `HIGH: 1`). |
| [`ThreadError`](ThreadError.spec) | `Enum` | Standard error kinds (`POOL_SHUTDOWN`, `TASK_CANCELLED`, `TASK_FAILED`). |
| [`Mutex`](Mutex.spec) | `Class` | ARC-managed OS mutual exclusion lock (`lock`, `unlock`, `withLock(body:)`, `rawHandle`). |
| [`RowSlice`](RowSlice.spec) | `Class` | Disjoint horizontal pixel-band descriptor (`RowSlice:split`) for lock-free parallel rasterizers. |
| [`ThreadScopeRegistry`](ThreadScopeRegistry.spec) | `Class` | Internal thread-local active-scope stack backing `ThreadScope:inScope()` and `ThreadScope:dispatch()`. |

---

## Class & Interface Reference

### `ThreadScope`

Structured concurrency boundary. Cannot be constructed directly, stored in a class field, or returned from a function (enforced at compile time).

- **`held ThreadScope:open(Function is body, Function is onError: ...)`** — Opens a scope, passes `ThreadScope` into `body`, cancels any still-running services on exit, joins all spawned tasks and services, and delivers any unhandled `SpecError`s to `onError` (re-raising if `onError` returns `false`).
- **`scope:spawn(TaskWorker of R is worker, ThreadPriority is priority: ThreadPriority:NORMAL) -> Task of R`** — Spawns an isolated `TaskWorker of R` on a worker thread.
- **`scope:spawnTyped(Function of R is task, ThreadPriority is priority: ThreadPriority:NORMAL) -> Task of R`** — Convenience overload spawning a typed `Function of R`.
- **`scope:spawn(Function is task, ThreadPriority is priority: ThreadPriority:NORMAL) -> Task`** — Convenience overload spawning a void `Function`.
- **`scope:spawnService(ServiceWorker is worker, ThreadPriority is priority: ThreadPriority:NORMAL) -> ServiceHandle`** — Spawns a long-running background service that receives a `ThreadControl` token and is automatically cancelled and joined when the scope exits.
- **`scope:cancel()` / `scope:isCancelled() -> Boolean`** — Cooperatively cancels the scope and all active services.
- **`scope:awaitAll()`** — Joins all tasks currently registered in the scope.
- **`scope:awaitAll(Array of Task is group, Function is then: ...)`** — Waits for a subset of tasks in `group`, merging and raising any failures immediately, or invokes `then` once all succeed.
- **`held ThreadScope:inScope() -> Boolean`** — Returns `true` when the calling thread is inside a `ThreadScope:open` block.
- **`held ThreadScope:dispatch(Function is task)`** — Spawns `task` on the enclosing `ThreadScope` if inside one, or runs it inside a temporary `ThreadScope:open` otherwise.

### `Task of T`

- **`await() -> T`** — Blocks until the task completes, joins the underlying OS thread once, and returns `T` (or re-raises the task's captured `SpecError`). Safe to call repeatedly.
- **`isDone() -> Boolean`** — `true` once the task has finished (normally or with an error).
- **`isFailed() -> Boolean`** — `true` if the task terminated with an unhandled error.
- **`getError() -> Any` / `getErrorAddr() -> Int`** — Accesses any captured error from a failed task.

### `ThreadPool`

- **`ThreadPool(Int is threads: 4, ThreadPriority is priority: ThreadPriority:NORMAL)`** — Creates a bounded pool configuration.
- **`forEach(ThreadScope is scope, <<Array of T>> is items, ItemVisitor of T is worker)`** — Visits every element of `items` in parallel using at most `threadCount()` workers.
- **`map(ThreadScope is scope, <<Array of T>> is items, ItemMapper[T, R] is worker) -> Array of R`** — Maps every element of `items` in parallel using `worker`, returning results in index order.
- **`mapFn(ThreadScope is scope, <<Array of T>> is items, Function of R(Int, <<T>>) is fn) -> Array of R`** — Typed function overload of `map`.
- **`forEachIndex(ThreadScope is scope, Int is count, Function(Int) is visit)`** — Visits indices `0 .. count - 1` in parallel.
- **`mapIndices(ThreadScope is scope, Int is count, Function of R(Int) is mapFn) -> Array of R`** — Maps indices `0 .. count - 1` in parallel, returning results in index order.
- **`threadCount() -> Int` / `threadPriority() -> ThreadPriority`** — Queries pool settings.
- **`shutdown()` / `isShutdown() -> Boolean`** — Marks the pool shut down; subsequent dispatches raise `ThreadError:POOL_SHUTDOWN`.

### `ServiceHandle` & `ThreadControl`

- **`ServiceHandle:stop()`** — Signals the service's `ThreadControl` to cancel without blocking.
- **`ServiceHandle:stopAndJoin()`** — Signals cancellation and waits for the service thread to exit cleanly.
- **`ServiceHandle:isRunning() -> Boolean` / `isCancelled() -> Boolean`** — Queries service lifecycle state.
- **`ThreadControl:isCancelled() -> Boolean`** — Lock-free atomic check polled by `ServiceWorker:run`.
- **`ThreadControl:sleep(Int is ms)`** — Interruptible sleep that wakes early if cancellation is requested.

### `Mutex`

ARC-managed non-reentrant OS mutex; automatically destroys its native handle on teardown.

- **`lock()` / `unlock()`** — Acquires and releases the OS mutex.
- **`withLock(Function is body)`** — Acquires the mutex, registers unlock via `Defer:push`, and runs `body()` (guaranteed release on normal return or error unwind).
- **`rawHandle() -> Int`** — Returns the native handle for `Thread:condWait` integration.

### `RowSlice`

- **`held RowSlice:split(Int is pixelsPtr, Int is strideW, Int is width, Int is height, Int is chunks) -> Array of RowSlice`** — Partitions rows `[0 .. height)` into contiguous non-overlapping strips (`yStart`, `yEnd`, `pixelsPtr`, `strideW`, `width`, `height`).

See [README.md](README.md) for complete usage examples.
