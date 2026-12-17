#! Package specdraw:coordinator:interfaces
#! Root capability contract for the SpecDraw main window.

## Interface hoisted onto [SpecDrawView].
Interface is ISpecDrawCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [EnumEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['specdraw', 'model', DrawMenuItem],
		['specdraw', 'coordinator', 'interfaces', [
			IAboutCoordinator, ICanvasCoordinator, IFileDialogCoordinator, ILayersCoordinator,
			IPaletteCoordinator, IPropertiesCoordinator, IToolboxCoordinator, IWelcomeCoordinator
		]]
	];

	## Window title emitter.
	Function of TextEmitter is windowTitle();

	## Bottom status bar text emitter.
	Function of TextEmitter is statusText();

	## Active document dimension summary emitter.
	Function of TextEmitter is docSummaryText();

	## Tab titles emitter for the center [TabContainer].
	Function of StringListEmitter is tabTitles();

	## Selected tab index emitter for the center [TabContainer].
	Function of IntEmitter is activeTabIndex();

	## Active document title emitter for the center canvas area.
	Function of TextEmitter is activeDocTitle();

	## Active document subtitle/info emitter for the center canvas area.
	Function of TextEmitter is activeDocInfo();

	## Active UI theme preset emitter.
	Function of EnumEmitter of ThemePreset is themePreset();

	## Loads the saved toolbar layout JSON, or `''` if none is saved.
	Function of String is toolbarLayout();

	## Persists the serialized toolbar layout [layoutJson].
	Function is saveToolbarLayout(String is layoutJson);

	## Top menu bar definitions.
	Function of Array of DrawMenuItem is topMenuBarMenus();

	## Selects the tab at [index].
	Function is selectTab(Int is index);

	## Closes the tab at [index].
	Function is closeTab(Int is index);

	## Creates a new blank drawing tab.
	Function is newDrawing();

	## Opens the file-chooser dialog to open a drawing.
	Function is requestOpen();

	## Saves the active drawing.
	Function is saveDrawing();

	## Prompts for a save path and saves the active drawing.
	Function is requestSaveAs();

	## Returns the Welcome dialog coordinator.
	Function of IWelcomeCoordinator is welcome();

	## Returns the About dialog coordinator.
	Function of IAboutCoordinator is about();

	## Returns the FileDialog coordinator.
	Function of IFileDialogCoordinator is fileDialog();

	## Returns the Toolbox coordinator.
	Function of IToolboxCoordinator is toolbox();

	## Minimum zoom percentage emitter (recalculated around document & viewport size).
	Function of FloatEmitter is zoomMinPercent();

	## Maximum zoom percentage emitter (recalculated around document & viewport size).
	Function of FloatEmitter is zoomMaxPercent();

	## Zoom percentage emitter.
	Function of FloatEmitter is zoomPercent();

	## Updates the canvas zoom percentage from the bottom bar slider or input.
	Function is setZoomPercent(Float is percent);

	## Sets the canvas zoom to fit the active document inside the viewport.
	Function is zoomToFit();

	## Returns the Canvas coordinator.
	Function of ICanvasCoordinator is canvas();

	## Returns the Layers coordinator.
	Function of ILayersCoordinator is layers();

	## Returns the Properties coordinator.
	Function of IPropertiesCoordinator is properties();

	## Returns the Palette coordinator.
	Function of IPaletteCoordinator is palette();
}
