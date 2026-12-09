# `theoedit` Symbol Guides

Composition root and screen-stack router for the TheoEdit terminal text editor.

<!-- @before theoedit:TheoEdit -->
`TheoEdit` parses CLI flags (`cli.json`), opens the optional positional file in `EditorCoordinator`, and wires `EditorFrame` + `FileManagerFrame` navigation onto `TheoScreen`.
<!-- @after theoedit:TheoEdit -->
```bash
bin/specbuild examples/theoedit/theoedit.json
bin/theoedit README.md
```
<!-- @end -->
