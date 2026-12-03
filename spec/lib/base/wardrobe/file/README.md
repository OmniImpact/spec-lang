# `base:wardrobe:file`

Modal file and directory picker dialog with persistent pinned locations and directory table navigation.

## Components

- [FileDialog](FileDialog.spec): Modal open/save file and folder chooser (`directoryMode`, `initialDir`, `onSelect`, `onCancel`).
- [FilePinnedPane](FilePinnedPane.spec): Sidebar listing user-pinned directories for quick navigation.
- [FilePinnedLocations](FilePinnedLocations.spec): Persistent bookmark store backed by `AppConfig`.

## Example

```spec
merge [[String]] is using: [
	['base', 'signal', BoolEmitter],
	['base', 'wardrobe', 'file', FileDialog]
];

local BoolEmitter is dlgOpen: BoolEmitter(initial: false);
local FileDialog is dirPicker: FileDialog(
	title: 'Open Project Directory',
	open: dlgOpen,
	directoryMode: BoolEmitter(initial: true),
	initialDir: '.',
	onSelect: local Function(Array of String is paths){
		if({ paths:length() > 0 }, {
			local String is chosen: paths:get(index: 0);
		});
	}
);
app:addDialog(dlg: dirPicker);
```
