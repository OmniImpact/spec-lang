# `base:wardrobe` Symbol Guides

Detailed usage notes and runnable examples for `MarkdownView`, `CodeEditorView`, `TreeView`, and `ListView`.

<!-- @before base:wardrobe:MarkdownView:setMarkdown -->
`MarkdownView` renders headings, paragraphs, nested lists, blockquotes, tables, horizontal rules, inline clickable `MarkdownLink`s, and syntax-highlighted `CodeEditorView` blocks.
<!-- @after base:wardrobe:MarkdownView:setMarkdown -->
```spec
merge [[String]] is using: [
	['base', 'signal', TextEmitter],
	['base', 'wardrobe', [MarkdownView, MarkdownTheme]]
];

local MarkdownView is view: MarkdownView(
	markdown: TextEmitter(initial: '# Hello'),
	markdownTheme: MarkdownTheme(h1Scale: 1.8),
	scrollable: true
);
view:setMarkdown(next: '# Updated');
```

<!-- @before base:wardrobe:MarkdownView:scrollToAnchor -->
Smoothly scrolls the `MarkdownView` viewport to the heading matching `anchor` (returning `true` if found).
<!-- @after base:wardrobe:MarkdownView:scrollToAnchor -->
```spec
view:scrollToAnchor(anchor: 'key-types');
```

<!-- @before base:wardrobe:TreeView:setRoots -->
Replacing the root list via `setRoots` rebuilds the flattened visible row list and marks layout dirty automatically.
<!-- @after base:wardrobe:TreeView:setRoots -->
```spec
merge [[String]] is using: [
	['base', 'struct', Array],
	['base', 'wardrobe', [TreeView, TreeNode]]
];

local TreeView is tv: TreeView(
	roots: Array([
		TreeNode(id: 'pkg:core', label: 'base:core', expandable: true, expanded: true)
	])
);
```

<!-- @before base:wardrobe:ListView:setItems -->
Updates the items displayed in `ListView` and resets layout/scroll state cleanly.
<!-- @after base:wardrobe:ListView:setItems -->
```spec
merge [[String]] is using: [
	['base', 'struct', Array],
	['base', 'wardrobe', ListView]
];

local ListView is lv: ListView(items: Array(['First', 'Second', 'Third']));
lv:setItems(next: Array(['Updated A', 'Updated B']));
```
<!-- @end -->

<!-- @before base:wardrobe:CodeEditorView -->
Syntax-highlighted code editor built on `TextView` with line numbers, word wrap, undo history, and automatic OS clipboard integration.
<!-- @after base:wardrobe:CodeEditorView -->
```spec
local CodeEditorView is editor: CodeEditorView(
	text: TextEmitter(initial: 'Class is Hello {\n}'),
	language: TextEmitter(initial: 'spec'),
	wrap: BoolEmitter(initial: false),
	lineNumbers: BoolEmitter(initial: true),
	monospace: BoolEmitter(initial: true)
);
```

<!-- @before base:wardrobe:TableView -->
Multi-column sortable table view with row selection, double-click, and column-sort callbacks.
<!-- @after base:wardrobe:TableView -->
```spec
local TableView is tbl: TableView(
	onSelect: local Function(Int is row){
		# Handle selected row index
	},
	onSort: local Function(Int is col, Boolean is asc){
		# Re-sort rows by col
	}
);
```
<!-- @end -->

<!-- @before base:wardrobe:TextView -->
`TextView` is Suit's full-featured multi-line text canvas supporting word wrapping, parallel wrap pre-measurement, selection, smooth scrolling, undo/redo, and automatic OS clipboard copy/cut/paste. Use `TextView` for read-only or editable multi-line text, or [CodeEditorView] for syntax-highlighted source code.
<!-- @after base:wardrobe:TextView -->
```spec
local TextView is tv: TextView(text: TextEmitter(initial: 'Line 1\nLine 2'), wrap: BoolEmitter(initial: true));
```

<!-- @before base:wardrobe:MarkdownView -->
`MarkdownView` renders Markdown documents (headings with anchor slugs, lists, tables, fenced code blocks via [CodeEditorView], and inline [MarkdownLink]s) with `scrollToAnchor(anchor:)` support.
<!-- @after base:wardrobe:MarkdownView -->
```spec
local MarkdownView is mv: MarkdownView(markdown: TextEmitter(initial: '# Hello\n\nBody text.'));
```

<!-- @before base:wardrobe:MarkdownTheme -->
`MarkdownTheme` customizes heading scales, block gaps, code header visibility, and padding for [MarkdownView].
<!-- @after base:wardrobe:MarkdownTheme -->
```spec
local MarkdownTheme is mt: MarkdownTheme();
```

