#! Package specedit:coordinator:interfaces
#! Outbound port interface implemented by [EditorHostAdapter] for low-level buffer/chrome operations.

Interface is IEditorHost{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, Theme]],
		['base', 'scrap', [MenuEntry, UndoHistory]],
		['specedit', 'coordinator', FindReplaceCoordinator]
	];

	## Updates the set of dirty file paths highlighted in the workspace file tree.
	Function is onDirtyPathsChanged(Array of String is paths);

	## Refreshes open nodes in the workspace file tree.
	Function is onFileTreeRefresh();

	## Matches the workspace file tree root to the closest pinned location for [path].
	Function is onMatchFileTreeToDocument(String is path);

	## Replaces the active undo history instance in the code editor widget.
	Function is onUndoHistoryChanged(UndoHistory is next);

	## Updates the maximum undo history depth in the code editor widget.
	Function is onUndoLimitChanged(Int is limit);

	## Restores the code editor buffer to the specified undo history index.
	Function is onRestoreHistoryIndex(Int is index);

	## Binds the editor buffer target to [frCoord] so matching and replacement run in the Coordinator.
	Function is bindFindReplace(FindReplaceCoordinator is frCoord);

	## Opens a context menu at ([x], [y]) with [items].
	Function is onContextMenu(Int is x, Int is y, Array of MenuEntry is items);

	## Editor clipboard, selection, and jump actions.
	Function is onUndo();
	Function is onRedo();
	Function is onCopy();
	Function is onCut();
	Function is onPaste();
	Function is onSelectAll();
	Function is onJumpToLocation(Int is line, Int is col, Int is length);

	## Theme, layout, and lifecycle callbacks driven by the Coordinator.
	Function is onThemeChanged(Theme is theme, Boolean is markDirty);
	Function is onFileTreeDirtyLayout();
	Function of String is activeFileTreeDir();
	Function of Boolean is onDispatchUiEvent(InputEvent is ev);
	Function is onMarkInputHandled();
	Function is onViewportResized(Int is w, Int is h);
	Function is onRequestUiRedraw();
	Function is onRequestStop();

	## Editor capability queries used to update menu enabled states.
	Function of Boolean is canUndo();
	Function of Boolean is canRedo();
	Function of Boolean is canCopy();
	Function of Boolean is canPaste();
}

Class of IEditorHost is NoOpEditorHost{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	replace Function is onDirtyPathsChanged(Array of String is _paths){}
	replace Function is onFileTreeRefresh(){}
	replace Function is onMatchFileTreeToDocument(String is _path){}
	replace Function is onUndoHistoryChanged(UndoHistory is _next){}
	replace Function is onUndoLimitChanged(Int is _limit){}
	replace Function is onRestoreHistoryIndex(Int is _index){}
	replace Function is bindFindReplace(FindReplaceCoordinator is _frCoord){}
	replace Function is onContextMenu(Int is _x, Int is _y, Array of MenuEntry is _items){}
	replace Function is onUndo(){}
	replace Function is onRedo(){}
	replace Function is onCopy(){}
	replace Function is onCut(){}
	replace Function is onPaste(){}
	replace Function is onSelectAll(){}
	replace Function is onJumpToLocation(Int is _line, Int is _col, Int is _length){}
	replace Function is onThemeChanged(Theme is _theme, Boolean is _markDirty){}
	replace Function is onFileTreeDirtyLayout(){}
	replace Function of String is activeFileTreeDir(){ return ''; }
	replace Function of Boolean is onDispatchUiEvent(InputEvent is _ev){ return false; }
	replace Function is onMarkInputHandled(){}
	replace Function is onViewportResized(Int is _w, Int is _h){}
	replace Function is onRequestUiRedraw(){}
	replace Function is onRequestStop(){}
	replace Function of Boolean is canUndo(){ return false; }
	replace Function of Boolean is canRedo(){ return false; }
	replace Function of Boolean is canCopy(){ return false; }
	replace Function of Boolean is canPaste(){ return false; }
}
