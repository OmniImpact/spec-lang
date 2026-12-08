#! Package specedit:viewmodel
#! Slim interface contract implemented by the editor view shell for low-level buffer/chrome operations.

Class is EditorHost{
	replace [String] is namespace: ['specedit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, Theme]],
		['base', 'scrap', [MenuEntry, UndoHistory]],
		['specedit', 'viewmodel', FindReplaceViewModel]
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

	## Binds the editor buffer target to [frVm] so matching and replacement run in the ViewModel.
	Function is bindFindReplace(FindReplaceViewModel is frVm);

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

	## Theme, layout, and lifecycle callbacks driven by the ViewModel.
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
