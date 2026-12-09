# CleoDbg (`examples/cleodbg`)

Rich-terminal CIMV debugger frontend built on `base:cleo` and `base:tooling:debug:DapClient`.

For plain/scriptable CLI and AI crash triage (`--ex`, `--json`, `regs`, `disas`, `mem`), use the core utility `utilities/specdbg` (`bin/specdbg`).

## Build & Run

```bash
bin/specbuild examples/cleodbg/cleodbg.json
bin/cleodbg --batch --break path/to/File.spec:15 /tmp/app_dbg
```
