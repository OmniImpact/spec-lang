# `cleopi:coordinator` Symbol Guides

Coordinator layer owning benchmark configuration, parallel worker execution, and formatted telemetry snapshots.

<!-- @before cleopi:coordinator:CleoPiCoordinator:run -->
Opens a `ThreadScope`, invokes `onStart` to launch the `Cleo` render loop, fans out Monte Carlo sampling across `threads` via `Parallel:run`, syncs the final snapshot, and invokes `onFinish`.
<!-- @after cleopi:coordinator:CleoPiCoordinator:run -->
```spec
local CleoPiCoordinator is coord: (threads: 4, points: 10_000_000, refreshMs: 40);
local CleoDashboard is dashboard: (coord: coord);
coord:run(onStart: dashboard:start, onFinish: dashboard:finish);
```
<!-- @end -->

<!-- @before cleopi:coordinator:CleoPiCoordinator:syncSnapshot -->
Publishes a new `(samples, hits, timestampMs)` snapshot and triggers the registered `onStateChanged` view callback.
<!-- @after cleopi:coordinator:CleoPiCoordinator:syncSnapshot -->
```spec
coord:syncSnapshot(samples: 250_000, hits: 196_350, timestampMs: coord:startedAtMs + 100);
```
<!-- @end -->
