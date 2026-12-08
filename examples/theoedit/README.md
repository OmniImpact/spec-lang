# TheoEdit

Multi-screen terminal text editor and directory browser built on [`base:theo`](../../stdlib/src/base/theo/README.md).

## Highlights

- Push/pop `TheoScreen` navigation between `EditorFrame` and `FileManagerFrame`.
- Pure MVVM with `EditorDocument`/`DirectoryListing` models, `EditorViewModel`/`FileManagerViewModel`, and headless TUI tests in `TestTheoEditor`.

## Build, Run & Test

```bash
bin/specbuild examples/theoedit/theoedit.json
bin/theoedit README.md
bin/specunit --spec=bin/spec --tests=examples/theoedit/tests
```
