#! Package specedit:util
#! Concrete [IEditorHost] adapter bridging low-level Suit/Wardrobe widget operations to [EditorCoordinator].

Class of IEditorHost is EditorHostAdapter{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, ThemePreset]],
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, KeyCode, KeyMod, SuitApp, Theme]],
		['base', 'suit', 'layout', Column],
		['base', 'scrap', [MenuEntry, TextEditOp, UndoHistory]],
		['base', 'stitch', MenuContext],
		['base', 'wardrobe', [CodeEditorView, FileTreeView]],
		['base', 'wardrobe', 'highlighter', Highlighter],
		['specedit', 'coordinator', 'interfaces', IEditorHost],
		['specedit', 'util', [EditorMenuController, SpecEditMenus, SpecEditNumerics]]
	];

	SuitApp is app;
	Column is root;
	CodeEditorView is editorBody;
	FileTreeView is fileTree;
	MenuContext is ctxMenu;
	EditorMenuController is menuController;
	Function of Boolean is onKeyInputHandler: local Function of Boolean(Int is _k, Boolean is _p, Boolean is _c, Boolean is _s, Boolean is _e){ false };
	Function is onInputHandledHandler: local Function(){};
	Array of UndoHistory is docHistories: Array();
	UndoHistory is activeUndoHistory: (maxSteps: SpecEditNumerics:UNDO_LIMIT_DEFAULT, useLineCol: true);

	replace Function is init(
		SuitApp is app,
		Column is root,
		CodeEditorView is editorBody,
		FileTreeView is fileTree,
		MenuContext is ctxMenu,
		EditorMenuController is menuController,
		Function of Boolean is onKeyInput: local Function of Boolean(Int is _k, Boolean is _p, Boolean is _c, Boolean is _s, Boolean is _e){ false },
		Function is onInputHandled: local Function(){}
	){
		:app: app;
		:root: root;
		:editorBody: editorBody;
		:fileTree: fileTree;
		:ctxMenu: ctxMenu;
		:menuController: menuController;
		onKeyInputHandler: onKeyInput;
		onInputHandledHandler: onInputHandled;
	}

	## Builds a [Theme] configured for [preset], [baseTextPt], and [uiScaleFactor].
	held Function of Theme is buildTheme(ThemePreset is preset, Float is baseTextPt, Float is uiScaleFactor){
		local Theme is t: Theme:forPreset(preset: preset);
		t:sizes:baseTextPt: baseTextPt;
		t:sizes:uiScaleFactor: uiScaleFactor;
		return t;
	}

	## Routes application input events through coordinator key handling and UI widget dispatch.
	Function is handleAppInput(InputEvent is ev){
		local Boolean is handled: false;
		match ev when [
			InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
				handled: onKeyInputHandler(
					key,
					pressed,
					KeyMod:hasCtrl(mods: mods),
					KeyMod:hasShift(mods: mods),
					key == KeyCode:ESC
				);
			},
			else: {}
		]
		if { !handled } then {
			handled: root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev);
		}
		if { handled } then {
			app:markInputHandled();
			onInputHandledHandler();
			app:requestUiRedraw();
		}
	}

	replace Function is onDirtyPathsChanged(Array of String is paths){
		fileTree:setDirtyPaths(paths: paths);
	}

	replace Function is onFileTreeRefresh(){
		fileTree:refreshOpenNodes();
	}

	replace Function is onMatchFileTreeToDocument(String is path){
		fileTree:matchDocumentPath(filePath: path);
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

	replace Function is onDocHistoryReplaced(Int is index, Int is limit){
		if { index < 0 || index >= docHistories:length() } then { return; }
		docHistories:set(index: index, item: UndoHistory(maxSteps: limit, useLineCol: true));
	}

	replace Function is onDocHistoryReordered(Int is fromIdx, Int is toIdx){
		local Int is n: docHistories:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local UndoHistory is movedHist: docHistories:get(index: fromIdx);
		local Array of UndoHistory is nextHists: Array();
		times n { (Int is i)
			if { i == toIdx && toIdx < fromIdx } then {
				nextHists:add(item: movedHist);
			}
			if { i != fromIdx } then {
				nextHists:add(item: docHistories:get(index: i));
			}
			if { i == toIdx && toIdx > fromIdx } then {
				nextHists:add(item: movedHist);
			}
		}
		docHistories: nextHists;
	}

	replace Function is onDocHistoryRemoved(Int is index){
		if { index < 0 || index >= docHistories:length() } then { return; }
		docHistories:removeAt(index: index);
	}

	replace Function is onDocHistoryKeptOnly(Int is keepIndex){
		if { keepIndex < 0 || keepIndex >= docHistories:length() } then { return; }
		local UndoHistory is keptHist: docHistories:get(index: keepIndex);
		docHistories: Array([keptHist]);
	}

	replace Function is onDocHistoriesCleared(Int is limit){
		docHistories: Array();
		activeUndoHistory: UndoHistory(maxSteps: limit, useLineCol: true);
	}

	replace Function of Int is undoCursor(){
		return activeUndoHistory:cursor;
	}

	replace Function of Int is undoOpCount(){
		return activeUndoHistory:ops:length();
	}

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

	replace Function is onUndoLimitChanged(Int is limit){
		activeUndoHistory:setLimit(maxSteps: limit);
		docHistories:each(action: local Function(UndoHistory is h){
			h:setLimit(maxSteps: limit);
		});
		editorBody:setUndoLimit(maxSteps: limit);
	}

	replace Function is onRestoreHistoryIndex(Int is index){
		editorBody:restoreHistoryIndex(index: index);
	}

	replace Function of Int is editorLineCount(){
		return editorBody:lineCount();
	}

	replace Function of String is editorLineText(Int is index){
		return editorBody:lineText(index: index);
	}

	replace Function of Int is editorCursorLine(){
		return editorBody:getCursorLine();
	}

	replace Function of Int is editorCursorCol(){
		return editorBody:getCursorCol();
	}

	replace Function of Boolean is isDarkTheme(){
		return editorBody:activeTheme:panel:background:fill:baseColorA():luminance() <= 0.5;
	}

	replace Function is clearInlineHighlights(){
		editorBody:clearInlineHighlights();
	}

	replace Function is addInlineHighlight(Int is startLine, Int is startCol, Int is endLine, Int is endCol, Int is r, Int is g, Int is b, Int is a){
		editorBody:addInlineHighlight(
			startLine: startLine,
			startCol: startCol,
			endLine: endLine,
			endCol: endCol,
			color: Color(r: r, g: g, b: b, a: a)
		);
	}

	replace Function is selectRange(Int is startLine, Int is startCol, Int is endLine, Int is endCol){
		editorBody:selectRange(startLine: startLine, startCol: startCol, endLine: endLine, endCol: endCol);
	}

	replace Function is replaceRange(Int is startLine, Int is startCol, Int is endLine, Int is endCol, String is replacement){
		editorBody:replaceRange(startLine: startLine, startCol: startCol, endLine: endLine, endCol: endCol, replacement: replacement);
	}

	replace Function is focusEditor(Boolean is focused){
		editorBody:setFocused(next: focused);
	}

	replace Function is onTabContextMenu(
		Int is x,
		Int is y,
		Boolean is closeOthersEnabled,
		Boolean is closeAllEnabled,
		Function is onCloseOthers,
		Function is onCloseAll
	){
		local Array of MenuEntry is items: Array([
			SpecEditMenus:closeOthers(enabled: closeOthersEnabled, onSelect: onCloseOthers),
			SpecEditMenus:closeAll(enabled: closeAllEnabled, onSelect: onCloseAll)
		]);
		ctxMenu:open(x: x, y: y, items: items);
	}

	replace Function is onEditorContextMenu(
		Int is x,
		Int is y,
		Boolean is cutEnabled,
		Boolean is copyEnabled,
		Boolean is pasteEnabled,
		Function is onCut,
		Function is onCopy,
		Function is onPaste
	){
		local Array of MenuEntry is items: Array([
			SpecEditMenus:cut(enabled: cutEnabled, onSelect: onCut),
			SpecEditMenus:copy(enabled: copyEnabled, onSelect: onCopy),
			SpecEditMenus:paste(enabled: pasteEnabled, onSelect: onPaste)
		]);
		ctxMenu:open(x: x, y: y, items: items);
	}

	replace Function is onMenuStateChanged(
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
		menuController:refresh(
			hasDoc: hasDoc,
			dirty: dirty,
			writable: writable,
			hasText: hasText,
			undoHistoryOpen: undoHistoryOpen,
			wrapChecked: wrapChecked,
			lineNumsChecked: lineNumsChecked,
			monoChecked: monoChecked,
			fileTreeChecked: fileTreeChecked,
			hasUndo: hasUndo,
			hasRedo: hasRedo,
			hasSel: hasSel,
			hasClip: hasClip
		);
	}

	replace Function of Array of String is syntaxIds(){
		local Array of String is ids: Array();
		CodeEditorView:builtInHighlighters():each(action: local Function(Highlighter is h){ ids:add(item: h:languageId()); });
		return ids;
	}

	replace Function of Array of String is syntaxNames(){
		local Array of String is names: Array();
		CodeEditorView:builtInHighlighters():each(action: local Function(Highlighter is h){ names:add(item: h:displayName()); });
		return names;
	}

	replace Function of String is resolveSyntaxDisplayName(String is langOverride, String is path){
		local String is lang: langOverride:toLower();
		local String is low: path:toLower();
		local Array of Highlighter is list: CodeEditorView:builtInHighlighters();
		local Int is i: 0;
		while { i < list:length() } {
			local Highlighter is h: list:get(index: i);
			if { lang != '' } then {
				if { h:languageId() == lang } then { return h:displayName(); }
			} else {
				if { h:matchesExtension(lowPath: low) } then { return h:displayName(); }
			}
			i++;
		}
		return Highlighter():displayName();
	}

	replace Function is onUndo(){ editorBody:undo(); }
	replace Function is onRedo(){ editorBody:redo(); }
	replace Function is onCopy(){ editorBody:copySelection(); }
	replace Function is onCut(){ editorBody:cutSelection(); }
	replace Function is onPaste(){ editorBody:pasteText(); }
	replace Function is onSelectAll(){ editorBody:selectAll(); }

	replace Function is onJumpToLocation(Int is line, Int is col, Int is length){
		editorBody:selectRange(startLine: line, startCol: col, endLine: line, endCol: col + length);
		editorBody:setFocused(next: true);
	}

	replace Function is setHighlightLine(Int is line){
		editorBody:clearLineBackgrounds();
		local Color is hlCol: if({ isDarkTheme() }, {
			Color(r: 255, g: 210, b: 80, a: 48)
		}, {
			Color(r: 255, g: 220, b: 90, a: 72)
		});
		editorBody:addLineBackground(startLine: line, endLine: line, color: hlCol);
	}

	replace Function is clearHighlightLine(){
		editorBody:clearLineBackgrounds();
	}

	replace Function is onThemeChanged(ThemePreset is preset, Float is baseTextPt, Float is uiScaleFactor, Boolean is markDirty){
		app:setTheme(
			theme: EditorHostAdapter:buildTheme(preset: preset, baseTextPt: baseTextPt, uiScaleFactor: uiScaleFactor),
			markLayoutDirty: markDirty
		);
	}

	replace Function is onFileTreeDirtyLayout(){
		fileTree:markLayoutDirty();
	}

	replace Function of String is activeFileTreeDir(){
		return fileTree:rootDir;
	}

	replace Function is onViewportResized(Int is w, Int is h){
		ctxMenu:viewportW: w;
		ctxMenu:viewportH: h;
	}

	replace Function is onRequestUiRedraw(){
		app:requestUiRedraw();
	}

	replace Function is onRequestStop(){
		app:stop();
	}

	replace Function of Boolean is canUndo(){ return editorBody:canUndo(); }
	replace Function of Boolean is canRedo(){ return editorBody:canRedo(); }
	replace Function of Boolean is canCopy(){ return editorBody:hasSelectedText(); }
	replace Function of Boolean is canPaste(){ return editorBody:hasClipboardText(); }

	## Releases undo histories and coordinator callback closures on teardown.
	Function is destroy(){
		onKeyInputHandler: local Function of Boolean(Int is _k, Boolean is _p, Boolean is _c, Boolean is _s, Boolean is _e){ false };
		onInputHandledHandler: local Function(){};
		docHistories:clear();
		activeUndoHistory:clear();
	}
}
