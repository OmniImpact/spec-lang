# Spec Developer Utilities

All Spec developer tooling is written in pure Spec and built into `bin/`. The reusable backing APIs live under [`spec/lib/base/tooling/`](../spec/lib/base/tooling/README.md) (`base:tooling:*`), while each directory here provides a thin CLI or GUI frontend.

## Building the Toolchain

```bash
./bootstrap.sh
bin/spec --quiet -i utilities/specbuild/SpecBuild.spec -o bin/specbuild
bin/specbuild utilities/specunit/specunit.json
bin/specbuild utilities/speclint/speclint.json
bin/specbuild utilities/specinit/specinit.json
bin/specbuild utilities/speclsp/speclsp.json
bin/specbuild utilities/spectoolkit/spectoolkit.json
```

---

## Tools Overview

- **`specbuild/`** — Manifest-driven build orchestrator (`<project>.json` or `specbuild.json`). Handles multi-source compilation (`--release`/`--prod`/`--debug`), asset bundling (`SPECBNDL`), `run`, `test`, `lint`, `clean`, platform app bundling (`bundle`, `--bundle`, `--dmg`, `--zip`), and OS desktop installation (`install`).
  ```bash
  bin/specbuild examples/specedit/specedit.json          # build bin/specedit
  bin/specbuild examples/specedit/specedit.json run      # build + run
  bin/specbuild examples/specedit/specedit.json bundle   # build platform bundle
  bin/specbuild examples/specedit/specedit.json install  # build + install desktop app
  bin/specbuild utilities/specunit/specunit.json clean   # clean build artifacts
  ```

- **`specunit/`** — Parallel unit & integration test runner with Cleo TUI output. Discovers `SpecUnitTest` suites, `#! specunit: negative` compile-must-fail fixtures, and `run-fail` cases recursively across `-t` directories. Supports `-s`, `-t`, `-S`/`--source-dirs`, `--root`, `-j`/`--threads`, `--timeout`, `--compile-timeout`, `--llvm`, and `--pretty`.
  ```bash
  bin/specunit -s bin/spec -t spec/tests -t testcompiler
  ```

- **`speclint/`** — Reflection-driven code standards linter checking tab indentation, brace alignment, AST idioms, unused/redundant `:` self-qualifiers, auto-fixes (`-f`/`--fix`, `-y`/`--yes`, `-r`/`--rule`, `-p`/`--patch`), and instance-model audits (`-a`).
  ```bash
  bin/speclint -i examples/specedit/src/SpecEdit.spec
  bin/speclint -t examples -t spec -t testcompiler -t utilities
  bin/speclint -f -y -t examples/specedit/src
  bin/speclint -a -i spec/base/compiler/driver/Driver.spec
  ```

- **`specinit/`** — Project scaffolder creating a new Spec app/library with `specbuild.json`, `src/`, and starter `test/` `SpecUnitTest` suites.
  ```bash
  bin/specinit my_app
  ```

- **`speclsp/`** — Thin stdio CLI wrapper over `base:tooling:lsp` (`SpecLspServer` + `SpecLanguageService`) providing live diagnostics, hover, go-to-definition, and completions for IDEs (used by `jetbrains/`).

- **`spectoolkit/`** — Native Suit GUI developer toolkit providing documentation browsing, live `base:tooling:lint` analysis, and `base:tooling:unit` test running.
  ```bash
  bin/specbuild utilities/spectoolkit/spectoolkit.json
  ```

- **`benchmarks/` & `run_benchmarks.sh`** — Reproducible cross-language benchmark suite (`mc_pi`, `binary_trees`, `word_freq`) with pure-Spec measurement wrapper (`Measure.spec`). See [`README-PERFORMANCE.md`](../README-PERFORMANCE.md).

- **`spec-gdb.py`, `spec-dap.py`, `textmate/`, `install-textmate-syntax.sh`, `spec-kate.xml`, `install-kate-syntax.sh`** — GDB/DAP pretty-printers for `spec --debug` binaries and syntax highlighting definitions for TextMate/JetBrains IDEs and Kate/KWrite.
