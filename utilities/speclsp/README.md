# SpecLSP

Language Server Protocol (LSP) stdio server for Spec. Provides diagnostics, hover, go-to-definition, document symbols, and completion backed by `base:tooling:lsp` and `base:tooling:analysis:WorkspaceIndex`.

## Architecture

- **Composition Root (`src/SpecLsp.spec`):** Thin CLI stdio entrypoint parsing `--help`/`--version` via `base:cli:Cli` and launching `SpecLspServer:runStdio()`.
- **Core Server (`tooling/src/base/tooling/lsp/`):** JSON-RPC framing, workspace indexing, and LSP handlers shared with IDE tooling.

## Build & Run

```bash
bin/specbuild utilities/speclsp/speclsp.json
bin/speclsp
bin/specunit -t utilities/speclsp/tests
bin/speclint utilities/speclsp
```
