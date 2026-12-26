# Spec Developer Utilities

All Spec developer tooling is written in pure Spec and built into `bin/`. The reusable backing APIs live under [`tooling/`](../tooling/README.md) (`base:tooling:*`), while each directory here provides a thin CLI or GUI frontend.

## Building & Installing the Toolchain

One-step bootstrap and local install (recommended for standalone development):
```bash
./bootstrap.sh install
```

Or build individual utilities inside the repository:
```bash
./bootstrap.sh
bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s tooling/src -o bin/specbuild
bin/specbuild utilities/specbind/specbind.json
bin/specbuild utilities/specunit/specunit.json
bin/specbuild utilities/speclint/speclint.json
bin/specbuild utilities/specinit/specinit.json
bin/specbuild utilities/speclsp/speclsp.json
bin/specbuild utilities/specdbg/specdbg.json
bin/specbuild utilities/spechook/spechook.json
bin/specbuild utilities/spectoolkit/spectoolkit.json
bin/specbuild utilities/specifide/specifide.json
```

---

## Tools Overview

- **`specbuild/`** — Manifest-driven build orchestrator (`<project>.json` or `specbuild.json`). Handles multi-source compilation (`--release`/`--prod`/`--debug`), asset bundling (`SPECBNDL`), `run`, `clean`, platform app bundling (`bundle`, `--bundle`, `--dmg`, `--zip`), distributable GUI installers (`--installer`), and OS desktop installation (`install`).
  ```bash
  bin/specbuild examples/specedit/specedit.json          # build bin/specedit
  bin/specbuild examples/specedit/specedit.json run      # build + run
  bin/specbuild examples/specedit/specedit.json bundle   # build platform bundle
  bin/specbuild examples/specedit/specedit.json install  # build + install desktop app
  bin/specbuild utilities/specbind/specbind.json
bin/specbuild utilities/specunit/specunit.json clean   # clean build artifacts
  ```

- **`specbind/`** — Template-filling C header layout and symbol extractor (`bindings.json` + `.spec.tpl` → host-accurate `.spec` ABI files; supports `--stub` for skipped optional libs like `SPEC_SKIP_LIBS=ffmpeg`).

- **`specunit/`** — Parallel unit & integration test runner with Cleo TUI output. Pipelines compilation continuously across scopes (`SURFACE` -> `STRUCTURE` -> `BEHAVIOR` -> `STRESS` -> `DEEP`) so cores stay busy between scope boundaries while gating execution and reporting in strict scope order. Supports `-s`, `-t`, `-S`/`--source-dirs`, `--root`, `-j`/`--threads`, `--scope`, `-g`/`--group`, `--timeout`, `--compile-timeout`, `--llvm`, and `--pretty`.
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

- **`specinstall-helper/`** — Minimal headless CLI worker over `base:tooling:install` executed elevated for System-scope installs/uninstalls, streaming live JSONL progress over `base:sys:IpcChannel`.

- **`specinstaller/`** — Self-contained CIMV Suit GUI installer and standalone extractor bundled by `specbuild --installer` (`<output>-installer`, `<output>-installer.exe`, or `<output>-installer.app` on macOS). Shows icon, description, version/build-date comparison, User/System scope, optional custom install dir (Linux/Windows), running-app close prompt, live progress, and `Extract Standalone` via `base:wardrobe:file:FileBrowserView`.

- **`specinit/`**: Project scaffolder and toolchain installer (`install`) creating CLI (`--app`), CIMV Suit GUI (`--gui` with app icon and `Panel`), or library (`--lib`) projects with `<name>.json`, `cli.json` boilerplate, `src/`, starter `tests/` `SpecUnitTest` suites, and optional `--agentic` reference docs/skills/hooks.
  ```bash
  bin/specinit my_app
  bin/specinit --gui my_gui
  bin/specinit --lib my_lib
  bin/specinit install
  ```

- **`speclsp/`** — Thin stdio CLI wrapper over `base:tooling:lsp` (`SpecLspServer` + `SpecLanguageService`) providing live diagnostics, hover, go-to-definition, and completions for IDEs (used by `support/jetbrains/`).

- **`specdbg/`** — Pure-Spec DAP CLI debugger driving `gdb -i dap` / `lldb-dap` via `base:tooling:debug:DapClient` with interactive REPL, `--batch` crash/breakpoint triage, `--trace` hit loops, and `--json` output.

- **`spechook/`** — Pure-Spec Antigravity lifecycle hook handler (`PostToolUse` / `PostInvocation` / `Stop`) tracking edited `.spec` files and driving the two-tier `spec-arch-review` workflow (with `.agents/hooks/spec_review_nudge.sh` as shell fallback).

- **`spectoolkit/`** — Native Suit GUI developer toolkit (CIMV) providing documentation browsing, live `base:tooling:lint` analysis, and `base:tooling:unit` test running.
  ```bash
  bin/specbuild utilities/spectoolkit/spectoolkit.json
  ```

- **`specifide/`** — Native Suit GUI IDE (CIMV) with project explorer, tabbed code editor, syntax highlighting, background parser/PTY terminals, integrated `speclint` (rule/file filtering + before/after auto-fix diff preview), `specunit` runner (tinted `Accordion` results + suite docstrings), and cached/ranked docs browser (`.specifide-docs.idx`).
  ```bash
  bin/specbuild utilities/specifide/specifide.json
  ```

For non-Spec editor/IDE plugins, syntax highlighters, GDB/DAP scripts, and cross-language benchmarks, see [`support/`](../support/).
