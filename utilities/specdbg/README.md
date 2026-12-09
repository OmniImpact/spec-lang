# SpecDbg (`utilities/specdbg`)

Pure-Spec CLI debugger utility driving `gdb -i dap` (Linux) or `lldb-dap` (macOS/Windows) via `base:tooling:debug:DapClient` with zero Python. Designed for both human terminal debugging and non-interactive AI/agent crash triage.

## Build

```bash
bin/specbuild utilities/specdbg/specdbg.json
```

## Usage

```bash
# Non-interactive crash backtrace + source + args/locals (forwards target args)
bin/specdbg --batch ./bin/specedit README.md

# Non-stopping multi-hit tracepoints (logs each hit + args/locals and auto-continues)
bin/specdbg --trace path/to/File.spec:42 --hits 5 /tmp/app_dbg
bin/specdbg --trace-fn MyClass_myMethod --when "idx == 0" --hits 5 /tmp/app_dbg

# Scripted batch commands (like gdb -batch -ex ...)
bin/specdbg --batch --break-fn spec_panic -e "bt 20" -e "frame 1" -e "locals" -e "regs" /tmp/app_dbg

# Structured JSON output for tooling/agents
bin/specdbg --json --break path/to/File.spec:15 -e "p total" /tmp/app_dbg

# Interactive REPL
bin/specdbg --break path/to/File.spec:15 /tmp/app_dbg
```

## Commands (`-e/--ex` and REPL)

- `b <file>:<line>` — set a source line breakpoint
- `bf <symbol>` — set a function/symbol breakpoint
- `c` / `n` / `s` / `o` — continue, next (step over), step (step into), out (step out)
- `bt [limit]` — print class-nested call stack backtrace
- `frame <n>` / `f <n>` — select frame `#n` for `locals`, `p`, `regs`, `disas`
- `threads` / `t` — list active OS threads
- `locals` — print Spec-formatted locals (hiding `_`-prefixed compiler internals)
- `p <expr>` — evaluate an expression in the selected frame
- `regs` — print CPU registers for the selected frame
- `disas [symbol]` — disassemble current function or symbol
- `mem <addr> [words]` — dump 64-bit hex memory words at `<addr>`
- `raw <cmd>` — pass a raw debugger command to the DAP adapter
- `q` — quit
