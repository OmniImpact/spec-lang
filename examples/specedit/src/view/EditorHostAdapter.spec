#! Package specedit:view
#! Callback-backed [EditorHost] implementation bridging low-level buffer/chrome actions to [EditorViewModel].

Class of EditorHost is EditorHostAdapter{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, Theme]],
		['base', 'scrap', [MenuEntry, UndoHistory]],
		['specedit', 'viewmodel', [EditorHost, FindReplaceViewModel]]
	];

	Function is dirtyPathsChangedFn: local Function(Array of String is _paths){};
	Function is fileTreeRefreshFn: local Function(){};
	Function is matchFileTreeFn: local Function(String is _path){};
	Function is undoHistoryChangedFn: local Function(UndoHistory is _next){};
	Function is undoLimitChangedFn: local Function(Int is _limit){};
	Function is restoreHistoryIndexFn: local Function(Int is _index){};
	Function is bindFindReplaceFn: local Function(FindReplaceViewModel is _frVm){};
	Function is contextMenuFn: local Function(Int is _x, Int is _y, Array of MenuEntry is _items){};
	Function is undoFn: local Function(){};
	Function is redoFn: local Function(){};
	Function is copyFn: local Function(){};
	Function is cutFn: local Function(){};
	Function is pasteFn: local Function(){};
	Function is selectAllFn: local Function(){};
	Function is jumpToLocationFn: local Function(Int is _line, Int is _col, Int is _length){};
	Function is themeChangedFn: local Function(Theme is _theme, Boolean is _markDirty){};
	Function is fileTreeDirtyLayoutFn: local Function(){};
	Function of String is activeFileTreeDirFn: local Function of String(){ '' };
	Function of Boolean is dispatchUiEventFn: local Function of Boolean(InputEvent is _ev){ false };
	Function is markInputHandledFn: local Function(){};
	Function is viewportResizedFn: local Function(Int is _w, Int is _h){};
	Function is requestUiRedrawFn: local Function(){};
	Function is requestStopFn: local Function(){};
	Function of Boolean is canUndoFn: local Function of Boolean(){ false };
	Function of Boolean is canRedoFn: local Function of Boolean(){ false };
	Function of Boolean is canCopyFn: local Function of Boolean(){ false };
	Function of Boolean is canPasteFn: local Function of Boolean(){ false };

	replace Function is onDirtyPathsChanged(Array of String is paths){ dirtyPathsChangedFn(paths); }
	replace Function is onFileTreeRefresh(){ fileTreeRefreshFn(); }
	replace Function is onMatchFileTreeToDocument(String is path){ matchFileTreeFn(path); }
	replace Function is onUndoHistoryChanged(UndoHistory is next){ undoHistoryChangedFn(next); }
	replace Function is onUndoLimitChanged(Int is limit){ undoLimitChangedFn(limit); }
	replace Function is onRestoreHistoryIndex(Int is index){ restoreHistoryIndexFn(index); }
	replace Function is bindFindReplace(FindReplaceViewModel is frVm){ bindFindReplaceFn(frVm); }
	replace Function is onContextMenu(Int is x, Int is y, Array of MenuEntry is items){ contextMenuFn(x, y, items); }
	replace Function is onUndo(){ undoFn(); }
	replace Function is onRedo(){ redoFn(); }
	replace Function is onCopy(){ copyFn(); }
	replace Function is onCut(){ cutFn(); }
	replace Function is onPaste(){ pasteFn(); }
	replace Function is onSelectAll(){ selectAllFn(); }
	replace Function is onJumpToLocation(Int is line, Int is col, Int is length){ jumpToLocationFn(line, col, length); }
	replace Function is onThemeChanged(Theme is theme, Boolean is markDirty){ themeChangedFn(theme, markDirty); }
	replace Function is onFileTreeDirtyLayout(){ fileTreeDirtyLayoutFn(); }
	replace Function of String is activeFileTreeDir(){ activeFileTreeDirFn() }
	replace Function of Boolean is onDispatchUiEvent(InputEvent is ev){ dispatchUiEventFn(ev) }
	replace Function is onMarkInputHandled(){ markInputHandledFn(); }
	replace Function is onViewportResized(Int is w, Int is h){ viewportResizedFn(w, h); }
	replace Function is onRequestUiRedraw(){ requestUiRedrawFn(); }
	replace Function is onRequestStop(){ requestStopFn(); }
	replace Function of Boolean is canUndo(){ canUndoFn() }
	replace Function of Boolean is canRedo(){ canRedoFn() }
	replace Function of Boolean is canCopy(){ canCopyFn() }
	replace Function of Boolean is canPaste(){ canPasteFn() }
}
