# SpecLint

In-process static linter, auto-fixer, and import auditor for Spec. Imports the compiler front-end (`base:compiler:*`) and lint engine (`base:tooling:lint`) directly without spawning compiler subprocesses.

## Architecture

- **Composition Root (`src/SpecLint.spec`):** CLI argument handling (supports single or multiple positional files/directories, `-i`, `-t`, `--fix`, `--patch`, `-r`, `-a`), delegating analysis to `base:tooling:lint:LintRunner`.
- **View (`src/view/LintReportView.spec`):** Cleo terminal presenter for per-file diagnostics, progress, and lint summaries.
- **Core Rules (`tooling/src/base/tooling/lint/`):** Shared lint rules and workspace-indexed OOP checks (`WorkspaceIndex`).

## Build & Run

```bash
bin/specbuild utilities/speclint/speclint.json
bin/speclint examples
bin/speclint file1.spec file2.spec
bin/speclint --fix -y -t examples/
bin/specunit -t utilities/speclint/tests
```
