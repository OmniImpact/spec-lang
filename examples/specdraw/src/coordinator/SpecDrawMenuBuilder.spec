#! Package specdraw:coordinator
#! Builds the top-level menu bar entries for SpecDraw.

## Pure builder for SpecDraw's File, Edit, View, Document, and Help [MenuEntry] trees.
Class is SpecDrawMenuBuilder{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'fiber', RenderQuality],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['base', 'struct', Array],
		['specdraw', 'util', [SpecDrawIcons, SpecDrawStrings]]
	];

	## Builds the top menu bar entries for the current [theme] and [quality].
	held Function of Array of MenuEntry is buildMenus(
		ThemePreset is theme,
		RenderQuality is quality,
		Function is onNew,
		Function is onOpen,
		Function is onWelcome,
		Function is onSave,
		Function is onSaveAs,
		Function is onExportSvg,
		Function is onCloseTab,
		Function is onQuit,
		Function is onUndo,
		Function is onRedo,
		Function is onCut,
		Function is onCopy,
		Function is onPaste,
		Function is onLightTheme,
		Function is onDarkTheme,
		Function is onQualityLow,
		Function is onQualityMedium,
		Function is onQualityHigh,
		Function is onOpenPageProps,
		Function is onAbout
	){
		local MenuEntry is fileMenu: (
			label: SpecDrawStrings:MENU_FILE,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_NEW, shortcut: 'Ctrl+N', iconSvg: SpecDrawIcons:FILE_NEW, onSelect: onNew),
				MenuEntry(label: SpecDrawStrings:ITEM_OPEN, shortcut: 'Ctrl+O', iconSvg: SpecDrawIcons:FILE_OPEN, onSelect: onOpen),
				MenuEntry(label: SpecDrawStrings:ITEM_WELCOME, iconSvg: SpecDrawIcons:WELCOME, onSelect: onWelcome),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_SAVE, shortcut: 'Ctrl+S', iconSvg: SpecDrawIcons:FILE_SAVE, onSelect: onSave),
				MenuEntry(label: SpecDrawStrings:ITEM_SAVE_AS, shortcut: 'Ctrl+Shift+S', iconSvg: SpecDrawIcons:FILE_SAVE, onSelect: onSaveAs),
				MenuEntry(label: SpecDrawStrings:ITEM_EXPORT_SVG, iconSvg: SpecDrawIcons:FILE_EXPORT, onSelect: onExportSvg),
				MenuEntry(label: SpecDrawStrings:ITEM_CLOSE_TAB, shortcut: 'Ctrl+W', iconSvg: SpecDrawIcons:CLOSE_TAB, onSelect: onCloseTab),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_QUIT, shortcut: 'Ctrl+Q', iconSvg: SpecDrawIcons:QUIT, onSelect: onQuit)
			])
		);
		local MenuEntry is editMenu: (
			label: SpecDrawStrings:MENU_EDIT,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_UNDO, shortcut: 'Ctrl+Z', iconSvg: SpecDrawIcons:UNDO, onSelect: onUndo),
				MenuEntry(label: SpecDrawStrings:ITEM_REDO, shortcut: 'Ctrl+Shift+Z', iconSvg: SpecDrawIcons:REDO, onSelect: onRedo),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_CUT, shortcut: 'Ctrl+X', iconSvg: SpecDrawIcons:CUT, onSelect: onCut),
				MenuEntry(label: SpecDrawStrings:ITEM_COPY, shortcut: 'Ctrl+C', iconSvg: SpecDrawIcons:COPY, onSelect: onCopy),
				MenuEntry(label: SpecDrawStrings:ITEM_PASTE, shortcut: 'Ctrl+V', iconSvg: SpecDrawIcons:PASTE, onSelect: onPaste)
			])
		);
		local MenuEntry is viewMenu: (
			label: SpecDrawStrings:MENU_VIEW,
			children: Array([
				MenuEntry(
					label: SpecDrawStrings:ITEM_THEME,
					iconSvg: SpecDrawIcons:THEME,
					children: Array([
						MenuEntry(
							label: SpecDrawStrings:ITEM_THEME_LIGHT,
							kind: MenuEntryKind:RADIO,
							checked: theme == ThemePreset:LIGHT,
							onSelect: onLightTheme
						),
						MenuEntry(
							label: SpecDrawStrings:ITEM_THEME_DARK,
							kind: MenuEntryKind:RADIO,
							checked: theme == ThemePreset:DARK,
							onSelect: onDarkTheme
						)
					])
				),
				MenuEntry(
					label: SpecDrawStrings:ITEM_QUALITY,
					iconSvg: SpecDrawIcons:QUALITY,
					children: Array([
						MenuEntry(
							label: SpecDrawStrings:ITEM_QUALITY_LOW,
							kind: MenuEntryKind:RADIO,
							checked: quality == RenderQuality:LOW,
							onSelect: onQualityLow
						),
						MenuEntry(
							label: SpecDrawStrings:ITEM_QUALITY_MEDIUM,
							kind: MenuEntryKind:RADIO,
							checked: quality == RenderQuality:MEDIUM,
							onSelect: onQualityMedium
						),
						MenuEntry(
							label: SpecDrawStrings:ITEM_QUALITY_HIGH,
							kind: MenuEntryKind:RADIO,
							checked: quality == RenderQuality:HIGH,
							onSelect: onQualityHigh
						)
					])
				)
			])
		);
		local MenuEntry is docMenu: (
			label: SpecDrawStrings:MENU_DOCUMENT,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_PAGE, iconSvg: SpecDrawIcons:PAGE, onSelect: onOpenPageProps)
			])
		);
		local MenuEntry is helpMenu: (
			label: SpecDrawStrings:MENU_HELP,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_ABOUT, iconSvg: SpecDrawIcons:ABOUT, onSelect: onAbout)
			])
		);
		return Array([fileMenu, editMenu, viewMenu, docMenu, helpMenu]);
	}
}
