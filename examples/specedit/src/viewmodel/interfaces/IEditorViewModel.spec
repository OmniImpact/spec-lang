#! Package specedit:viewmodel:interfaces
#! Top-level interface contract exposing workspace emitters, sub-ViewModel interfaces, and commands to [EditorView].

Interface is IEditorViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'suit', [InputEvent, Theme]],
		['base', 'scrap', MenuEntry],
		['specedit', 'viewmodel', [AboutViewModel, ConflictViewModel, EditorHost, SettingsViewModel]],
		['specedit', 'viewmodel', 'interfaces', [IFileDialogViewModel, IFileSearchViewModel, IFindReplaceViewModel, ISyntaxViewModel, ITabsViewModel, IUndoHistoryViewModel]]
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

	## Child ViewModel interfaces.
	Function of ITabsViewModel is tabs();
	Function of ISyntaxViewModel is syntax();
	Function of IFileDialogViewModel is fileDialog();
	Function of IFindReplaceViewModel is findReplace();
	Function of IFileSearchViewModel is fileSearch();
	Function of IUndoHistoryViewModel is undoHistory();
	Function of AboutViewModel is aboutViewModel();
	Function of ConflictViewModel is conflictViewModel();
	Function of SettingsViewModel is settingsViewModel();

	## Top-level chrome and lifecycle hooks.
	Function of Theme is initialTheme();
	Function of Array of MenuEntry is topMenuBarMenus();
	Function is bindHost(EditorHost is host);
	Function is onAppInput(InputEvent is ev);
	Function is onAppBeforeRender(Int is w, Int is h);

	## Workspace commands invoked by the view.
	Function is onDocumentEdited(String is text);
	Function is openFiles(Array of String is paths);
	Function is showEditorContextMenu(Int is x, Int is y);
	Function is requestOpen();
	Function is newDocument();
	Function is requestReloadConfirm();
	Function is requestOverwriteConfirm();
	Function is openConflictAsNewTab();
}
