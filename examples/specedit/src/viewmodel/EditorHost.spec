#! Package specedit:viewmodel
#! Interface contract implemented by the editor view to handle host callbacks and editor actions from [EditorViewModel].

Class is EditorHost{
	replace [String] is namespace: ['specedit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', [MenuEntry, UndoHistory]]
	];

	## Updates the tab strip titles and active tab index.
	Function is onTabsChanged(Array of String is labels, Int is selectedIdx);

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

	## Resolves the display name of the syntax highlighter for [langOverride] and [path].
	Function of String is syntaxName(String is langOverride, String is path);

	## Returns registered syntax highlighter language IDs.
	Function of Array of String is syntaxIds();

	## Returns registered syntax highlighter display names.
	Function of Array of String is syntaxNames();

	## Opens a context menu at ([x], [y]) with [items].
	Function is onContextMenu(Int is x, Int is y, Array of MenuEntry is items);

	## Editor clipboard, selection, and undo-history actions.
	Function is onUndo();
	Function is onRedo();
	Function is onToggleUndoHistory();
	Function is onRefreshUndoHistory();
	Function is onCopy();
	Function is onCut();
	Function is onPaste();
	Function is onSelectAll();
	Function is onFind();
	Function is onReplace();
	Function is onFindNext();
	Function is onFindPrev();
	Function is onFileSearch();
	Function is onJumpToLocation(Int is line, Int is col, Int is length);

	## Editor capability queries used to update menu enabled states.
	Function of Boolean is canUndo();
	Function of Boolean is canRedo();
	Function of Boolean is canCopy();
	Function of Boolean is canPaste();
}
