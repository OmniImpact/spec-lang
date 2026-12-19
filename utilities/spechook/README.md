# SpecHook (`spechook`)

Pure-Spec Antigravity lifecycle hook handler (`PostToolUse` / `PostInvocation` / `Stop`) that tracks edited `.spec` files per conversation and drives the two-tier `spec-arch-review` workflow.

## Architecture

- **`src/SpecHook.spec`** — Thin CLI entry point reading one Antigravity hook JSON payload from `stdin`, delegating to `ReviewHookProcessor`, and writing the JSON response to `stdout`.
- **`src/ReviewHookProcessor.spec`** — Stateful processor tracking edited `.spec` files per conversation so Tier 1 (`flash_lite`) and Tier 2 (`flash`) review nudges fire cleanly without looping.
- **`src/SpecFileAnalyzer.spec`** — Runs in-process `Lexer`/`Parser`, `base:tooling:lint` (`Linter`), and `AstArchChecker` on modified `.spec` files.
- **`src/AstArchChecker.spec`** — Walks a parsed `ProgramNode` via `Introspection` to flag CIMV violations, god-classes, `Array`-vs-`List` usage, and index-driven `while` loops with exact `file:line:col` coordinates.
- **`src/HookDiagnostic.spec`** & **`src/HookEvent.spec`** — Structured diagnostic model and lifecycle event enum.

## Build & Test

```bash
bin/specbuild utilities/spechook/spechook.json
bin/specunit -t utilities/spechook/tests
```