<!-- @before base:wardrobe:MarkdownLink -->
`MarkdownLink` represents an inline clickable hyperlink inside a [MarkdownView] paragraph or heading, invoking `onClick` and showing pointer hover feedback.
<!-- @after base:wardrobe:MarkdownLink -->
```spec
local MarkdownLink is link: MarkdownLink(label: 'DOCS.md', target: 'DOCS.md');
```

<!-- @before base:wardrobe:TreeView -->
`TreeView` renders an expandable hierarchical tree of [TreeNode]s inside a `ScrollView`, with keyboard/pointer selection (`onSelect`, `onActivate`, `onToggle`) and optional per-node SVG `iconSvg`.
<!-- @after base:wardrobe:TreeView -->
```spec
local TreeView is tv: TreeView(roots: Array([TreeNode(id: '1', label: 'Root')]));
```

<!-- @before base:wardrobe:TreeBody -->
`TreeBody` is the inner layout/painting node hosted inside [TreeView]'s `ScrollView`.
<!-- @after base:wardrobe:TreeBody -->
```spec
# Managed internally by TreeView.
```

<!-- @before base:wardrobe:TreeNode -->
`TreeNode` models one item in a [TreeView] (`id`, `label`, `iconSvg`, `expandable`, `expanded`, `loaded`, `children`).
<!-- @after base:wardrobe:TreeNode -->
```spec
local TreeNode is node: TreeNode(id: 'doc:1', label: 'README.md', iconSvg: iconStr);
```

<!-- @before base:wardrobe:FileTreeView -->
`FileTreeView` extends [TreeView] with lazy filesystem directory loading (`rootDir`), hidden-file filtering, and file/folder icons.
<!-- @after base:wardrobe:FileTreeView -->
```spec
local FileTreeView is ft: FileTreeView(rootDir: '.');
```

<!-- @before base:wardrobe:ListView -->
`ListView` renders a scrollable single-column list of selectable string `items` with keyboard navigation and `onSelect(Int is idx)`.
<!-- @after base:wardrobe:ListView -->
```spec
local ListView is lv: ListView(items: Array(['Alpha', 'Beta', 'Gamma']));
```

<!-- @before base:wardrobe:ListBody -->
`ListBody` is the inner row-painting node hosted inside [ListView]'s `ScrollView`.
<!-- @after base:wardrobe:ListBody -->
```spec
# Managed internally by ListView.
```

<!-- @before base:wardrobe:TableBody -->
`TableBody` is the inner cell-rendering and column-resizing node hosted inside [TableView]'s `ScrollView`.
<!-- @after base:wardrobe:TableBody -->
```spec
# Managed internally by TableView.
```

<!-- @before base:wardrobe:Popover -->
`Popover` displays a floating anchored popup container (`open`, `anchorRect`, `content`) above the main view tree.
<!-- @after base:wardrobe:Popover -->
```spec
local Popover is pop: Popover(open: BoolEmitter(initial: false), content: Label(text: 'Details'));
```

<!-- @before base:wardrobe:Toast -->
`Toast` renders transient notification banners (`ToastKind:INFO`, `SUCCESS`, `WARNING`, `ERROR`) that auto-dismiss after a timeout.
<!-- @after base:wardrobe:Toast -->
```spec
local Toast is t: Toast(message: 'Saved!', kind: ToastKind:SUCCESS);
```

<!-- @before base:wardrobe:MaterialEditor -->
`MaterialEditor` is an interactive inspector widget for editing `Material` backgrounds, edges, layers, and procedural fills in real time.
<!-- @after base:wardrobe:MaterialEditor -->
```spec
local MaterialEditor is me: MaterialEditor();
```

<!-- @before base:wardrobe:MaterialSwatch -->
`MaterialSwatch` renders a compact preview tile for a `Material` inside [MaterialEditor] and theme inspectors.
<!-- @after base:wardrobe:MaterialSwatch -->
```spec
local MaterialSwatch is ms: MaterialSwatch();
```

<!-- @before base:wardrobe:TextStylesEditor -->
`TextStylesEditor` is a live inspector for `ThemeTextStyles`, pairing a style list, `Style`/`Material` editor, and preview swatch.
<!-- @after base:wardrobe:TextStylesEditor -->
```spec
local TextStylesEditor is tse: TextStylesEditor();
```

<!-- @before base:wardrobe:TextStyleSwatch -->
`TextStyleSwatch` renders a live "Lorem ipsum" preview of a `TextStyleSpec` inside [TextStylesEditor].
<!-- @after base:wardrobe:TextStyleSwatch -->
```spec
local TextStyleSwatch is tss: TextStyleSwatch();
```
<!-- @end -->
