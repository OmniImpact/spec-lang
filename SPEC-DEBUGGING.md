# SPEC-DEBUGGING.md — Debugging Spec Programs

Spec ships a pure-Spec debugging toolchain built around DWARF debug info (`--debug`), the core CLI debugger utility **`specdbg`** (`utilities/specdbg/`), the pure-Spec DAP library **`base:tooling:debug`**, the rich-terminal **`cleodbg`** example (`examples/cleodbg/`), and Spec-level GDB/DAP helpers (`support/spec-gdb.py`, `support/spec-dap.py`).

> **Policy**: Although raw `gdb` is available as a fallback, we are actively improving Spec's own debugging toolchain. **Always try `bin/specdbg` (and `base:tooling:debug` / `support/spec-gdb.py`) first when investigating crashes or runtime bugs, and briefly report how well it worked (including any gaps or friction encountered).**

---

## 1. Build Target with Debug Symbols (`--debug`)

Compile the target with `--debug` so full DWARF v5 debug metadata (`!DIBasicType`, class `!DICompositeType` field layouts, `!DILocalVariable` / `llvm.dbg.declare` for `self`, parameters, and locals, and real `[line:col]` `!DILocation` entries) is emitted:

```bash
bin/spec --debug -i path/to/App.spec -s stdlib/src -o /tmp/app_dbg
```

Build `bin/specdbg` once if it is not already present:

```bash
bin/specbuild utilities/specdbg/specdbg.json
```

---

## 2. `bin/specdbg` — Core Pure-Spec CLI & AI Debugger

`utilities/specdbg/` drives `gdb -i dap` (Linux) or `lldb-dap` (macOS/Windows) directly in pure Spec with zero Python. It decodes ELF DWARF `.debug_line` columns natively via `DwarfLineReader`, classifies crashes (null-pointer field offsets, stack-overflow recursion cycles), expands `self` struct fields with Spec types (`<ClassName> at 0x...`, `String`, `Array`, `Map`, `<closure>`, `null`), shows `Source:`, `Local Stacktrace:`, and class-nested `Full Stacktrace:` views, and supports interactive REPL, scripted batch, multi-hit tracepoints, and JSON modes.

### Common Workflows

```bash
# Non-interactive crash triage: structured report with source, args/locals, local + full stacktrace
bin/specdbg --batch --timeout 8000 /tmp/app_dbg [target-args...]

# Non-stopping multi-hit tracepoints for reactive/state bugs (auto-continues between hits)
bin/specdbg --trace path/to/File.spec:42 --hits 5 /tmp/app_dbg [target-args...]
bin/specdbg --trace-fn MyClass_myMethod --when "idx == 0" --hits 5 /tmp/app_dbg

# Scripted batch triage (like `gdb -batch -ex ...`): break on panic/function and inspect frames
bin/specdbg --batch --break-fn spec_panic_bounds \
  -e "bt 20" -e "frame 1" -e "locals" -e "p myVar" \
  /tmp/app_dbg [target-args...]

# Low-level codegen triage (registers, disassembly, memory) without leaving specdbg
bin/specdbg --batch -e "bt 15" -e "regs" -e "disas" -e "mem \$rdi 4" /tmp/app_dbg

# Structured JSON output for agents/tooling (`--json` implies `--batch`)
bin/specdbg --json --break path/to/File.spec:42 -e "p total" /tmp/app_dbg

# Interactive REPL
bin/specdbg --break path/to/File.spec:42 /tmp/app_dbg [target-args...]
```

### CLI Options

