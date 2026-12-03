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
