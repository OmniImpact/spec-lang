# TheoEdit (`examples/theoedit`)

Multi-screen terminal text editor and directory browser built on [`base:theo`](../../stdlib/src/base/theo/README.md).

## Architecture (CIMV)

- **Composition Root ([src/TheoEdit.spec](src/TheoEdit.spec)):** Parses CLI flags (`cli.json`) and wires `EditorCoordinator`, `EditorFrame`, and `TheoScreen` push/pop routing for `FileManagerFrame`.
- **Model ([src/model/](src/model/)):** `EditorDocument` and `DirectoryListing`.
- **Interfaces ([src/coordinator/interfaces/](src/coordinator/interfaces/)):** `IEditorCoordinator` and `IFileManagerCoordinator` hoisted into the frames.
- **Coordinators ([src/coordinator/](src/coordinator/)):** `EditorCoordinator` and `FileManagerCoordinator` owning reactive `base:signal` emitters and workflow state.
- **Views ([src/view/](src/view/)):** `EditorFrame`, `FileManagerFrame`, `TopBar`, `EditorBody`, `MessagePanel`, and `BottomActionBar`.
- **Utilities ([src/util/](src/util/)):** `FileStorage`, `DirectoryScanner`, `PathTransformer`, `EditorStrings`, and focus/mode enums (`EditorFocus`, `EditorMessageMode`, `FileDialogMode`, `FileManagerFocus`).

## Build & Test

```bash
bin/specbuild examples/theoedit/theoedit.json
bin/specunit -t examples/theoedit/tests
bin/speclint -t examples/theoedit/src -t examples/theoedit/tests
```

## Usage & CLI Options

```bash
theoedit [options] [file]
```

| Flag | Description |
|---|---|
| `-v`, `--version` | Show version information |
| `-h`, `--help` | Show CLI usage and options |

```bash
# Open an empty [untitled] buffer
bin/theoedit

# Open an existing file
bin/theoedit README.md
```

### Keyboard Shortcuts
- **`Ctrl+M` / `Esc`:** Toggle focus between the editor and bottom action bar (or cancel an unsaved-changes prompt)
- **`Ctrl+S`:** Save (opens Save As dialog if untitled)
- **`Ctrl+O`:** Open file manager (prompts first if buffer has unsaved changes)
- **`Ctrl+Q`:** Quit (prompts first if buffer has unsaved changes)
- **File Manager:** `Ctrl+F` toggles list/filename focus, `Ctrl+M` toggles action buttons, `Esc` cancels
