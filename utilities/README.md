# Spec Developer Utilities

All Spec developer tooling is written in pure Spec and built into `bin/`. The reusable backing APIs live under [`tooling/`](../tooling/README.md) (`base:tooling:*`), while each directory here provides a thin CLI or GUI frontend.

## Building the Toolchain

```bash
./bootstrap.sh
bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s tooling/src -o bin/specbuild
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
  bin/specunit -s bin/spec -t compiler/tests -t stdlib/tests -t utilities
  ```

- **`speclint/`** — Reflection-driven code standards linter checking tab indentation, brace alignment, AST idioms, unused/redundant `:` self-qualifiers, auto-fixes (`-f`/`--fix`, `-y`/`--yes`, `-r`/`--rule`, `-p`/`--patch`), and instance-model audits (`-a`).
  ```bash
  bin/speclint -i examples/specedit/src/SpecEdit.spec
  bin/speclint -t compiler -t stdlib -t tooling -t utilities -t examples
  bin/speclint -f -y -t examples/specedit/src
  bin/speclint -a -i compiler/src/base/compiler/driver/Driver.spec
  ```

- **`specinit/`** — Project scaffolder creating a new Spec app/library with `specbuild.json`, `src/`, and starter `test/` `SpecUnitTest` suites.
  ```bash
  bin/specinit my_app
  ```

- **`speclsp/`** — Thin stdio CLI wrapper over `base:tooling:lsp` (`SpecLspServer` + `SpecLanguageService`) providing live diagnostics, hover, go-to-definition, and completions for IDEs (used by `support/jetbrains/`).

- **`spectoolkit/`** — Native Suit GUI developer toolkit providing documentation browsing, live `base:tooling:lint` analysis, and `base:tooling:unit` test running.
  ```bash
  bin/specbuild utilities/spectoolkit/spectoolkit.json
  ```

For non-Spec editor/IDE plugins, syntax highlighters, GDB/DAP scripts, and cross-language benchmarks, see [`support/`](../support/).
