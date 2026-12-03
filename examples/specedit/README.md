# SpecEdit

Full-featured desktop code and text editor built in Spec with Suit2, Scrap, and Wardrobe: multi-tab editing, drag-reorderable tabs, pluggable syntax highlighting, lazy file tree with dirty markers, external-change detection with conflict resolution, undo history popover, and persisted appearance/interface settings.

## Highlights

- Clean MVVM: `EditorModel`/`SettingsModel` → `EditorViewModel`/`SettingsViewModel`/`AboutViewModel`/`ConflictViewModel` → `EditorView` & dialog views → `SpecEdit`.
- Bundled monochrome SVG icons via `SPECBNDL` and native Linux desktop install via `specbuild ... install`.

## Build, Install & Test

```bash
bin/specbuild examples/specedit/specedit.json --release
bin/specbuild examples/specedit/specedit.json install --release
bin/specunit --spec=bin/spec --tests=examples/specedit/tests
```
