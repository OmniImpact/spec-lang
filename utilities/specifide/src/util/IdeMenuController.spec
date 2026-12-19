#! Package specifide:util
#! Builds and reactively refreshes File, Edit, View, Run, Debug, Tools, and Help menus for `specifide`.

## Owns dynamic [MenuEntry] handles and synchronizes their enabled/visible/checked states.
Class is IdeMenuController{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'scrap', MenuEntry],
		['base', 'struct', Array],
		['specifide', 'model', IdeMenuActions],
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

	local Function of MenuEntry is buildFileMenu(MenuEntry is openRecentMenu, IdeMenuActions is a){
		saveItem: IdeMenus:action(label: 'Save', shortcut: 'Ctrl+S', enabled: false, onSelect: a:onSave);
		saveAsItem: IdeMenus:action(label: 'Save As...', shortcut: 'Ctrl+Shift+S', enabled: false, onSelect: a:onSaveAs);
		return MenuEntry(
			label: 'File',
			shortcut: 'Alt+F',
			children: Array([
				IdeMenus:action(label: 'Open...', shortcut: 'Ctrl+O', onSelect: a:onOpenProject),
				openRecentMenu,
				IdeMenus:action(label: 'Close Project', shortcut: 'Ctrl+W', onSelect: a:onCloseProject),
				IdeMenus:separator(),
				saveItem,
				saveAsItem,
				IdeMenus:separator(),
				IdeMenus:action(label: 'Settings...', shortcut: 'Ctrl+,', onSelect: a:onSettings),
				IdeMenus:separator(),
				IdeMenus:action(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: a:onQuit)
			])
		);
	}

	local Function of MenuEntry is buildEditMenu(IdeMenuActions is a){
		undoItem: IdeMenus:action(label: 'Undo', shortcut: 'Ctrl+Z', enabled: false, onSelect: a:onUndo);
		redoItem: IdeMenus:action(label: 'Redo', shortcut: 'Ctrl+Y', enabled: false, onSelect: a:onRedo);
		undoHistoryItem: IdeMenus:toggle(label: 'Undo History', checked: false, onSelect: a:onUndoHistory);
		copyItem: IdeMenus:action(label: 'Copy', shortcut: 'Ctrl+C', enabled: false, onSelect: a:onCopy);
		cutItem: IdeMenus:action(label: 'Cut', shortcut: 'Ctrl+X', enabled: false, onSelect: a:onCut);
		pasteItem: IdeMenus:action(label: 'Paste', shortcut: 'Ctrl+V', enabled: false, onSelect: a:onPaste);
		selectAllItem: IdeMenus:action(label: 'Select All', shortcut: 'Ctrl+A', enabled: false, onSelect: a:onSelectAll);
		findItem: IdeMenus:action(label: 'Find', shortcut: 'Ctrl+F', enabled: false, onSelect: a:onFind);
		replaceItem: IdeMenus:action(label: 'Replace', shortcut: 'Ctrl+R', enabled: false, onSelect: a:onReplace);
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
		return editMenu;
	}

	local Function of MenuEntry is buildViewMenu(IdeMenuActions is a){
		wrapItem: IdeMenus:toggle(label: 'Word Wrap', checked: false, onSelect: a:onToggleWrap);
		lineNumsItem: IdeMenus:toggle(label: 'Line Numbers', checked: true, onSelect: a:onToggleLineNums);
		monoItem: IdeMenus:toggle(label: 'Monospace', checked: true, onSelect: a:onToggleMono);
		viewMenu: MenuEntry(
			label: 'View',
			shortcut: 'Alt+V',
			enabled: false,
			visible: false,
			children: Array([wrapItem, lineNumsItem, monoItem])
		);
		return viewMenu;
	}

	local Function of MenuEntry is buildRunMenu(IdeMenuActions is a){
		return MenuEntry(
			label: 'Run',
			shortcut: 'Alt+R',
			children: Array([
				IdeMenus:action(label: 'Run', shortcut: 'F5', onSelect: a:onRun),
				IdeMenus:action(label: 'Build', shortcut: 'Ctrl+B', onSelect: a:onBuild),
				IdeMenus:action(label: 'Test', onSelect: a:onTest),
				IdeMenus:action(label: 'Lint', onSelect: a:onLint),
				IdeMenus:action(label: 'Clean', onSelect: a:onClean),
				IdeMenus:separator(),
				IdeMenus:action(label: 'Edit Run Configurations...', onSelect: a:onEditRunConfigs),
				IdeMenus:action(label: 'New Terminal', onSelect: a:onNewTerminal)
			])
		);
	}

	local Function of MenuEntry is buildDebugMenu(IdeMenuActions is a){
		return MenuEntry(
			label: 'Debug',
			shortcut: 'Alt+D',
			children: Array([
				IdeMenus:action(label: 'Start Debugging', shortcut: 'Shift+F9', onSelect: a:onDebug),
				IdeMenus:separator(),
				IdeMenus:action(label: 'Continue', shortcut: 'F9', onSelect: a:onDebugContinue),
				IdeMenus:action(label: 'Step Over', shortcut: 'F10', onSelect: a:onDebugStepOver),
				IdeMenus:action(label: 'Step Into', shortcut: 'F11', onSelect: a:onDebugStepIn),
				IdeMenus:action(label: 'Step Out', shortcut: 'Shift+F11', onSelect: a:onDebugStepOut),
				IdeMenus:separator(),
				IdeMenus:action(label: 'Stop Debugging', shortcut: 'Shift+F5', onSelect: a:onDebugStop)
			])
		);
	}

	## Builds the full top-level menu bar entries from [openRecentMenu], [toolsItems], and [actions].
	Function of Array of MenuEntry is buildMenus(
		MenuEntry is openRecentMenu,
		Array of MenuEntry is toolsItems,
		IdeMenuActions is actions
	){
		local MenuEntry is fileMenu: buildFileMenu(openRecentMenu: openRecentMenu, a: actions);
		local MenuEntry is eMenu: buildEditMenu(a: actions);
		local MenuEntry is vMenu: buildViewMenu(a: actions);
		local MenuEntry is rMenu: buildRunMenu(a: actions);
		local MenuEntry is dMenu: buildDebugMenu(a: actions);
		local MenuEntry is toolsMenu: (label: 'Tools', shortcut: 'Alt+T', children: toolsItems);
		local MenuEntry is helpMenu: (
			label: 'Help',
			shortcut: 'Alt+H',
			children: Array([IdeMenus:action(label: 'About Specifide', onSelect: actions:onAbout)])
		);
		return Array([fileMenu, eMenu, vMenu, rMenu, dMenu, toolsMenu, helpMenu]);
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
