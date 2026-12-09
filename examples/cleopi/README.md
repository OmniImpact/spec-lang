# CleoPi (`examples/cleopi`)

Multi-threaded Monte Carlo π estimator with a live [`base:cleo`](../../stdlib/src/base/cleo/README.md) terminal dashboard showing the unit-circle domain, active worker markers, throughput, and progress.

## Architecture (CIMV)

- **Composition Root ([src/CleoPi.spec](src/CleoPi.spec)):** Parses CLI flags (`cli.json`) and wires `CleoPiCoordinator` + `CleoDashboard`.
- **Model ([src/model/](src/model/)):** `PiStats` (estimation & formatting), `PiTelemetry` (lock-free atomic shared-slot counters), and `DomainGrid` (unit-circle ASCII + worker marker renderer).
- **Interface ([src/coordinator/interfaces/ICleoPiCoordinator.spec](src/coordinator/interfaces/ICleoPiCoordinator.spec)):** Cohesive display/progress contract hoisted into the dashboard view.
- **Coordinator ([src/coordinator/CleoPiCoordinator.spec](src/coordinator/CleoPiCoordinator.spec)):** Manages `ThreadScope` + `Parallel:run` worker execution and snapshot throttling.
- **View ([src/view/CleoDashboard.spec](src/view/CleoDashboard.spec)):** Pure `Cleo` terminal UI with zero domain logic.
- **Constants ([src/util/CleoPiConstants.spec](src/util/CleoPiConstants.spec)):** Centralized defaults, slot offsets, and ANSI palette codes.

## Build & Test

```bash
bin/specbuild examples/cleopi/cleopi.json
bin/specunit -t examples/cleopi/tests
bin/speclint -t examples/cleopi/src -t examples/cleopi/tests
```

## Usage & CLI Options

```bash
cleopi [options]
```

| Flag | Argument | Default | Description |
|---|---|---|---|
| `-t`, `--threads` | `N` | `4` | Worker thread count (clamped to `1..16`) |
| `-p`, `--points` | `N` | `1000000000` | Total Monte Carlo sample points |
| `-r`, `--refresh` | `ms` | `40` | Dashboard refresh interval in milliseconds |
| `-h`, `--help` | — | — | Show CLI usage and options |

### Examples

```bash
# Default run (4 threads, 1B points, 40ms refresh)
bin/cleopi

# Quick run with 8 threads and 50M points
bin/cleopi --threads=8 --points=50000000

# Short flags with faster 16ms UI refresh
bin/cleopi -t 4 -p 100000000 -r 16
```

### Dashboard Sections

1. **Unit Circle Domain:** Live ASCII plot of the `[-1, 1] × [-1, 1]` unit circle (`·`) overlaid with colored worker position markers (`●`).
2. **Workers:** Active (`■`) / idle (`□`) thread indicators and active worker count.
3. **Live Stats:** Current `Pi ≈ X.XXX` estimate, absolute error against `π`, sample/hit counts, elapsed time, and `pts/sec` throughput.
4. **Progress:** Sample completion counter and progress bar.
