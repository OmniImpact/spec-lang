# SPEC-DEBUGGING.md — Debugging Spec Programs

Spec ships its own debugging toolchain built around DWARF debug info (`--debug`), a pure-Spec Debug Adapter Protocol client (`base:tooling:debug`), and Spec-level value formatters/pretty-printers.

> **Policy**: Although raw `gdb` is available as a fallback, we are actively improving Spec's own debugging toolchain. **Always try Spec's debugging toolchain first when investigating crashes or runtime bugs, and briefly report how well it worked (including any gaps or friction encountered).**

---

## 1. Build with Debug Symbols (`--debug`)

Compile the target with `--debug` so DWARF line tables, Spec variable names, and unoptimized stack frames are emitted:

```bash
# Direct compiler invocation
bin/spec --debug -i path/to/App.spec -s stdlib/src -o /tmp/app_dbg

# Or via specbuild (pass --debug or compile the entry directly)
bin/spec --debug -i examples/specedit/src/SpecEdit.spec -s examples/specedit/src -s stdlib/src -o /tmp/specedit_dbg
```

---

## 2. Spec's Debugging Toolchain (Try First)

### A. Pure-Spec DAP Client (`base:tooling:debug`)
Located in `tooling/src/base/tooling/debug/`:
- `DapClient`: pure-Spec DAP client driving `gdb -i dap --quiet` (Linux) or `lldb-dap` (macOS/Windows) directly with zero Python.
- `SpecValueFormatter`: formats Spec runtime values (`String`/`SpecBuf`, `Array`, `Map`, closures, class instances) and filters compiler-internal `_`-prefixed temporaries.
- `DapFrame`, `DapVariable`, `DapStopEvent`, `DapTransport`: structured frames, locals, stop reasons, and stdio framing.

Use `DapClient` in Spec diagnostic scripts or tests to launch a `--debug` binary, set source breakpoints (`path/to/File.spec:line`), catch crash stops (`SIGSEGV`, `spec_panic`), inspect `stackTrace()` (`DapFrame`), and inspect `variables()` (`DapVariable`).

### B. Spec-Aware Interactive / Batch Debugging (`support/spec-gdb.py`)
Load Spec's pretty-printers and `speclocals` command on top of a `--debug` build so values render at the Spec level instead of raw C/LLVM pointers:

```bash
# Non-interactive crash triage (try with short timeout)
timeout 10 gdb -batch \
  -ex "source support/spec-gdb.py" \
  -ex "run" \
  -ex "bt 20" \
  -ex "speclocals" \
  --args /tmp/app_dbg [args...]
```

What `support/spec-gdb.py` provides:
- Pretty-printers for `String` (`SpecBuf`), `Array`, `Map`, closures, and typed class instances.
- `speclocals`: prints only Spec-named arguments and locals in the current frame, hiding compiler-generated `_spec_*`/`_ev_*`/`_it_*`/`_mret_*`/`_env*`/`_br_*` temporaries.

### C. IDE / Editor DAP Proxy (`support/spec-dap.py`)
For DAP-capable editors/IDEs that expect a stdio DAP server filtering compiler-internal `_`-prefixed locals and opaque runtime structs:

```bash
python3 support/spec-dap.py
```

---

## 3. Useful Spec Runtime Breakpoints & Inspection

- **Bounds / runtime panics**: `break spec_panic_bounds` or `break spec_panic`.
- **Inspect generated IR/C when a bug looks like codegen**:
  ```bash
  bin/spec -i path/to/Repro.spec -s stdlib/src --emit-llvm /tmp/repro.ll --emit-runtime /tmp/repro_rt.c -o /tmp/repro
  ```
- **Minimal reproduction**: isolate suspected compiler/stdlib bugs into a small standalone `.spec` file before changing compiler or stdlib code.

---

## 4. Fallback: Raw `gdb`

If Spec's DAP client or `support/spec-gdb.py` fails to decode a frame, crashes, or lacks a needed inspection feature (such as disassembly or raw register/memory inspection), fall back to raw `gdb` (`disas`, `info registers`, `x/4gx`) — and report what failed or was missing in Spec's toolchain so it can be improved.
