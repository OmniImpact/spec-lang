# `base:wardrobe`, `base:wardrobe:file` & `base:wardrobe:highlighter`

High-level composite desktop views, file dialog, Markdown renderer, and syntax highlighters built on `base:scrap` and `base:suit`.

> Related guides: [File Dialog (`base:wardrobe:file`)](file/README.md) · [Highlighters (`base:wardrobe:highlighter`)](highlighter/README.md) · [Widgets (`base:scrap`)](../scrap/README.md) · [Suit2 (`base:suit`)](../suit/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### Editors & Document Viewers (`base:wardrobe`)
- [`CodeEditorView`](CodeEditorView.spec) — Syntax-highlighting code editor extending [`TextView`](TextView.spec) with pluggable [`Highlighter`](highlighter/Highlighter.spec) instances.
- [`TextView`](TextView.spec) — Multi-line text buffer view with selection, wrapping, line numbers, clipboard, and undo/redo.
- [`MarkdownView`](MarkdownView.spec), [`MarkdownLink`](MarkdownLink.spec), [`MarkdownTheme`](MarkdownTheme.spec) — Selectable, themed Markdown renderer with inline clickable links, tables, and syntax-highlighted code blocks.

### Data Views & Overlays
- [`TreeView`](TreeView.spec), [`TreeNode`](TreeNode.spec), [`TreeBody`](TreeBody.spec), [`FileTreeView`](FileTreeView.spec) — Expandable, keyboard-navigable tree widgets.
- [`ListView`](ListView.spec), [`ListBody`](ListBody.spec), [`TableView`](TableView.spec), [`TableBody`](TableBody.spec) — Virtualized lists and sortable tables.
- [`Popover`](Popover.spec), [`Toast`](Toast.spec), [`ToastKind`](ToastKind.spec), [`TextAlign`](TextAlign.spec).
- [`MaterialEditor`](MaterialEditor.spec), [`MaterialSwatch`](MaterialSwatch.spec), [`TextStylesEditor`](TextStylesEditor.spec), [`TextStyleSwatch`](TextStyleSwatch.spec) — Live Suit2 theme/material inspectors.

### Subpackages
- **`base:wardrobe:file`**: [`FileDialog`](file/FileDialog.spec), [`FilePinnedLocations`](file/FilePinnedLocations.spec), [`FilePinnedPane`](file/FilePinnedPane.spec) — see [`file/README.md`](file/README.md).
- **`base:wardrobe:highlighter`**: [`Highlighter`](highlighter/Highlighter.spec), [`SyntaxTheme`](highlighter/SyntaxTheme.spec), and 16 language highlighters — see [`highlighter/README.md`](highlighter/README.md).
