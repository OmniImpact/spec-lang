# Spec Developer Utilities

All Spec developer tooling is written in pure Spec and built into `bin/`.

## Building the Toolchain

```bash
./bootstrap.sh
bin/spec --quiet -i utilities/specbuild/SpecBuild.spec -o bin/specbuild
bin/specbuild utilities/specunit/specunit.json
bin/specbuild utilities/speclint/speclint.json
bin/specbuild utilities/specinit/specinit.json
bin/specbuild utilities/speclsp/speclsp.json
```

---

## Tools Overview

- **`specbuild/`** — Manifest-driven build orchestrator (`specbuild.json`). Handles multi-source compilation, asset bundling (`SPECBNDL`), and OS desktop installation (`install` target on Linux/macOS/Windows).
  ```bash
  bin/specbuild examples/specedit/specedit.json          # build bin/specedit
  bin/specbuild examples/specedit/specedit.json install  # build + install desktop app
  bin/specbuild utilities/specunit/specunit.json clean   # clean build artifacts
  ```

- **`specunit/`** — Parallel unit & integration test runner with Cleo TUI output. Discovers `SpecUnitTest` suites, `#! specunit: negative` compile-must-fail fixtures, and `run-fail` cases recursively across `-t` directories.
  ```bash
  bin/specunit -s bin/spec -t test -t testcompiler
  ```

- **`speclint/`** — Reflection-driven code standards linter checking tab indentation, brace alignment, AST idioms, unused/redundant `:` self-qualifiers, and instance-model audits (`-a`).
  ```bash
  bin/speclint -i examples/specedit/src/SpecEdit.spec
  bin/speclint -t examples -t test -t testcompiler -t spec -t utilities
  bin/speclint -a -i spec/base/compiler/driver/Driver.spec
  ```

- **`specinit/`** — Project scaffolder creating a new Spec app/library with `specbuild.json`, `src/`, and starter `test/` `SpecUnitTest` suites.
  ```bash
  bin/specinit my_app
  ```

- **`speclsp/`** — JSON-RPC 2.0 Language Server Protocol implementation providing live diagnostics, hover, go-to-definition, and completions for IDEs (used by `jetbrains/`).

- **`benchmarks/` & `run_benchmarks.sh`** — Reproducible cross-language benchmark suite (`mc_pi`, `binary_trees`, `word_freq`) with pure-Spec measurement wrapper (`Measure.spec`). See [`README-PERFORMANCE.md`](../README-PERFORMANCE.md).

- **`spec-gdb.py`, `spec-dap.py`, `textmate/`, `spec-kate.xml`, `install-kate-syntax.sh`** — GDB/DAP pretty-printers for `spec --debug` binaries and syntax highlighting definitions for Kate/KWrite and TextMate/JetBrains IDEs.
