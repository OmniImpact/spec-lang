# `cleopi` Symbol Guides

Composition root for the CleoPi parallel Monte Carlo Pi estimator.

<!-- @before cleopi:CleoPi -->
`CleoPi` parses CLI flags via `base:cli:Cli` (`cli.json`), constructs a [CleoPiCoordinator] and [CleoDashboard], and runs the structured-concurrency `ThreadScope` + `Parallel` benchmark loop.
<!-- @after cleopi:CleoPi -->
```bash
bin/specbuild examples/cleopi/cleopi.json
bin/cleopi --threads=4 --points=50000000 --refresh=40
```
<!-- @end -->
