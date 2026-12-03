# `base:sys:thread`

Structured concurrency primitives, typed channels, parallel batching, and safe cross-thread wrappers.

## Key Types

- `ThreadScope` — Lexical concurrency scope (`open`, `spawn`, `spawnTyped`, `awaitAll`, `joinAll`, `cancel`).
- `Task` — Handle to a spawned concurrent computation.
- `Channel` — Bounded or unbounded typed message channel (`bounded`, `unbounded`, `send`, `receive`, `tryReceive`).
- `Shared` & `ReadOnly` — Explicit cross-thread sharing wrappers enforced by the compiler.
- `Flow`, `ParallelBatch`, `RowSlice`, `ThreadError`.

## Example

```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', [ThreadScope, Channel]]
];

local Channel of String is ch: Channel:bounded(capacity: 4);
ThreadScope:open(body: local Function(ThreadScope is scope){
	scope:spawn(task: local Function(){
		ch:send(item: 'done');
	});
	local String is msg: ch:receive(default: '');
});
```
