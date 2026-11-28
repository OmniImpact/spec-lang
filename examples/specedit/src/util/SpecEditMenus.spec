#! Package specedit:util
#! Concise factory helpers for SpecEdit menu bars, toggles, and context-menu items.

Class is SpecEditMenus{
	replace [String] is namespace: ['specedit', 'util'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', 'menu', MenuConfig],
		['base', 'scrap', 'menu', MenuItemConfig],
		['base', 'scrap', 'menu', MenuItemKind],
		['base', 'scrap', 'toolbar', ToolbarConfig],
		['specedit', 'util', EditorIcons],
		['specedit', 'util', SpecEditStrings]
	];

	## Returns a placeholder [MenuItemConfig] for class field initialization.
	held Function of MenuItemConfig is emptyItem(){
		return MenuItemConfig(id: '', label: '');
	}

	## Returns a placeholder [MenuConfig] for class field initialization.
	held Function of MenuConfig is emptyMenu(){
		return MenuConfig(id: '', label: '');
	}

	## Returns an empty [ToolbarConfig] placeholder for class field initialization.
	held Function of ToolbarConfig is emptyToolbar(){
		return ToolbarConfig();
	}

	## Builds a standard clickable [MenuItemConfig].
	held Function of MenuItemConfig is action(
		String is id,
		String is label,
		String is iconSvg: '',
		Boolean is enabled: true,
		Function is onClick: local Function(){}
	){
		return MenuItemConfig(id: id, label: label, iconSvg: iconSvg, enabled: enabled, onClick: onClick);
	}

	## Builds a menu separator [MenuItemConfig].
	held Function of MenuItemConfig is separator(){
		return MenuItemConfig(id: '__sep__', label: '', enabled: false, kind: MenuItemKind:SEPARATOR);
	}

	## Builds a checkable toggle [MenuItemConfig].
	held Function of MenuItemConfig is toggle(
		String is id,
		String is label,
		Boolean is checked: false,
		Function is onClick: local Function(){}
	){
		return MenuItemConfig(id: id, label: label, checked: checked, kind: MenuItemKind:TOGGLE, onClick: onClick);
	}

	## Builds a checkable radio [MenuItemConfig].
	held Function of MenuItemConfig is radio(
		String is id,
		String is label,
		Boolean is checked: false,
		Function is onClick: local Function(){}
	){
		return MenuItemConfig(id: id, label: label, checked: checked, kind: MenuItemKind:RADIO, onClick: onClick);
	}

	## Builds a top-level [MenuConfig] containing [items].
	held Function of MenuConfig is menu(
		String is id,
		String is label,
		Boolean is visible: true,
		Array of MenuItemConfig is items: Array()
	){
		return MenuConfig(id: id, label: label, visible: visible, items: items);
	}

	## Builds a [ToolbarConfig] from [menus] and optional [heightPt].
	held Function of ToolbarConfig is toolbar(
		Array of MenuConfig is menus: Array(),
		Float is heightPt: 0.0
	){
		return ToolbarConfig(menus: menus, heightPt: heightPt);
	}

	held Function of MenuItemConfig is newDoc(String is iconSvg: '', Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_NEW_ID, label: SpecEditStrings:ITEM_NEW_LABEL, iconSvg: iconSvg, onClick: onClick);
	}

	held Function of MenuItemConfig is open(String is iconSvg: '', Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_OPEN_ID, label: SpecEditStrings:ITEM_OPEN_LABEL, iconSvg: iconSvg, onClick: onClick);
	}

	held Function of MenuItemConfig is save(String is iconSvg: '', Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_SAVE_ID, label: SpecEditStrings:ITEM_SAVE_LABEL, iconSvg: iconSvg, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is saveAs(String is iconSvg: '', Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_SAVE_AS_ID, label: SpecEditStrings:ITEM_SAVE_AS_LABEL, iconSvg: iconSvg, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is settings(String is iconSvg: '', Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_SETTINGS_ID, label: SpecEditStrings:ITEM_SETTINGS_LABEL, iconSvg: iconSvg, onClick: onClick);
	}

	held Function of MenuItemConfig is quit(String is iconSvg: '', Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_QUIT_ID, label: SpecEditStrings:ITEM_QUIT_LABEL, iconSvg: iconSvg, onClick: onClick);
	}

	held Function of MenuItemConfig is undo(Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_UNDO_ID, label: SpecEditStrings:ITEM_UNDO_LABEL, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is redo(Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_REDO_ID, label: SpecEditStrings:ITEM_REDO_LABEL, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is undoHistory(Boolean is checked: false, Function is onClick: local Function(){}){
		return SpecEditMenus:toggle(id: SpecEditStrings:ITEM_UNDO_HISTORY_ID, label: SpecEditStrings:ITEM_UNDO_HISTORY_LABEL, checked: checked, onClick: onClick);
	}

	held Function of MenuItemConfig is copy(String is iconSvg: '', Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_COPY_ID, label: SpecEditStrings:ITEM_COPY_LABEL, iconSvg: iconSvg, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is cut(String is iconSvg: '', Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_CUT_ID, label: SpecEditStrings:ITEM_CUT_LABEL, iconSvg: iconSvg, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is paste(String is iconSvg: '', Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_PASTE_ID, label: SpecEditStrings:ITEM_PASTE_LABEL, iconSvg: iconSvg, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is selectAll(String is iconSvg: '', Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_SELECT_ALL_ID, label: SpecEditStrings:ITEM_SELECT_ALL_LABEL, iconSvg: iconSvg, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is wrap(Boolean is checked: false, Function is onClick: local Function(){}){
		return SpecEditMenus:toggle(id: SpecEditStrings:ITEM_WRAP_ID, label: SpecEditStrings:ITEM_WRAP_LABEL, checked: checked, onClick: onClick);
	}

	held Function of MenuItemConfig is lineNums(Boolean is checked: false, Function is onClick: local Function(){}){
		return SpecEditMenus:toggle(id: SpecEditStrings:ITEM_LINE_NUMS_ID, label: SpecEditStrings:ITEM_LINE_NUMS_LABEL, checked: checked, onClick: onClick);
	}

	held Function of MenuItemConfig is monospace(Boolean is checked: false, Function is onClick: local Function(){}){
		return SpecEditMenus:toggle(id: SpecEditStrings:ITEM_MONOSPACE_ID, label: SpecEditStrings:ITEM_MONOSPACE_LABEL, checked: checked, onClick: onClick);
	}

	held Function of MenuItemConfig is fileTree(Boolean is checked: false, Function is onClick: local Function(){}){
		return SpecEditMenus:toggle(id: SpecEditStrings:ITEM_FILE_TREE_ID, label: SpecEditStrings:ITEM_FILE_TREE_LABEL, checked: checked, onClick: onClick);
	}

	held Function of MenuItemConfig is about(String is iconSvg: '', Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_ABOUT_ID, label: SpecEditStrings:ITEM_ABOUT_LABEL, iconSvg: iconSvg, onClick: onClick);
	}

	held Function of MenuItemConfig is closeOthers(Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_CLOSE_OTHERS_ID, label: SpecEditStrings:ITEM_CLOSE_OTHERS_LABEL, enabled: enabled, onClick: onClick);
	}

	held Function of MenuItemConfig is closeAll(Boolean is enabled: false, Function is onClick: local Function(){}){
		return SpecEditMenus:action(id: SpecEditStrings:ITEM_CLOSE_ALL_ID, label: SpecEditStrings:ITEM_CLOSE_ALL_LABEL, enabled: enabled, onClick: onClick);
	}

	## Builds the File menu with New, Open, Save, Save As, Settings, and Quit items.
	held Function of MenuConfig is fileMenu(
		EditorIcons is icons,
		MenuItemConfig is saveItem,
		MenuItemConfig is saveAsItem,
		Function is onNew,
		Function is onOpen,
		Function is onSettings,
		Function is onQuit
	){
		return SpecEditMenus:menu(
			id: SpecEditStrings:MENU_FILE_ID,
			label: SpecEditStrings:MENU_FILE_LABEL,
			items: Array([
				SpecEditMenus:newDoc(iconSvg: icons:fileNew, onClick: onNew),
				SpecEditMenus:open(iconSvg: icons:fileOpen, onClick: onOpen),
				saveItem,
				saveAsItem,
				SpecEditMenus:settings(iconSvg: icons:settings, onClick: onSettings),
				SpecEditMenus:quit(iconSvg: icons:quit, onClick: onQuit)
			])
		);
	}

	## Builds the Edit menu from pre-bound undo/history and clipboard/selection items.
	held Function of MenuConfig is editMenu(
		Boolean is visible,
		MenuItemConfig is undoItem,
		MenuItemConfig is redoItem,
		MenuItemConfig is undoHistoryItem,
		MenuItemConfig is copyItem,
		MenuItemConfig is cutItem,
		MenuItemConfig is pasteItem,
		MenuItemConfig is selectAllItem
	){
		return SpecEditMenus:menu(
			id: SpecEditStrings:MENU_EDIT_ID,
			label: SpecEditStrings:MENU_EDIT_LABEL,
			visible: visible,
			items: Array([undoItem, redoItem, undoHistoryItem, SpecEditMenus:separator(), copyItem, cutItem, pasteItem, selectAllItem])
		);
	}

	## Builds the View menu from pre-bound editor toggle items.
	held Function of MenuConfig is viewMenu(
		Boolean is visible,
		MenuItemConfig is wrapItem,
		MenuItemConfig is lineNumsItem,
		MenuItemConfig is monospaceItem,
		MenuItemConfig is fileTreeItem
	){
		return SpecEditMenus:menu(
			id: SpecEditStrings:MENU_VIEW_ID,
			label: SpecEditStrings:MENU_VIEW_LABEL,
			visible: visible,
			items: Array([wrapItem, lineNumsItem, monospaceItem, fileTreeItem])
		);
	}

	## Builds the Help menu containing the About item.
	held Function of MenuConfig is helpMenu(EditorIcons is icons, Function is onAbout){
		return SpecEditMenus:menu(
			id: SpecEditStrings:MENU_HELP_ID,
			label: SpecEditStrings:MENU_HELP_LABEL,
			items: Array([
				SpecEditMenus:about(iconSvg: icons:infoAbout, onClick: onAbout)
			])
		);
	}
}
