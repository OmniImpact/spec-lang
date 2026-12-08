# CleoPi

Multi-threaded Monte Carlo π estimator with a live [`base:cleo`](../../stdlib/src/base/cleo/README.md) terminal dashboard showing the unit-circle domain, active worker markers, throughput, and progress.

## Highlights

- `base:sys:Parallel` + `ThreadScope` structured concurrency with atomic shared-slot telemetry (`PiTelemetry`).
- Clean MVVM: `PiStats`/`PiTelemetry` → `CleoPiViewModel` → `CleoDashboard`/`DomainGrid` → `CleoPi`.

## Build, Run & Test

```bash
bin/specbuild examples/cleopi/cleopi.json
bin/cleopi --threads=4 --points=50000000
bin/specunit --spec=bin/spec --tests=examples/cleopi/tests
```
