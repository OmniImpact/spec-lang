# `cleopi:view` Symbol Guides

Pure CIMV `Cleo` terminal dashboard for CleoPi.

<!-- @before cleopi:view:CleoDashboard -->
`CleoDashboard` builds four `CleoSection` panels (**Unit Circle Domain**, **Workers**, **Live Stats**, and **Progress**) from `ICleoPiCoordinator` and registers `sync` via `coord:bindOnStateChanged(handler: sync)`.
<!-- @after cleopi:view:CleoDashboard -->
```spec
local CleoDashboard is dashboard: (coord: coord);
coord:run(onStart: dashboard:start, onFinish: dashboard:finish);
```
<!-- @end -->
