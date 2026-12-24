#! Package specedit:coordinator:interfaces
#! Outbound port interface implemented by [EditorHostAdapter] for low-level buffer/chrome operations.

Interface is IEditorHost{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset]
	];

	## Updates the set of dirty file paths highlighted in the workspace file tree.
	Function is onDirtyPathsChanged(Array of String is paths);

	## Refreshes open nodes in the workspace file tree.
	Function is onFileTreeRefresh();

	## Matches the workspace file tree root to the closest pinned location for [path].
	Function is onMatchFileTreeToDocument(String is path);

	## Per-document undo history lifecycle and query hooks.
	Function is onDocHistoryAdded(Int is limit);
	Function is onDocHistoryActivated(Int is index, Int is limit);
	Function is onDocHistoryReplaced(Int is index, Int is limit);
	Function is onDocHistoryReordered(Int is fromIdx, Int is toIdx);
	Function is onDocHistoryRemoved(Int is index);
	Function is onDocHistoryKeptOnly(Int is keepIndex);
	Function is onDocHistoriesCleared(Int is limit);
	Function is onUndoLimitChanged(Int is limit);
	Function is onRestoreHistoryIndex(Int is index);
	Function of Int is undoCursor();
	Function of Int is undoOpCount();
	Function of Int is undoOpTimestampMs(Int is index);
	Function of String is undoOpChangeType(Int is index);
	Function of String is undoOpSummary(Int is index);

	## Editor buffer queries and highlight/selection commands for Find & Replace.
	Function of Int is editorLineCount();
	Function of String is editorLineText(Int is index);
	Function of Int is editorCursorLine();
	Function of Int is editorCursorCol();
	Function of Boolean is isDarkTheme();
	Function is clearInlineHighlights();
	Function is addInlineHighlight(Int is startLine, Int is startCol, Int is endLine, Int is endCol, Int is r, Int is g, Int is b, Int is a);
	Function is selectRange(Int is startLine, Int is startCol, Int is endLine, Int is endCol);
	Function is replaceRange(Int is startLine, Int is startCol, Int is endLine, Int is endCol, String is replacement);
	Function is focusEditor(Boolean is focused);

	## Opens tab or editor context menus at ([x], [y]).
	Function is onTabContextMenu(
		Int is x,
		Int is y,
		Boolean is closeOthersEnabled,
		Boolean is closeAllEnabled,
		Function is onCloseOthers,
		Function is onCloseAll
	);
	Function is onEditorContextMenu(
		Int is x,
		Int is y,
		Boolean is cutEnabled,
		Boolean is copyEnabled,
		Boolean is pasteEnabled,
		Function is onCut,
		Function is onCopy,
		Function is onPaste
	);

	## Synchronizes top-level menu bar enabled/checked states.
	Function is onMenuStateChanged(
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
	);

	## Syntax highlighter metadata queries.
	Function of Array of String is syntaxIds();
	Function of Array of String is syntaxNames();
	Function of String is resolveSyntaxDisplayName(String is langOverride, String is path);

	## Editor clipboard, selection, and jump actions.
	Function is onUndo();
	Function is onRedo();
	Function is onCopy();
	Function is onCut();
	Function is onPaste();
	Function is onSelectAll();
	Function is onJumpToLocation(Int is line, Int is col, Int is length);
	Function is setHighlightLine(Int is line);
	Function is clearHighlightLine();

	## Theme, layout, and lifecycle callbacks driven by the Coordinator.
	Function is onThemeChanged(ThemePreset is preset, Float is baseTextPt, Float is uiScaleFactor, Boolean is markDirty);
	Function is onFileTreeDirtyLayout();
	Function of String is activeFileTreeDir();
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
	replace Function is onDocHistoryAdded(Int is _limit){}
	replace Function is onDocHistoryActivated(Int is _index, Int is _limit){}
	replace Function is onDocHistoryReplaced(Int is _index, Int is _limit){}
	replace Function is onDocHistoryReordered(Int is _fromIdx, Int is _toIdx){}
	replace Function is onDocHistoryRemoved(Int is _index){}
	replace Function is onDocHistoryKeptOnly(Int is _keepIndex){}
	replace Function is onDocHistoriesCleared(Int is _limit){}
	replace Function of Int is undoCursor(){ return -1; }
	replace Function of Int is undoOpCount(){ return 0; }
	replace Function of Int is undoOpTimestampMs(Int is _index){ return 0; }
	replace Function of String is undoOpChangeType(Int is _index){ return ''; }
	replace Function of String is undoOpSummary(Int is _index){ return ''; }
	replace Function is onUndoLimitChanged(Int is _limit){}
	replace Function is onRestoreHistoryIndex(Int is _index){}
	replace Function of Int is editorLineCount(){ return 0; }
	replace Function of String is editorLineText(Int is _index){ return ''; }
	replace Function of Int is editorCursorLine(){ return 0; }
	replace Function of Int is editorCursorCol(){ return 0; }
	replace Function of Boolean is isDarkTheme(){ return true; }
	replace Function is clearInlineHighlights(){}
	replace Function is addInlineHighlight(Int is _sl, Int is _sc, Int is _el, Int is _ec, Int is _r, Int is _g, Int is _b, Int is _a){}
	replace Function is selectRange(Int is _sl, Int is _sc, Int is _el, Int is _ec){}
	replace Function is replaceRange(Int is _sl, Int is _sc, Int is _el, Int is _ec, String is _rep){}
	replace Function is focusEditor(Boolean is _focused){}
	replace Function is onTabContextMenu(
		Int is _x,
		Int is _y,
		Boolean is _closeOthers,
		Boolean is _closeAll,
		Function is _onCloseOthers,
		Function is _onCloseAll
	){}
	replace Function is onEditorContextMenu(
		Int is _x,
		Int is _y,
		Boolean is _cut,
		Boolean is _copy,
		Boolean is _paste,
		Function is _onCut,
		Function is _onCopy,
		Function is _onPaste
	){}
	replace Function is onMenuStateChanged(
		Boolean is _hasDoc,
		Boolean is _dirty,
		Boolean is _writable,
		Boolean is _hasText,
		Boolean is _undoHistoryOpen,
		Boolean is _wrapChecked,
		Boolean is _lineNumsChecked,
		Boolean is _monoChecked,
		Boolean is _fileTreeChecked,
		Boolean is _hasUndo,
		Boolean is _hasRedo,
		Boolean is _hasSel,
		Boolean is _hasClip
	){}
	replace Function of Array of String is syntaxIds(){ return Array(); }
	replace Function of Array of String is syntaxNames(){ return Array(); }
	replace Function of String is resolveSyntaxDisplayName(String is _langOverride, String is _path){ return 'Plain Text'; }
	replace Function is onUndo(){}
	replace Function is onRedo(){}
	replace Function is onCopy(){}
	replace Function is onCut(){}
	replace Function is onPaste(){}
	replace Function is onSelectAll(){}
	replace Function is onJumpToLocation(Int is _line, Int is _col, Int is _length){}
	replace Function is setHighlightLine(Int is _line){}
	replace Function is clearHighlightLine(){}
	replace Function is onThemeChanged(ThemePreset is _preset, Float is _baseTextPt, Float is _uiScaleFactor, Boolean is _markDirty){}
	replace Function is onFileTreeDirtyLayout(){}
	replace Function of String is activeFileTreeDir(){ return ''; }
	replace Function is onViewportResized(Int is _w, Int is _h){}
	replace Function is onRequestUiRedraw(){}
	replace Function is onRequestStop(){}
	replace Function of Boolean is canUndo(){ return false; }
	replace Function of Boolean is canRedo(){ return false; }
	replace Function of Boolean is canCopy(){ return false; }
	replace Function of Boolean is canPaste(){ return false; }
}
