#! Package specifide:coordinator:interfaces
#! Outbound host port isolating `CodeEditorView`, `UndoHistory`, and `MenuContext` from [EditorCoordinator].

## Port bridging low-level editor widget operations into [EditorCoordinator].
Interface is IEditorHost{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', MenuActionDescriptor]
	];

	## Appends a new per-tab undo history capped at [limit] steps.
	Function is onDocHistoryAdded(Int is limit);
	## Activates the undo history for tab [index] capped at [limit] steps.
	Function is onDocHistoryActivated(Int is index, Int is limit);
	## Removes the undo history for tab [index].
	Function is onDocHistoryRemoved(Int is index);
	## Drops all undo histories except [keepIndex].
	Function is onDocHistoryKeptOnly(Int is keepIndex);
	## Clears all per-tab undo histories and resets to a single empty history capped at [limit].
	Function is onDocHistoriesCleared(Int is limit);
	## Moves the undo history at [fromIdx] to [toIdx].
	Function is onDocHistoryReordered(Int is fromIdx, Int is toIdx);

	## Returns the current undo cursor position for the active tab.
	Function of Int is undoCursor();
	## Returns the number of recorded undo operations for the active tab.
	Function of Int is undoOpCount();
	## Returns the epoch timestamp (ms) for undo operation [index].
	Function of Int is undoOpTimestampMs(Int is index);
	## Returns the change-type label for undo operation [index].
	Function of String is undoOpChangeType(Int is index);
	## Returns the summary text for undo operation [index].
	Function of String is undoOpSummary(Int is index);
	## Restores the active editor buffer to undo history step [stepIdx].
	Function is restoreUndoStep(Int is stepIdx);

	## Undoes the last edit in the active editor widget.
	Function is undo();
	## Redoes the last undone edit in the active editor widget.
	Function is redo();
	## Copies the active selection to the clipboard.
	Function is copySelection();
	## Cuts the active selection to the clipboard.
	Function is cutSelection();
	## Pastes clipboard text into the active editor widget.
	Function is pasteClipboard();
	## Selects all text in the active editor widget.
	Function is selectAll();

	## Returns `true` if the active editor can undo.
	Function of Boolean is hasUndo();
	## Returns `true` if the active editor can redo.
	Function of Boolean is hasRedo();
	## Returns `true` if the active editor has selected text.
	Function of Boolean is hasSelection();
	## Returns `true` if clipboard text is available to paste.
	Function of Boolean is hasClipboard();
	## Returns `true` if the active editor theme is dark.
	Function of Boolean is isDarkTheme();

	## Resolves the highlighter display name for [langOverride] or file [path].
	Function of String is resolveSyntaxDisplayName(String is langOverride, String is path);
	## Returns registered built-in highlighter language IDs.
	Function of Array of String is syntaxIds();
	## Returns registered built-in highlighter display names.
	Function of Array of String is syntaxNames();

	## Returns the line count in the active editor buffer.
	Function of Int is lineCount();
	## Returns the text of line [lineIdx] in the active editor buffer.
	Function of String is lineText(Int is lineIdx);
	## Returns the active caret line index.
	Function of Int is cursorLine();
	## Returns the active caret column index.
	Function of Int is cursorCol();
	## Clears all inline Find/Replace highlight ranges.
	Function is clearHighlights();
	## Adds an inline highlight range from ([sl], [sc]) to ([el], [ec]) with RGBA color.
	Function is addHighlight(Int is sl, Int is sc, Int is el, Int is ec, Int is r, Int is g, Int is b, Int is a);
	## Selects the character range from ([sl], [sc]) to ([el], [ec]).
	Function is selectRange(Int is sl, Int is sc, Int is el, Int is ec);
	## Replaces text between ([sl], [sc]) and ([el], [ec]) with [replacement].
	Function is replaceRange(Int is sl, Int is sc, Int is el, Int is ec, String is replacement);
	## Updates editor keyboard focus state to [focused].
	Function is focusEditor(Boolean is focused);

	## Sets a gutter icon on 0-based raw [line] using [svg] tinted by [tintColor].
	Function is setGutterIcon(Int is line, String is svg, Int is tintColor);
	## Clears all gutter line icons.
	Function is clearGutterIcons();
	## Adds a full-width background tint on 0-based raw [line] with RGBA color.
	Function is addLineBackground(Int is line, Int is r, Int is g, Int is b, Int is a);
	## Clears all full-width line background tints.
	Function is clearLineBackgrounds();
	## Registers [action] invoked with the 0-based raw line when the line-number gutter is clicked.
	Function is setOnGutterClick(Function(Int) is action);

	## Opens a context menu containing [items] at screen position ([x], [y]).
	Function is showContextMenu(Array of MenuActionDescriptor is items, Int is x, Int is y);
	## Notifies the host that reactive menu bar state should refresh.
	Function is onMenuStateChanged();

	## Releases held widget and callback references during teardown.
	Function is destroy();
}

