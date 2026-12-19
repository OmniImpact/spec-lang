#! Package specifide:util
#! Concrete [IEditorHost] adapter bridging `CodeEditorView`, `UndoHistory`, and `MenuContext` to [EditorCoordinator].

## [IEditorHost] implementation owned by `WorkspaceView`.
Class of IEditorHost is EditorHostAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'scrap', [MenuEntry, MenuEntryKind, TextEditOp, UndoHistory]],
		['base', 'stitch', MenuContext],
		['base', 'struct', Array],
		['base', 'wardrobe', CodeEditorView],
		['base', 'wardrobe', 'highlighter', Highlighter],
		['specifide', 'coordinator', 'interfaces', IEditorHost],
		['specifide', 'model', MenuActionDescriptor]
	];

	local CodeEditorView is editorBody;
	local MenuContext is ctxMenu;
	local Function() is onMenuChangedCb: local Function(){};
	local Array of UndoHistory is docHistories: Array();
	local UndoHistory is activeUndoHistory: (maxSteps: 100, useLineCol: true);

	## Initializes [EditorHostAdapter] with [editorBody], [ctxMenu], and [onMenuChanged].
	replace Function is init(
		CodeEditorView is editorBody,
		MenuContext is ctxMenu,
		Function() is onMenuChanged: local Function(){}
	){
		:editorBody: editorBody;
		:ctxMenu: ctxMenu;
		onMenuChangedCb: onMenuChanged;
	}

	## Clears references during teardown.
	replace Function is destroy(){
		onMenuChangedCb: local Function(){};
		docHistories:clear();
		activeUndoHistory:clear();
	}

	replace Function is onDocHistoryAdded(Int is limit){
		docHistories:add(item: UndoHistory(maxSteps: limit, useLineCol: true));
	}

	replace Function is onDocHistoryActivated(Int is index, Int is limit){
		if { index < 0 || index >= docHistories:length() } then { return; }
		activeUndoHistory: docHistories:get(index: index);
		activeUndoHistory:setLimit(maxSteps: limit);
		editorBody:setUndoHistory(next: activeUndoHistory);
	}

	replace Function is onDocHistoryRemoved(Int is index){
		if { index < 0 || index >= docHistories:length() } then { return; }
		docHistories:removeAt(index: index);
	}

	replace Function is onDocHistoryKeptOnly(Int is keepIndex){
		if { keepIndex < 0 || keepIndex >= docHistories:length() } then { return; }
		local UndoHistory is kept: docHistories:get(index: keepIndex);
		docHistories: Array([kept]);
	}

	replace Function is onDocHistoriesCleared(Int is limit){
		docHistories: Array();
		activeUndoHistory: UndoHistory(maxSteps: limit, useLineCol: true);
		editorBody:setUndoHistory(next: activeUndoHistory);
	}

	replace Function is onDocHistoryReordered(Int is fromIdx, Int is toIdx){
		local Int is n: docHistories:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local UndoHistory is moved: docHistories:get(index: fromIdx);
		local Array of UndoHistory is next: Array();
		times n { (Int is i)
			if { i == toIdx && toIdx < fromIdx } then { next:add(item: moved); }
			if { i != fromIdx } then { next:add(item: docHistories:get(index: i)); }
			if { i == toIdx && toIdx > fromIdx } then { next:add(item: moved); }
		}
		docHistories: next;
	}

	replace Function of Int is undoCursor(){ return activeUndoHistory:cursor; }
	replace Function of Int is undoOpCount(){ return activeUndoHistory:ops:length(); }

	replace Function of Int is undoOpTimestampMs(Int is index){
		if { index < 0 || index >= activeUndoHistory:ops:length() } then { return 0; }
		return activeUndoHistory:ops:get(index: index):timestampMs;
	}

	replace Function of String is undoOpChangeType(Int is index){
		if { index < 0 || index >= activeUndoHistory:ops:length() } then { return ''; }
		return activeUndoHistory:ops:get(index: index):changeType;
	}

	replace Function of String is undoOpSummary(Int is index){
		if { index < 0 || index >= activeUndoHistory:ops:length() } then { return ''; }
		local TextEditOp is op: activeUndoHistory:ops:get(index: index);
		return if({ op:changeSummary != '' }, { op:changeSummary }, { op:label });
	}

	replace Function is restoreUndoStep(Int is stepIdx){
		editorBody:restoreHistoryIndex(index: stepIdx);
	}

	replace Function is undo(){ editorBody:undo(); }
	replace Function is redo(){ editorBody:redo(); }
	replace Function is copySelection(){ editorBody:copySelection(); }
	replace Function is cutSelection(){ editorBody:cutSelection(); }
	replace Function is pasteClipboard(){ editorBody:pasteText(); }
	replace Function is selectAll(){ editorBody:selectAll(); }

	replace Function of Boolean is hasUndo(){ return editorBody:canUndo(); }
	replace Function of Boolean is hasRedo(){ return editorBody:canRedo(); }
	replace Function of Boolean is hasSelection(){ return editorBody:hasSelectedText(); }
	replace Function of Boolean is hasClipboard(){ return editorBody:hasClipboardText(); }
	replace Function of Boolean is isDarkTheme(){
		return editorBody:activeTheme:panel:background:fill:baseColorA():luminance() <= 0.5;
	}

	replace Function of String is resolveSyntaxDisplayName(String is langOverride, String is path){
		local String is lang: langOverride:toLower();
		local String is low: path:toLower();
		local Array of Highlighter is list: CodeEditorView:builtInHighlighters();
		local String is matched: '';
		times list:length() { (Int is i)
			if { matched == '' } then {
				local Highlighter is h: list:get(index: i);
				if { lang != '' } then {
					if { h:languageId() == lang } then { matched: h:displayName(); }
				} else {
					if { h:matchesExtension(lowPath: low) } then { matched: h:displayName(); }
				}
			}
		}
		if { matched != '' } then { return matched; }
		return Highlighter():displayName();
	}

	replace Function of Array of String is syntaxIds(){
		local Array of String is ids: Array();
		CodeEditorView:builtInHighlighters():each(action: local Function(Highlighter is h){
			ids:add(item: h:languageId());
		});
		return ids;
	}

	replace Function of Array of String is syntaxNames(){
		local Array of String is names: Array();
		CodeEditorView:builtInHighlighters():each(action: local Function(Highlighter is h){
			names:add(item: h:displayName());
		});
		return names;
	}

	replace Function of Int is lineCount(){ return editorBody:lineCount(); }
	replace Function of String is lineText(Int is lineIdx){ return editorBody:lineText(index: lineIdx); }
	replace Function of Int is cursorLine(){ return editorBody:getCursorLine(); }
	replace Function of Int is cursorCol(){ return editorBody:getCursorCol(); }
	replace Function is clearHighlights(){ editorBody:clearInlineHighlights(); }

	replace Function is addHighlight(Int is sl, Int is sc, Int is el, Int is ec, Int is r, Int is g, Int is b, Int is a){
		editorBody:addInlineHighlight(
			startLine: sl,
			startCol: sc,
			endLine: el,
			endCol: ec,
			color: Color(r: r, g: g, b: b, a: a)
		);
	}

	replace Function is selectRange(Int is sl, Int is sc, Int is el, Int is ec){
		editorBody:selectRange(startLine: sl, startCol: sc, endLine: el, endCol: ec);
	}

	replace Function is replaceRange(Int is sl, Int is sc, Int is el, Int is ec, String is replacement){
		editorBody:replaceRange(startLine: sl, startCol: sc, endLine: el, endCol: ec, replacement: replacement);
	}

	replace Function is focusEditor(Boolean is focused){
		editorBody:setFocused(next: focused);
	}

	replace Function is setGutterIcon(Int is line, String is svg, Int is tintColor){
		editorBody:setGutterIcon(line: line, svg: svg, tintColor: tintColor);
	}

	replace Function is clearGutterIcons(){
		editorBody:clearGutterIcons();
	}

	replace Function is addLineBackground(Int is line, Int is r, Int is g, Int is b, Int is a){
		editorBody:addLineBackground(startLine: line, endLine: line, color: Color(r: r, g: g, b: b, a: a));
	}

	replace Function is clearLineBackgrounds(){
		editorBody:clearLineBackgrounds();
	}

	replace Function is setOnGutterClick(Function(Int) is action){
		editorBody:onGutterClick: action;
	}

	replace Function is showContextMenu(Array of MenuActionDescriptor is items, Int is x, Int is y){
		local Array of MenuEntry is entries: Array();
		times items:length() { (Int is i)
			local MenuActionDescriptor is d: items:get(index: i);
			if { d:isSeparator } then {
				entries:add(item: MenuEntry(kind: MenuEntryKind:SEPARATOR));
			} else {
				entries:add(item: MenuEntry(label: d:label, shortcut: d:shortcut, enabled: d:enabled, onSelect: d:onSelect));
			}
		}
		ctxMenu:open(x: x, y: y, items: entries);
	}

	replace Function is onMenuStateChanged(){
		local Function is cb: onMenuChangedCb;
		cb();
	}
}
