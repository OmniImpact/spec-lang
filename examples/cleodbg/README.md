# CleoDbg (`examples/cleodbg`)

Rich-terminal CIMV debugger frontend built on `base:cleo` and `base:tooling:debug:DapClient`.

For plain/scriptable CLI and AI crash triage (`--ex`, `--json`, `--trace`, `regs`, `disas`, `mem`), use the core utility [`utilities/specdbg`](../../utilities/specdbg/) (`bin/specdbg`).

## Architecture (CIMV)

- **Composition Root ([src/CleoDbg.spec](src/CleoDbg.spec)):** Parses CLI flags (`cli.json`) and wires `CleoDbgCoordinator` + `CleoDbgView`.
- **Interface ([src/coordinator/interfaces/ICleoDbgCoordinator.spec](src/coordinator/interfaces/ICleoDbgCoordinator.spec)):** Cohesive snapshot & command contract hoisted into the view.
- **Coordinator ([src/coordinator/CleoDbgCoordinator.spec](src/coordinator/CleoDbgCoordinator.spec)):** Drives `DapClient` (`gdb -i dap` / `lldb-dap`), formats backtrace/locals/output lines, and dispatches REPL commands.
- **View ([src/view/CleoDbgView.spec](src/view/CleoDbgView.spec)):** Pure `Cleo` terminal renderer and console prompt/output boundary.
- **Constants ([src/util/CleoDbgConstants.spec](src/util/CleoDbgConstants.spec)):** Centralized timeouts, frame limits, ANSI colors, and placeholders.

## Build & Test

```bash
bin/specbuild examples/cleodbg/cleodbg.json
bin/specunit -t examples/cleodbg/tests
bin/speclint -t examples/cleodbg/src -t examples/cleodbg/tests
```

## Usage & CLI Options

```bash
cleodbg [options] <binary> [target-args...]
```

| Flag | Argument | Description |
|---|---|---|
| `-b`, `--break` | `file:line` | Set a source line breakpoint (repeatable) |
| `--break-fn` | `symbol` | Set a function/symbol breakpoint (repeatable) |
| `--batch` | — | Render the initial Cleo crash/breakpoint snapshot once and exit |
| `--stop-at-entry` | — | Pause at program entry before running `main` |
| `--timeout` | `ms` | Stop-wait timeout in milliseconds (default `10000`) |
| `--gdb` | `path` | Override the DAP adapter binary (`gdb` / `lldb-dap`) |
| `-h`, `--help` | — | Show CLI usage and options |

### Examples

```bash
# 1. Compile your Spec program with DWARF v5 debug info
bin/spec --debug -i path/to/App.spec -s stdlib/src -o /tmp/app_dbg

# 2. Render a one-shot crash or breakpoint snapshot and exit
bin/cleodbg --batch --break path/to/App.spec:15 /tmp/app_dbg

# 3. Start an interactive debugging session at a function breakpoint with target args
bin/cleodbg --break-fn App_run /tmp/app_dbg --input data.json

# 4. Stop immediately at entry
bin/cleodbg --stop-at-entry /tmp/app_dbg
```

### Interactive REPL Commands

When `--batch` is not set, `cleodbg>` accepts:

| Command | Action |
|---|---|
| `c` | Continue execution until next stop or exit |
| `n` | Step over (`next`) |
| `s` | Step into (`stepIn`) |
| `o` | Step out (`stepOut`) |
| `frame <n>` / `f <n>` | Select stack frame `#n` and refresh locals |
| `p <expr>` | Evaluate `<expr>` in the current frame |
| `q` / `quit` | Quit the debugger session |
