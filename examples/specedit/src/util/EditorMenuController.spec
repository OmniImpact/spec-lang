#! Package specedit:util
#! Builds and synchronizes the top-level File, Edit, View, and Help menus for [EditorView] and [EditorHostAdapter].

Class is EditorMenuController{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', MenuEntry],
		['specedit', 'util', SpecEditMenus]
	];

	MenuEntry is editMenu: SpecEditMenus:emptyItem();
	MenuEntry is viewMenu: SpecEditMenus:emptyItem();
	MenuEntry is saveItem: SpecEditMenus:emptyItem();
	MenuEntry is saveAsItem: SpecEditMenus:emptyItem();
	MenuEntry is undoItem: SpecEditMenus:emptyItem();
	MenuEntry is redoItem: SpecEditMenus:emptyItem();
	MenuEntry is undoHistoryItem: SpecEditMenus:emptyItem();
	MenuEntry is cutItem: SpecEditMenus:emptyItem();
	MenuEntry is copyItem: SpecEditMenus:emptyItem();
	MenuEntry is pasteItem: SpecEditMenus:emptyItem();
	MenuEntry is selectAllItem: SpecEditMenus:emptyItem();
	MenuEntry is findItem: SpecEditMenus:emptyItem();
	MenuEntry is replaceItem: SpecEditMenus:emptyItem();
	MenuEntry is wrapItem: SpecEditMenus:emptyItem();
	MenuEntry is lineNumsItem: SpecEditMenus:emptyItem();
	MenuEntry is monospaceItem: SpecEditMenus:emptyItem();
	MenuEntry is fileTreeItem: SpecEditMenus:emptyItem();

	## Builds the full menu bar tree wired to [EditorViewModel] command callbacks.
	Function of Array of MenuEntry is buildMenus(
		Boolean is undoHistoryOpen,
		Boolean is wrapChecked,
		Boolean is lineNumsChecked,
		Boolean is monoChecked,
		Boolean is fileTreeChecked,
		Function is onNew,
		Function is onOpen,
		Function is onSearchFiles,
		Function is onSave,
		Function is onSaveAs,
		Function is onSettings,
		Function is onQuit,
		Function is onUndo,
		Function is onRedo,
		Function is onUndoHistory,
		Function is onCopy,
		Function is onCut,
		Function is onPaste,
		Function is onSelectAll,
		Function is onFind,
		Function is onReplace,
		Function is onToggleWrap,
		Function is onToggleLineNums,
		Function is onToggleMono,
		Function is onToggleFileTree,
		Function is onAbout
	){
		saveItem: SpecEditMenus:save(onSelect: onSave);
		saveAsItem: SpecEditMenus:saveAs(onSelect: onSaveAs);
		undoItem: SpecEditMenus:undo(onSelect: onUndo);
		redoItem: SpecEditMenus:redo(onSelect: onRedo);
		undoHistoryItem: SpecEditMenus:undoHistory(checked: undoHistoryOpen, onSelect: onUndoHistory);
		copyItem: SpecEditMenus:copy(onSelect: onCopy);
		cutItem: SpecEditMenus:cut(onSelect: onCut);
		pasteItem: SpecEditMenus:paste(onSelect: onPaste);
		selectAllItem: SpecEditMenus:selectAll(onSelect: onSelectAll);
		findItem: SpecEditMenus:find(onSelect: onFind);
		replaceItem: SpecEditMenus:replace(onSelect: onReplace);
		wrapItem: SpecEditMenus:wrap(checked: wrapChecked, onSelect: onToggleWrap);
		lineNumsItem: SpecEditMenus:lineNums(checked: lineNumsChecked, onSelect: onToggleLineNums);
		monospaceItem: SpecEditMenus:monospace(checked: monoChecked, onSelect: onToggleMono);
		fileTreeItem: SpecEditMenus:fileTree(checked: fileTreeChecked, onSelect: onToggleFileTree);

		editMenu: SpecEditMenus:editMenu(
			undoItem: undoItem,
			redoItem: redoItem,
			undoHistoryItem: undoHistoryItem,
			copyItem: copyItem,
			cutItem: cutItem,
			pasteItem: pasteItem,
			selectAllItem: selectAllItem,
			findItem: findItem,
			replaceItem: replaceItem
		);
		viewMenu: SpecEditMenus:viewMenu(
			wrapItem: wrapItem,
			lineNumsItem: lineNumsItem,
			monospaceItem: monospaceItem,
			fileTreeItem: fileTreeItem
		);

		return Array([
			SpecEditMenus:fileMenu(
				saveItem: saveItem,
				saveAsItem: saveAsItem,
				onNew: onNew,
				onOpen: onOpen,
				onSearchFiles: onSearchFiles,
				onSettings: onSettings,
				onQuit: onQuit
			),
			editMenu,
			viewMenu,
			SpecEditMenus:helpMenu(onAbout: onAbout)
		]);
	}

	## Synchronizes menu item visibility and enabled/checked states from the active document and host capabilities.
	Function is refresh(
		Boolean is hasDoc,
		Boolean is dirty,
		Boolean is writable,
		Boolean is hasText,
		Boolean is undoHistoryOpen,
		Boolean is wrapChecked,
		Boolean is lineNumsChecked,
		Boolean is monoChecked,
		Boolean is fileTreeChecked,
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
		findItem:enabled: hasDoc;
		replaceItem:enabled: writable;
		undoHistoryItem:checked: undoHistoryOpen;
		wrapItem:checked: wrapChecked;
		lineNumsItem:checked: lineNumsChecked;
		monospaceItem:checked: monoChecked;
		fileTreeItem:checked: fileTreeChecked;
		cutItem:enabled: hasSel && writable;
		copyItem:enabled: hasSel;
		pasteItem:enabled: hasClip;
		selectAllItem:enabled: hasDoc && hasText;
	}
}
