#! Package specedit:util
#! Concise factory helpers for SpecEdit [MenuBar] entries and menus.

Class is SpecEditMenus{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['specedit', 'util', SpecEditStrings]
	];

	## Returns a placeholder [MenuEntry] for class field initialization.
	held Function of MenuEntry is emptyItem(){
		return MenuEntry(label: '');
	}

	## Builds a standard clickable [MenuEntry].
	held Function of MenuEntry is action(
		String is label,
		String is shortcut: '',
		Boolean is enabled: true,
		Function is onSelect: local Function(){}
	){
		return MenuEntry(label: label, shortcut: shortcut, enabled: enabled, onSelect: onSelect);
	}

	## Builds a menu separator [MenuEntry].
	held Function of MenuEntry is separator(){
		return MenuEntry(kind: MenuEntryKind:SEPARATOR);
	}

	## Builds a checkable toggle [MenuEntry].
	held Function of MenuEntry is toggle(
		String is label,
		Boolean is checked: false,
		String is shortcut: '',
		Function is onSelect: local Function(){}
	){
		return MenuEntry(label: label, kind: MenuEntryKind:TOGGLE, checked: checked, shortcut: shortcut, onSelect: onSelect);
	}

	## Builds a checkable radio [MenuEntry].
	held Function of MenuEntry is radio(
		String is label,
		Boolean is checked: false,
		Function is onSelect: local Function(){}
	){
		return MenuEntry(label: label, kind: MenuEntryKind:RADIO, checked: checked, onSelect: onSelect);
	}

	## Builds a top-level [MenuEntry] menu containing [items].
	held Function of MenuEntry is menu(
		String is label,
		String is shortcut: '',
		Array of MenuEntry is items: Array()
	){
		return MenuEntry(label: label, shortcut: shortcut, children: items);
	}

	held Function of MenuEntry is newDoc(Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_NEW_LABEL, shortcut: 'Ctrl+N', onSelect: onSelect);
	}

	held Function of MenuEntry is open(Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_OPEN_LABEL, shortcut: 'Ctrl+O', onSelect: onSelect);
	}

	held Function of MenuEntry is searchFiles(Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_SEARCH_FILES_LABEL, shortcut: 'Ctrl+Shift+F', onSelect: onSelect);
	}

	held Function of MenuEntry is save(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_SAVE_LABEL, shortcut: 'Ctrl+S', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is saveAs(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_SAVE_AS_LABEL, shortcut: 'Ctrl+Shift+S', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is settings(Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_SETTINGS_LABEL, onSelect: onSelect);
	}

	held Function of MenuEntry is quit(Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_QUIT_LABEL, shortcut: 'Ctrl+Q', onSelect: onSelect);
	}

	held Function of MenuEntry is undo(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_UNDO_LABEL, shortcut: 'Ctrl+Z', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is redo(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_REDO_LABEL, shortcut: 'Ctrl+Y', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is undoHistory(Boolean is checked: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:toggle(label: SpecEditStrings:ITEM_UNDO_HISTORY_LABEL, checked: checked, onSelect: onSelect);
	}

	held Function of MenuEntry is copy(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_COPY_LABEL, shortcut: 'Ctrl+C', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is cut(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_CUT_LABEL, shortcut: 'Ctrl+X', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is paste(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_PASTE_LABEL, shortcut: 'Ctrl+V', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is selectAll(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_SELECT_ALL_LABEL, shortcut: 'Ctrl+A', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is find(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_FIND_LABEL, shortcut: 'Ctrl+F', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is replace(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_REPLACE_LABEL, shortcut: 'Ctrl+R', enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is wrap(Boolean is checked: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:toggle(label: SpecEditStrings:ITEM_WRAP_LABEL, checked: checked, onSelect: onSelect);
	}

	held Function of MenuEntry is lineNums(Boolean is checked: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:toggle(label: SpecEditStrings:ITEM_LINE_NUMS_LABEL, checked: checked, onSelect: onSelect);
	}

	held Function of MenuEntry is monospace(Boolean is checked: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:toggle(label: SpecEditStrings:ITEM_MONOSPACE_LABEL, checked: checked, onSelect: onSelect);
	}

	held Function of MenuEntry is fileTree(Boolean is checked: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:toggle(label: SpecEditStrings:ITEM_FILE_TREE_LABEL, checked: checked, onSelect: onSelect);
	}

	held Function of MenuEntry is about(Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_ABOUT_LABEL, onSelect: onSelect);
	}

	held Function of MenuEntry is closeOthers(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_CLOSE_OTHERS_LABEL, enabled: enabled, onSelect: onSelect);
	}

	held Function of MenuEntry is closeAll(Boolean is enabled: false, Function is onSelect: local Function(){}){
		return SpecEditMenus:action(label: SpecEditStrings:ITEM_CLOSE_ALL_LABEL, enabled: enabled, onSelect: onSelect);
	}

	## Builds the File menu with New, Open, Search in Files, Save, Save As, Settings, and Quit items.
	held Function of MenuEntry is fileMenu(
		MenuEntry is saveItem,
		MenuEntry is saveAsItem,
		Function is onNew,
		Function is onOpen,
		Function is onSearchFiles,
		Function is onSettings,
		Function is onQuit
	){
		return SpecEditMenus:menu(
			label: SpecEditStrings:MENU_FILE_LABEL,
			shortcut: 'Alt+F',
			items: Array([
				SpecEditMenus:newDoc(onSelect: onNew),
				SpecEditMenus:open(onSelect: onOpen),
				SpecEditMenus:searchFiles(onSelect: onSearchFiles),
				saveItem,
				saveAsItem,
				SpecEditMenus:separator(),
				SpecEditMenus:settings(onSelect: onSettings),
				SpecEditMenus:quit(onSelect: onQuit)
			])
		);
	}

	## Builds the Edit menu from pre-bound undo/history, clipboard/selection, and find/replace items.
	held Function of MenuEntry is editMenu(
		MenuEntry is undoItem,
		MenuEntry is redoItem,
		MenuEntry is undoHistoryItem,
		MenuEntry is copyItem,
		MenuEntry is cutItem,
		MenuEntry is pasteItem,
		MenuEntry is selectAllItem,
		MenuEntry is findItem,
		MenuEntry is replaceItem
	){
		return SpecEditMenus:menu(
			label: SpecEditStrings:MENU_EDIT_LABEL,
			shortcut: 'Alt+E',
			items: Array([
				undoItem,
				redoItem,
				undoHistoryItem,
				SpecEditMenus:separator(),
				copyItem,
				cutItem,
				pasteItem,
				selectAllItem,
				SpecEditMenus:separator(),
				findItem,
				replaceItem
			])
		);
	}

	## Builds the View menu from pre-bound editor toggle items.
	held Function of MenuEntry is viewMenu(
		MenuEntry is wrapItem,
		MenuEntry is lineNumsItem,
		MenuEntry is monospaceItem,
		MenuEntry is fileTreeItem
	){
		return SpecEditMenus:menu(
			label: SpecEditStrings:MENU_VIEW_LABEL,
			shortcut: 'Alt+V',
			items: Array([wrapItem, lineNumsItem, monospaceItem, fileTreeItem])
		);
	}

	## Builds the Help menu containing the About item.
	held Function of MenuEntry is helpMenu(Function is onAbout){
		return SpecEditMenus:menu(
			label: SpecEditStrings:MENU_HELP_LABEL,
			shortcut: 'Alt+H',
			items: Array([
				SpecEditMenus:about(onSelect: onAbout)
			])
		);
	}
}