## No-op [IEditorHost] for headless unit tests and teardown.
Class of IEditorHost is NoOpEditorHost{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IEditorHost]
	];

	Int is historyCount: 0;
	Int is menuRefreshCount: 0;

	replace Function is onDocHistoryAdded(Int is _limit){ historyCount: historyCount + 1; }
	replace Function is onDocHistoryActivated(Int is _index, Int is _limit){}
	replace Function is onDocHistoryRemoved(Int is _index){
		if { historyCount > 0 } then { historyCount: historyCount - 1; }
	}
	replace Function is onDocHistoryKeptOnly(Int is _keepIndex){
		if { historyCount > 0 } then { historyCount: 1; }
	}
	replace Function is onDocHistoriesCleared(Int is _limit){ historyCount: 0; }
	replace Function is onDocHistoryReordered(Int is _fromIdx, Int is _toIdx){}

	replace Function of Int is undoCursor(){ 0 }
	replace Function of Int is undoOpCount(){ 0 }
	replace Function of Int is undoOpTimestampMs(Int is _index){ 0 }
	replace Function of String is undoOpChangeType(Int is _index){ '' }
	replace Function of String is undoOpSummary(Int is _index){ '' }
	replace Function is restoreUndoStep(Int is _stepIdx){}

	replace Function is undo(){}
	replace Function is redo(){}
	replace Function is copySelection(){}
	replace Function is cutSelection(){}
	replace Function is pasteClipboard(){}
	replace Function is selectAll(){}

	replace Function of Boolean is hasUndo(){ false }
	replace Function of Boolean is hasRedo(){ false }
	replace Function of Boolean is hasSelection(){ false }
	replace Function of Boolean is hasClipboard(){ false }
	replace Function of Boolean is isDarkTheme(){ true }

	replace Function of String is resolveSyntaxDisplayName(String is langOverride, String is path){
		if { langOverride == 'plain' } then { return 'Plain Text'; }
		if { langOverride != '' } then { return langOverride; }
		if { path:endsWith(suffix: '.spec') || path:endsWith(suffix: '.speci') } then { return 'Spec'; }
		if { path:endsWith(suffix: '.json') } then { return 'JSON'; }
		if { path:endsWith(suffix: '.md') } then { return 'Markdown'; }
		return 'Plain Text';
	}
	replace Function of Array of String is syntaxIds(){ Array(['spec', 'json', 'markdown']) }
	replace Function of Array of String is syntaxNames(){ Array(['Spec', 'JSON', 'Markdown']) }

	replace Function of Int is lineCount(){ 0 }
	replace Function of String is lineText(Int is _lineIdx){ '' }
	replace Function of Int is cursorLine(){ 0 }
	replace Function of Int is cursorCol(){ 0 }
	replace Function is clearHighlights(){}
	replace Function is addHighlight(Int is _sl, Int is _sc, Int is _el, Int is _ec, Int is _r, Int is _g, Int is _b, Int is _a){}
	replace Function is selectRange(Int is _sl, Int is _sc, Int is _el, Int is _ec){}
	replace Function is replaceRange(Int is _sl, Int is _sc, Int is _el, Int is _ec, String is _replacement){}
	replace Function is focusEditor(Boolean is _focused){}
	replace Function is setGutterIcon(Int is _line, String is _svg, Int is _tintColor){}
	replace Function is clearGutterIcons(){}
	replace Function is addLineBackground(Int is _line, Int is _r, Int is _g, Int is _b, Int is _a){}
	replace Function is clearLineBackgrounds(){}
	replace Function is setOnGutterClick(Function(Int) is _action){}

	replace Function is showContextMenu(Array of MenuActionDescriptor is _items, Int is _x, Int is _y){}
	replace Function is onMenuStateChanged(){ menuRefreshCount: menuRefreshCount + 1; }
	replace Function is destroy(){}
}
