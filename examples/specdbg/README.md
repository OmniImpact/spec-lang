# SpecDbg

Pure-Spec CLI debugger frontend driving `gdb -i dap` (or `lldb-dap` on macOS/Windows) via `base:tooling:debug:DapClient` with zero Python.

## Highlights

- Supports `--break file:line`, `--batch`, `--stop-at-entry`, and `--gdb <path>`.
- Interactive REPL commands: `b <file>:<line>`, `c`, `n`, `s`, `o`, `bt`, `locals`, `p <expr>`, `help`, `q`.
- Formats Spec runtime values and stack frames natively via `DapClient` and `SpecValueFormatter`.

## Build, Run & Test

```bash
bin/specbuild examples/specdbg/specdbg.json
bin/specdbg --help
bin/specunit --spec=bin/spec --tests=examples/specdbg/tests
```
