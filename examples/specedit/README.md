# SpecEdit

Full-featured desktop code and text editor built in Spec with Suit, Fabric, Scrap, Stitch, and Wardrobe: multi-tab editing, drag-reorderable tabs, pluggable syntax highlighting, lazy file tree with dirty markers, external-change detection with conflict resolution, undo history popover, and persisted appearance/interface settings.

## Highlights

- Pure **CIMV** architecture: `EditorModel`/`SettingsModel` → `coordinator/interfaces/` (`IEditorCoordinator`, `ITabsCoordinator`, `IFindReplaceCoordinator`, `ISettingsCoordinator`, `IAboutCoordinator`, `IConflictCoordinator`, `IFileDialogCoordinator`, `IEditorHost`) + `EditorCoordinator` & sub-coordinators → logic-free `EditorView` & dialog views → `SpecEdit`.
- Bundled monochrome SVG icons inside the executable and native Linux desktop install via `specbuild ... install`.

## Build, Install & Test

```bash
bin/specbuild examples/specedit/specedit.json --release
bin/specbuild examples/specedit/specedit.json install --release
bin/specunit -t examples/specedit/tests
bin/speclint examples/specedit
```
