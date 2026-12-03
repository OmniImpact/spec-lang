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

<!-- @before base:wardrobe:file:FileDialog:loadDirectory -->
Loads and lists the contents of `dirPath` into the `FileDialog` directory table, or opens in `directoryMode` for selecting project folders.
<!-- @after base:wardrobe:file:FileDialog:loadDirectory -->
```spec
local FileDialog is dirDlg: FileDialog(
	title: 'Select Directory',
	open: BoolEmitter(initial: false),
	directoryMode: BoolEmitter(initial: true),
	initialDir: '.',
	onSelect: local Function(Array of String is paths){
		if({ paths:length() > 0 }, {
			local String is picked: paths:get(index: 0);
		});
	}
);
```
<!-- @end -->

<!-- @before base:wardrobe:file:FileDialog -->
`FileDialog` is a modal open/save file and directory chooser (`directoryMode`, `initialDir`, `onSelect`, `onCancel`) integrating [FilePinnedPane] and `TableView`.
<!-- @after base:wardrobe:file:FileDialog -->
```spec
local FileDialog is dlg: FileDialog(title: 'Open File', open: BoolEmitter(initial: false));
```

<!-- @before base:wardrobe:file:FilePinnedPane -->
`FilePinnedPane` renders the left sidebar of pinned/bookmarked directories inside [FileDialog].
<!-- @after base:wardrobe:file:FilePinnedPane -->
```spec
local FilePinnedPane is pane: FilePinnedPane();
```

<!-- @before base:wardrobe:file:FilePinnedLocations -->
`FilePinnedLocations` persists user-pinned directory shortcuts for [FilePinnedPane] via `AppConfig`.
<!-- @after base:wardrobe:file:FilePinnedLocations -->
```spec
local FilePinnedLocations is pins: FilePinnedLocations();
```
<!-- @end -->
