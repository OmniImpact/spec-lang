# Package `base:sys:thread`

Structured concurrency, worker pools, background services, and data-parallel helpers built on `<<T>>`, `>>T<<`, `|Scalar|`, and isolated anonymous classes.

## Classes & Interfaces

| Type | Role |
|---|---|
| `ThreadScope` | Structured concurrency scope (`open`, `spawn`, `spawnTyped`, `spawnService`, `cancel`, `isCancelled`, `inScope`, `dispatch`). |
| `Task` / `Task of R` | Joinable handle to a spawned task (`await`, `isDone`, `isRunning`, `isFailed`). |
| `TaskWorker of R` | Interface for one-shot tasks (`run() -> R`). |
| `ServiceWorker` | Interface for long-running background services (`run(ThreadControl is ctrl)`). |
| `ServiceHandle` | Handle for controlling a spawned service (`stop`, `stopAndJoin`, `isRunning`, `isCancelled`). |
| `ThreadControl` | Cancellation & sleep token passed to a `ServiceWorker` (`isCancelled`, `sleep`). |
| `ThreadPool` | Bounded worker pool (`forEach`, `forEachIndex`, `mapIndices`, `threadCount`, `threadPriority`, `shutdown`, `isShutdown`). |
| `ParallelMapper[T, R]` | Typed data-parallel mapper (`map`, `mapFn`). |
| `ItemVisitor of T` | Interface for parallel element visitors (`visit(Int is index, <<T>> is item)`). |
| `ItemMapper[T, R]` | Interface for parallel element mappers (`map(Int is index, <<T>> is item) -> R`). |
| `QueueHandler of T` | Interface for queue consumers (`onItem(T is item)`). |
| `ThreadPriority` | Scheduling priority enum (`LOW: -1`, `NORMAL: 0`, `HIGH: 1`). |
| `ThreadError` | Error kind constants for thread pool and task failures. |
| `RowSlice` | Disjoint horizontal pixel-band handle for parallel rasterizers. |
| `ThreadScopeRegistry` | Internal thread-local active-scope stack backing `ThreadScope:inScope()` and `ThreadScope:dispatch()`. |
