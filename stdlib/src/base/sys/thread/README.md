# `base:sys:thread`

Structured concurrency, typed channels, reactive streams, and safe shared-state wrappers for multi-threaded Spec programs.

## Core Model

Spec enforces **structured concurrency**: raw OS thread creation (`base:sys:Thread`) is compiler-restricted to this package, so application code spawns tasks inside [ThreadScope](ThreadScope.spec)`::open(...)`. When the scope exits, all child tasks are guaranteed to have finished or cancelled.

- **Tasks & Scopes**: [ThreadScope](ThreadScope.spec), [Task](Task.spec), [ThreadScopeRegistry](ThreadScopeRegistry.spec).
- **Safe Sharing**: [ReadOnly](ReadOnly.spec) (share immutable/UI-owned references into tasks) and [Shared](Shared.spec) (lock-protected mutable state with `with` / `update`).
- **Message Passing & Streams**: [Channel](Channel.spec) (`unbounded` / `bounded` MPMC queues) and [Flow](Flow.spec) (`fromArray`, `channelFlow`, `map`, `filter`, `take`, `merge`, `collect`).
- **Data Parallelism**: [ParallelBatch](ParallelBatch.spec) (`collect` in deterministic index order) and [RowSlice](RowSlice.spec) (pixel buffer row partitioning).

## Examples

### Spawning Tasks & Communicating via `Channel`

```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, Task, Channel]]
];

local Channel of String is ch: Channel:bounded(capacity: 4);
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _err){ return false; },
	body: local Function(ThreadScope is scope){
		local Task of Void is producer: scope:spawn(task: local Function(){
			ch:send(item: 'ready');
		});
		local String is msg: ch:receive(default: '');
		producer:await();
	}
);
ch:close();
```

### Deterministic Parallel Work with `ParallelBatch`

```spec
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _e){ return false; },
	body: local Function(ThreadScope is scope){
		local Array of Int is out: ParallelBatch:collect(
			scope: scope,
			count: 4,
			worker: local Function of Int(Int is idx){ return idx * 10; }
		);
	}
);
```
