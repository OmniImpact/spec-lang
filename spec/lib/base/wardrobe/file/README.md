# `base:wardrobe:file`

Reusable non-blocking file and directory picker dialog built on `Dialog`, `base:scrap`, and `base:wardrobe:TableView`.

## Key Types

- `FileDialog` — Open, Save, and Directory (`directoryMode: true`) picker with Back/Forward/Up history, path bar, and overwrite confirmation.
- `FilePinnedLocations` — Default & custom pinned sidebar locations.
- `FilePinnedPane` — Sidebar widget displaying pinned folders.

## Example

```spec
merge [[String]] is using: [
	['base', 'signal', BoolEmitter],
	['base', 'wardrobe', 'file', FileDialog]
];

local BoolEmitter is open: BoolEmitter(initial: false);
local FileDialog is dlg: FileDialog(
	title: 'Select Project Folder',
	open: open,
	directoryMode: BoolEmitter(initial: true),
	onSelect: local Function(Array of String is paths){
		# Handle selected directory in paths:get(index: 0)
	}
);
```
