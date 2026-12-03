# `base:wardrobe`, `base:wardrobe:file` & `base:wardrobe:highlighter`

High-level composite desktop views, file dialog, and syntax highlighters built on `base:scrap` and `base:suit`.

## Key Types

- **`base:wardrobe`**: `CodeEditorView`, `TextView`, `TreeView`, `TreeNode`, `FileTreeView`, `ListView`, `TableView`, `Popover`, `Toast`, `ToastKind`, `TextAlign`, `MaterialEditor`, `TextStylesEditor`.
- **`base:wardrobe:file`**: `FileDialog` (Open/Save/Directory picker with navigation history, pinned sidebar, and overwrite confirmation), `FilePinnedLocations`, `FilePinnedPane`.
- **`base:wardrobe:highlighter`**: `Highlighter`, `SyntaxTheme`, and language highlighters (`Spec`, `C`, `Python`, `Java`, `Rust`, `Ruby`, `JavaScript`, `Kotlin`, `CSS`, `CSharp`, `PHP`, `SQL`, `HTML`, `XML`, `JSON`, `Markdown`).

## Use Cases

Powers `examples/specedit` and `examples/suitshowcase`.
