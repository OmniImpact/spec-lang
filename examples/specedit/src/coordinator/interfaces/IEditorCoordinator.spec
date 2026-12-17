#! Package specedit:coordinator:interfaces
#! Top-level interface contract exposing workspace emitters, child coordinator interfaces, and commands to [EditorView].

Interface is IEditorCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['specedit', 'coordinator', 'interfaces', [
			IAboutCoordinator, IConflictCoordinator, IEditorHost,
			IFileDialogCoordinator, IFileSearchCoordinator, IFindReplaceCoordinator,
			ISettingsCoordinator, ISyntaxCoordinator, ITabsCoordinator, IUndoHistoryCoordinator
		]]
	];

	## Workspace-level reactive emitters.
	Function of TextEmitter is getActiveRoute();
	Function of BoolEmitter is getWrapEnabled();
	Function of BoolEmitter is getHorizontalScroll();
	Function of BoolEmitter is getEditorFocused();
	Function of BoolEmitter is getLineNumbersEnabled();
	Function of BoolEmitter is getMonospaceEnabled();
	Function of BoolEmitter is getFileTreeEnabled();
	Function of TextEmitter is getDocumentText();
	Function of TextEmitter is getActiveFilePath();
	Function of TextEmitter is getActiveLanguage();
	Function of TextEmitter is getCursorStatus();

	## Child coordinator interfaces.
	Function of ITabsCoordinator is tabs();
	Function of ISyntaxCoordinator is syntax();
	Function of IFileDialogCoordinator is fileDialog();
	Function of IFindReplaceCoordinator is findReplace();
	Function of IFileSearchCoordinator is fileSearch();
	Function of IUndoHistoryCoordinator is undoHistory();
	Function of IAboutCoordinator is about();
	Function of IConflictCoordinator is conflict();
	Function of ISettingsCoordinator is settings();

	## Top-level chrome and lifecycle hooks.
	Function of ThemePreset is initialThemePreset();
	Function of Float is initialBaseTextPt();
	Function of Float is initialZoomFactor();
	Function is bindHost(IEditorHost is host);
	Function is unbindHost();
	Function is destroy();
	Function of Boolean is onKeyInput(Int is key, Boolean is pressed, Boolean is ctrl, Boolean is shift, Boolean is isEscape);
	Function is onInputHandled();
	Function is onAppBeforeRender(Int is w, Int is h, Float is scale);

	## Workspace commands invoked by the view.
	Function is onDocumentEdited(String is text);
	Function is openFile(String is path);
	Function is openFiles(Array of String is paths);
	Function is showEditorContextMenu(Int is x, Int is y);
	Function is requestOpen();
	Function is newDocument();
	Function is requestFileSearch();
	Function is requestSave();
	Function is requestSaveAs();
	Function is requestQuit();
	Function is requestUndo();
	Function is requestRedo();
	Function is requestUndoHistory();
	Function is requestCopy();
	Function is requestCut();
	Function is requestPaste();
	Function is requestSelectAll();
	Function is requestFind();
	Function is requestReplace();
	Function is toggleWrap();
	Function is toggleLineNumbers();
	Function is toggleMonospace();
	Function is toggleFileTree();
	Function is requestReloadConfirm();
	Function is requestOverwriteConfirm();
	Function is openConflictAsNewTab();
}
