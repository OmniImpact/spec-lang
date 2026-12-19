#! Package specifide:util
#! Builds and reactively refreshes File, Edit, View, Tools, and Help menus for `specifide`.

## Owns dynamic [MenuEntry] handles and synchronizes their enabled/visible/checked states.
Class is IdeMenuController{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'scrap', MenuEntry],
		['base', 'struct', Array],
		['specifide', 'util', IdeMenus]
	];

	MenuEntry is editMenu: IdeMenus:emptyItem();
	MenuEntry is viewMenu: IdeMenus:emptyItem();
	MenuEntry is saveItem: IdeMenus:emptyItem();
	MenuEntry is saveAsItem: IdeMenus:emptyItem();
	MenuEntry is undoItem: IdeMenus:emptyItem();
	MenuEntry is redoItem: IdeMenus:emptyItem();
	MenuEntry is undoHistoryItem: IdeMenus:emptyItem();
	MenuEntry is copyItem: IdeMenus:emptyItem();
	MenuEntry is cutItem: IdeMenus:emptyItem();
	MenuEntry is pasteItem: IdeMenus:emptyItem();
	MenuEntry is selectAllItem: IdeMenus:emptyItem();
	MenuEntry is findItem: IdeMenus:emptyItem();
	MenuEntry is replaceItem: IdeMenus:emptyItem();
	MenuEntry is wrapItem: IdeMenus:emptyItem();
	MenuEntry is lineNumsItem: IdeMenus:emptyItem();
	MenuEntry is monoItem: IdeMenus:emptyItem();

	## Builds the full top-level menu bar entries.
	Function of Array of MenuEntry is buildMenus(
		MenuEntry is openRecentMenu,
		Array of MenuEntry is toolsItems,
		Function() is onOpenProject,
		Function() is onCloseProject,
		Function() is onSave,
		Function() is onSaveAs,
		Function() is onQuit,
		Function() is onUndo,
		Function() is onRedo,
		Function() is onUndoHistory,
		Function() is onCopy,
		Function() is onCut,
		Function() is onPaste,
		Function() is onSelectAll,
		Function() is onFind,
		Function() is onReplace,
		Function() is onToggleWrap,
		Function() is onToggleLineNums,
		Function() is onToggleMono,
		Function() is onRun,
		Function() is onDebug,
		Function() is onDebugContinue,
		Function() is onDebugStepOver,
		Function() is onDebugStepIn,
		Function() is onDebugStepOut,
		Function() is onDebugStop,
		Function() is onBuild,
		Function() is onTest,
		Function() is onLint,
		Function() is onClean,
		Function() is onEditRunConfigs,
		Function() is onNewTerminal,
		Function() is onAbout
	){
		saveItem: IdeMenus:action(label: 'Save', shortcut: 'Ctrl+S', enabled: false, onSelect: onSave);
		saveAsItem: IdeMenus:action(label: 'Save As...', shortcut: 'Ctrl+Shift+S', enabled: false, onSelect: onSaveAs);
		undoItem: IdeMenus:action(label: 'Undo', shortcut: 'Ctrl+Z', enabled: false, onSelect: onUndo);
		redoItem: IdeMenus:action(label: 'Redo', shortcut: 'Ctrl+Y', enabled: false, onSelect: onRedo);
		undoHistoryItem: IdeMenus:toggle(label: 'Undo History', checked: false, onSelect: onUndoHistory);
		copyItem: IdeMenus:action(label: 'Copy', shortcut: 'Ctrl+C', enabled: false, onSelect: onCopy);
		cutItem: IdeMenus:action(label: 'Cut', shortcut: 'Ctrl+X', enabled: false, onSelect: onCut);
		pasteItem: IdeMenus:action(label: 'Paste', shortcut: 'Ctrl+V', enabled: false, onSelect: onPaste);
		selectAllItem: IdeMenus:action(label: 'Select All', shortcut: 'Ctrl+A', enabled: false, onSelect: onSelectAll);
		findItem: IdeMenus:action(label: 'Find', shortcut: 'Ctrl+F', enabled: false, onSelect: onFind);
		replaceItem: IdeMenus:action(label: 'Replace', shortcut: 'Ctrl+R', enabled: false, onSelect: onReplace);
		wrapItem: IdeMenus:toggle(label: 'Word Wrap', checked: false, onSelect: onToggleWrap);
		lineNumsItem: IdeMenus:toggle(label: 'Line Numbers', checked: true, onSelect: onToggleLineNums);
		monoItem: IdeMenus:toggle(label: 'Monospace', checked: true, onSelect: onToggleMono);

		local MenuEntry is fileMenu: (
			label: 'File',
			shortcut: 'Alt+F',
			children: Array([
				IdeMenus:action(label: 'Open...', shortcut: 'Ctrl+O', onSelect: onOpenProject),
				openRecentMenu,
				IdeMenus:action(label: 'Close Project', shortcut: 'Ctrl+W', onSelect: onCloseProject),
				IdeMenus:separator(),
				saveItem,
				saveAsItem,
				IdeMenus:separator(),
				IdeMenus:action(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: onQuit)
			])
		);
		editMenu: MenuEntry(
			label: 'Edit',
			shortcut: 'Alt+E',
			enabled: false,
			visible: false,
			children: Array([
				undoItem,
				redoItem,
				undoHistoryItem,
				IdeMenus:separator(),
				copyItem,
				cutItem,
				pasteItem,
				selectAllItem,
				IdeMenus:separator(),
				findItem,
				replaceItem
			])
		);
		viewMenu: MenuEntry(
			label: 'View',
			shortcut: 'Alt+V',
			enabled: false,
			visible: false,
			children: Array([wrapItem, lineNumsItem, monoItem])
		);
		local MenuEntry is runMenu: (
			label: 'Run',
			shortcut: 'Alt+R',
			children: Array([
				IdeMenus:action(label: 'Run', shortcut: 'F5', onSelect: onRun),
				IdeMenus:action(label: 'Build', shortcut: 'Ctrl+B', onSelect: onBuild),
				IdeMenus:action(label: 'Test', onSelect: onTest),
				IdeMenus:action(label: 'Lint', onSelect: onLint),
				IdeMenus:action(label: 'Clean', onSelect: onClean),
				IdeMenus:separator(),
				IdeMenus:action(label: 'Edit Run Configurations...', onSelect: onEditRunConfigs),
				IdeMenus:action(label: 'New Terminal', onSelect: onNewTerminal)
			])
		);
		local MenuEntry is debugMenu: (
			label: 'Debug',
			shortcut: 'Alt+D',
			children: Array([
				IdeMenus:action(label: 'Start Debugging', shortcut: 'Shift+F9', onSelect: onDebug),
				IdeMenus:separator(),
				IdeMenus:action(label: 'Continue', shortcut: 'F9', onSelect: onDebugContinue),
				IdeMenus:action(label: 'Step Over', shortcut: 'F10', onSelect: onDebugStepOver),
				IdeMenus:action(label: 'Step Into', shortcut: 'F11', onSelect: onDebugStepIn),
				IdeMenus:action(label: 'Step Out', shortcut: 'Shift+F11', onSelect: onDebugStepOut),
				IdeMenus:separator(),
				IdeMenus:action(label: 'Stop Debugging', shortcut: 'Shift+F5', onSelect: onDebugStop)
			])
		);
		local MenuEntry is toolsMenu: (label: 'Tools', shortcut: 'Alt+T', children: toolsItems);
		local MenuEntry is helpMenu: (
			label: 'Help',
			shortcut: 'Alt+H',
			children: Array([IdeMenus:action(label: 'About Specified', onSelect: onAbout)])
		);

		return Array([fileMenu, editMenu, viewMenu, runMenu, debugMenu, toolsMenu, helpMenu]);
	}

	## Synchronizes menu item enabled/visible/checked states from the active editor state.
	Function is refresh(
		Boolean is hasDoc,
		Boolean is dirty,
		Boolean is hasText,
		Boolean is undoHistoryOpen,
		Boolean is wrapChecked,
		Boolean is lineNumsChecked,
		Boolean is monoChecked,
		Boolean is hasUndo,
		Boolean is hasRedo,
		Boolean is hasSel,
		Boolean is hasClip
	){
		editMenu:enabled: hasDoc;
		editMenu:visible: hasDoc;
		viewMenu:enabled: hasDoc;
		viewMenu:visible: hasDoc;
		saveItem:enabled: hasDoc && dirty;
		saveAsItem:enabled: hasDoc;
		undoItem:enabled: hasUndo;
		redoItem:enabled: hasRedo;
		undoHistoryItem:enabled: hasDoc;
		undoHistoryItem:checked: undoHistoryOpen;
		copyItem:enabled: hasSel;
		cutItem:enabled: hasSel;
		pasteItem:enabled: hasClip;
		selectAllItem:enabled: hasDoc && hasText;
		findItem:enabled: hasDoc;
		replaceItem:enabled: hasDoc;
		wrapItem:checked: wrapChecked;
		lineNumsItem:checked: lineNumsChecked;
		monoItem:checked: monoChecked;
	}
}
