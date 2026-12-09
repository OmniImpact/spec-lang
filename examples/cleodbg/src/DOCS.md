# `cleodbg` Symbol Guides

Composition root for the CleoDbg rich-terminal CIMV debugger frontend.

<!-- @before cleodbg:CleoDbg -->
`CleoDbg` parses command-line options via `base:cli:Cli` (`cli.json`), creates a [CleoDbgCoordinator] and [CleoDbgView], launches the DAP session, renders the initial `Cleo` snapshot, and optionally runs the interactive REPL loop.
<!-- @after cleodbg:CleoDbg -->
```bash
# Build CleoDbg
bin/specbuild examples/cleodbg/cleodbg.json

# Compile a target with DWARF v5 debug symbols and debug it
bin/spec --debug -i path/to/App.spec -s stdlib/src -o /tmp/app_dbg
bin/cleodbg --break path/to/App.spec:15 /tmp/app_dbg
```
<!-- @end -->
