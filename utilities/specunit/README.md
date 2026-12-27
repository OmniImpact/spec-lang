# SpecUnit

Parallel test runner and unit-test framework for Spec. Compiles each test suite with `bin/spec` across worker threads, executes binaries under a timeout, and renders live progress via `base:cli:cleo`.

## Architecture

- **Framework (`src/SpecUnitTest.spec`, `Assert.spec`, `SpecUnitRunner.spec`, `TestScope.spec`):** Base class, assertions, and scope/group filtering linked into every test suite.
- **Models (`src/model/`):** `WorkItem`, `ReadyRunItem`, `SuiteResult`.
- **Coordinators (`src/coordinator/`):**
  - `TestDiscovery` — recursive directory scan, `#!` banner and `testGroup`/`testScope` extraction, and `(scopeLevel, priorityPosition)` ordering.
  - `SpecTestScheduler` — keeps CPU cores busy compiling upcoming test scopes while running and reporting results in deterministic scope order (`SURFACE` → `STRUCTURE` → `BEHAVIOR` → `STRESS` → `DEEP`).
- **View (`src/view/`):** `SpecTestUi` — Cleo terminal presenter for per-scope progress, worker activity, and wall/CPU/memory summaries.
- **Composition Root (`src/SpecUnit.spec`):** CLI argument parsing, worker pool wiring, compile/execute process orchestration, and CI exit reporting.

## Build & Run

```bash
bin/specbuild utilities/specunit/specunit.json
bin/specunit -t utilities/specunit/tests
bin/specunit -t stdlib/tests/suit --scope behavior -g stdlib:suit
bin/speclint utilities/specunit
```