| Flag | Description |
|---|---|
| `-b`, `--break <file:line>` | Set a source line breakpoint (repeatable) |
| `--break-fn <symbol>` | Set a function/symbol breakpoint (repeatable, e.g. `spec_panic`, `MyClass_myMethod`) |
| `--when <expr>` | Optional GDB condition attached to `--break` / `--break-fn` / `--trace` breakpoints |
| `--trace <file:line>` | Set a non-stopping source tracepoint (logs hits + args/locals and auto-continues; implies `--batch`) |
| `--trace-fn <symbol>` | Set a non-stopping function tracepoint (logs hits + args/locals and auto-continues; implies `--batch`) |
| `--hits <n>` | Maximum tracepoint/breakpoint hits to record before exiting (default `10` for `--trace`) |
| `-e`, `--ex <cmd>` | Execute a debugger command after stop in `--batch` / `--json` mode (repeatable) |
| `--batch` | Run non-interactively, print structured stop/crash report (or `--ex` results), and exit |
| `--json` | Emit single-line JSON `{app, runningFrom, sourceDir, stop, frames, locals, commands, output}` (implies `--batch`) |
| `--source-dir <dir>` | Override auto-detected project source directory for relative paths |
| `--max-frames <n>` | Maximum stack frames to display in backtrace (default `30`) |
| `--stop-at-entry` | Stop at program entry before running `main` |
| `--timeout <ms>` | Stop wait timeout in milliseconds (default `10000`) |
| `--gdb <path>` | Override DAP adapter binary (`gdb` on Linux, `lldb-dap` on macOS/Windows) |

### Supported Commands (`-e/--ex` and Interactive REPL)

| Command | Action |
|---|---|
| `b <file>:<line>` | Set a source line breakpoint |
| `bf <symbol>` | Set a function/symbol breakpoint |
| `c` / `n` / `s` / `o` | Continue / step over (`next`) / step into (`step`) / step out (`out`) |
| `bt [limit]` | Print class-nested call stack backtrace (default 30 frames) |
| `frame <n>` / `f <n>` | Select stack frame `#n` for `locals`, `p`, `regs`, `disas` |
| `threads` / `t` | List active OS threads (`*` marks active thread) |
| `locals` | Print Spec-formatted locals in the selected frame |
| `p <expr>` | Evaluate an expression in the selected frame |
| `regs` | Print CPU registers for the selected frame |
| `disas [symbol]` | Disassemble current function or `<symbol>` |
| `mem <addr> [words]` | Dump `<words>` (default 4) 64-bit hex words at `<addr>` |
| `raw <cmd>` | Pass a raw command to the adapter in DAP `repl` context |
| `q` | Quit |

---

## 3. Other Spec Debugging Tools

- **`examples/cleodbg`** (`bin/specbuild examples/cleodbg/cleodbg.json`): Rich-terminal `Cleo` CIMV debugger frontend rendering framed Status, Backtrace, Locals, and Output sections over `base:tooling:debug:DapClient`.
- **`base:tooling:debug`** (`tooling/src/base/tooling/debug/`): Reusable pure-Spec DAP library (`DapClient`, `DapTransport`, `DwarfLineReader`, `SpecValueFormatter`, `DapFrame`, `DapVariable`, `DapStopEvent`, `DapThread`, `DapMemoryBlock`, `DapInstruction`) plus the non-blocking CIMV IDE coordinator layer (`IDebugSession`, `DebugSessionCoordinator`, `DebugSessionState`) for GUI/TUI IDEs and custom tooling.
- **`support/spec-gdb.py`**: GDB pretty-printers for `String`/`Array`/`Map`/closures/objects and the `speclocals` command:
  ```bash
  timeout 10 gdb -batch -ex "source support/spec-gdb.py" -ex "run" -ex "bt 20" -ex "speclocals" --args /tmp/app_dbg
  ```
- **`support/spec-dap.py`**: Stdio DAP proxy for external editors/IDEs (`python3 support/spec-dap.py`).

---

## 4. Runtime Panics & IR Inspection

- **Bounds / runtime panics**: `--break-fn spec_panic_bounds` or `--break-fn spec_panic`.
- **Inspect generated LLVM IR / runtime IR when a bug looks like codegen**:
  ```bash
  bin/spec -i path/to/Repro.spec -s stdlib/src --emit-llvm /tmp/repro.ll --emit-runtime /tmp/repro_rt.ll -o /tmp/repro
  ```
- **Minimal reproduction**: isolate suspected compiler/stdlib bugs into a small standalone `.spec` file before changing compiler or stdlib code.

---

## 5. Fallback: Raw `gdb`

If `bin/specdbg` fails to capture a frame, hangs, or lacks a needed feature, fall back to raw `gdb` — and report what failed or was missing in `specdbg` / `DapClient` so it can be improved.
