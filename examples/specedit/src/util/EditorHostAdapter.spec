#! Package specedit:util
#! Concrete [IEditorHost] adapter bridging low-level Suit/Wardrobe widget operations to [EditorCoordinator].

Class of IEditorHost is EditorHostAdapter{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, SuitApp, Theme]],
		['base', 'suit', 'layout', Column],
		['base', 'scrap', [MenuEntry, UndoHistory]],
		['base', 'stitch', MenuContext],
		['base', 'wardrobe', [CodeEditorView, FileTreeView]],
		['specedit', 'coordinator', FindReplaceCoordinator],
		['specedit', 'coordinator', 'interfaces', IEditorHost]
	];

	SuitApp is app: ();
	Column is root: ();
	CodeEditorView is editorBody: ();
	FileTreeView is fileTree: ();
	MenuContext is ctxMenu: ();
	BoolEmitter is readOnlyMode: (initial: false);

	replace Function is init(
		SuitApp is app,
		Column is root,
		CodeEditorView is editorBody,
		FileTreeView is fileTree,
		MenuContext is ctxMenu,
		BoolEmitter is readOnlyMode
	){
		:app: app;
		:root: root;
		:editorBody: editorBody;
		:fileTree: fileTree;
		:ctxMenu: ctxMenu;
		:readOnlyMode: readOnlyMode;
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

	replace Function is onUndoHistoryChanged(UndoHistory is next){
		editorBody:setUndoHistory(next: next);
	}

	replace Function is onUndoLimitChanged(Int is limit){
		editorBody:setUndoLimit(maxSteps: limit);
	}

	replace Function is onRestoreHistoryIndex(Int is index){
		editorBody:restoreHistoryIndex(index: index);
	}

	replace Function is bindFindReplace(FindReplaceCoordinator is frCoord){
		frCoord:bindTarget(
			isWritable: local Function of Boolean(){ !readOnlyMode:current() },
			lineCount: editorBody:lineCount,
			lineText: editorBody:lineText,
			cursorLine: editorBody:getCursorLine,
			cursorCol: editorBody:getCursorCol,
			isDarkTheme: local Function of Boolean(){
				editorBody:activeTheme:panel:background:fill:baseColorA():luminance() <= 0.5
			},
			clearHighlights: editorBody:clearInlineHighlights,
			addHighlight: editorBody:addInlineHighlight,
			selectRange: editorBody:selectRange,
			replaceRange: editorBody:replaceRange,
			focusEditor: editorBody:setFocused
		);
	}

	replace Function is onContextMenu(Int is x, Int is y, Array of MenuEntry is items){
		ctxMenu:open(x: x, y: y, items: items);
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

	replace Function is onThemeChanged(Theme is theme, Boolean is markDirty){
		app:setTheme(theme: theme, markLayoutDirty: markDirty);
	}

	replace Function is onFileTreeDirtyLayout(){
		fileTree:markLayoutDirty();
	}

	replace Function of String is activeFileTreeDir(){
		return fileTree:rootDir;
	}

	replace Function of Boolean is onDispatchUiEvent(InputEvent is ev){
		return root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev);
	}

	replace Function is onMarkInputHandled(){
		app:markInputHandled();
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
}
