# `base:wardrobe`

High-level data and document views for Suit: syntax-highlighted code editing, Markdown rendering, trees, tables, lists, popovers, toasts, and theme inspectors.

## Key Components

- **Code & Text**: [TextView](TextView.spec) (parallel-wrapped multi-line text canvas with undo/clipboard) and [CodeEditorView](CodeEditorView.spec) (syntax-highlighted editor supporting pluggable `Highlighter`s).
- **Markdown**: [MarkdownView](MarkdownView.spec) (headings with anchor scrolling, tables, inline [MarkdownLink](MarkdownLink.spec)s, fenced code blocks, and heading icons) configured by [MarkdownTheme](MarkdownTheme.spec).
- **Structured Data Views**: [TreeView](TreeView.spec) + [TreeNode](TreeNode.spec), [FileTreeView](FileTreeView.spec), [ListView](ListView.spec), and [TableView](TableView.spec).
- **Overlays & Inspectors**: [AboutDialog](AboutDialog.spec) + [AboutInfo](AboutInfo.spec) (build metadata, local build timestamp, live CPU/memory), [RecentDocumentsView](RecentDocumentsView.spec) + [RecentAction](RecentAction.spec) (start screen with configurable action buttons and recent table), [Popover](Popover.spec), [Toast](Toast.spec) (`ToastKind`), [MaterialEditor](MaterialEditor.spec), and [TextStylesEditor](TextStylesEditor.spec).
- **Interactive 2D Canvas (`base:wardrobe:canvas`)**: [CanvasView](canvas/CanvasView.spec), [CanvasBackground](canvas/CanvasBackground.spec), [CanvasLayer](canvas/CanvasLayer.spec), [CanvasOverlay](canvas/CanvasOverlay.spec), [CanvasOverlayPrimitives](canvas/CanvasOverlayPrimitives.spec), and [OverlayHandleKind](canvas/OverlayHandleKind.spec) — see [canvas/README.md](canvas/README.md).
- **File Views (`base:wardrobe:file`)**: [FileDialog](file/FileDialog.spec), [FileBrowserView](file/FileBrowserView.spec), [FilePinnedLocations](file/FilePinnedLocations.spec), and [FilePinnedPane](file/FilePinnedPane.spec).
- **Terminal Emulator (`base:wardrobe:terminal`)**: [TerminalView](terminal/TerminalView.spec), [ITerminalSession](terminal/ITerminalSession.spec), [TerminalBuffer](terminal/TerminalBuffer.spec), [TerminalCell](terminal/TerminalCell.spec), [TerminalPalette](terminal/TerminalPalette.spec), and [AnsiParser](terminal/AnsiParser.spec) (`AnsiParseState`).

## Examples

### Embedding a `MarkdownView` with Anchor Links

```spec
merge [[String]] is using: [
	['base', 'signal', TextEmitter],
	['base', 'wardrobe', [MarkdownView, MarkdownTheme]]
];

local MarkdownView is docView: MarkdownView(
	markdown: TextEmitter(initial: '# Guide\n\nSee [Details](#details).\n\n## Details\n\nContent.'),
	markdownTheme: MarkdownTheme(),
	scrollable: true,
	onLinkClick: local Function(String is target){
		if({ target:sStartsWith(prefix: '#') }, {
			docView:scrollToAnchor(anchor: target:sliceRunes(start: 1, end: target:runeCount()));
		});
	}
);
```

### Displaying a `TreeView` with Icons

```spec
local TreeView is tree: TreeView(
	roots: Array([
		TreeNode(id: 'pkg:core', label: 'base:core', expanded: true, children: Array([
			TreeNode(id: 'spec:String', label: 'String')
		]))
	]),
	onSelect: local Function(TreeNode is node){
		# Navigate to node:id
	}
);
```
