# `base:wardrobe:file` Symbol Guides

<!-- @before base:wardrobe:file:FileDialog -->
Register `FileDialog` with `app:addDialog(dlg: ...)` and toggle its `open` `BoolEmitter` to present it without blocking the UI thread.
<!-- @after base:wardrobe:file:FileDialog -->
```spec
merge [[String]] is using: [
	['base', 'signal', BoolEmitter],
	['base', 'wardrobe', 'file', FileDialog]
];

local BoolEmitter is showDlg: BoolEmitter(initial: false);
local FileDialog is picker: FileDialog(
	title: 'Open File',
	open: showDlg,
	filters: Array(['*.spec', '*.md']),
	onSelect: local Function(Array of String is paths){
		# Process selected paths
	}
);
```
<!-- @end -->
