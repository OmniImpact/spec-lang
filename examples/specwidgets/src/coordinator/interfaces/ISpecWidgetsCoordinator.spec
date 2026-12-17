#! Package specwidgets:coordinator:interfaces
#! Root CIMV interface for the Spectacular Widgets editor application.

## Top-level coordinator contract hoisted into [SpecWidgetsView].
Interface is ISpecWidgetsCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['specwidgets', 'model', WidgetMenuItem],
		['specwidgets', 'coordinator', 'interfaces', [
			IAboutCoordinator, ICanvasCoordinator, IFileDialogCoordinator,
			IInspectorCoordinator, IItemListCoordinator, IWelcomeCoordinator
		]]
	];

	## Sub-coordinator capability accessors.
	Function of IWelcomeCoordinator is welcome();
	Function of IItemListCoordinator is itemList();
	Function of ICanvasCoordinator is canvas();
	Function of IInspectorCoordinator is inspector();
	Function of IAboutCoordinator is about();
	Function of IFileDialogCoordinator is fileDialog();

	## Editor shell state emitters.
	Function of BoolEmitter is isEditorVisible();
	Function of TextEmitter is windowTitle();
	Function of TextEmitter is runButtonLabel();
	Function of TextEmitter is statusText();
	Function of Array of WidgetMenuItem is topMenuBarMenus();

	## File menu & toolbar intents.
	Function is newWidget();
	Function is requestOpen();
	Function is openRecentAt(Int is index);
	Function is saveWidget();
	Function is requestSaveAs();
	Function is exitApp();

	## Edit menu intents.
	Function is undo();
	Function is redo();
	Function is copySelected();
	Function is pasteItem();
	Function is duplicateSelected();
	Function is deleteSelected();

	## Run mode toggle & polling.
	Function is toggleRun();
	Function is pollRunState();
}
