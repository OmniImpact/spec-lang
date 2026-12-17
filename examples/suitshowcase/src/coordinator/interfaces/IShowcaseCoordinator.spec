#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [ShowcaseView] and gallery views.

Interface is IShowcaseCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [Theme, Material]],
		['suitshowcase', 'util', ShowcaseRoute],
		['suitshowcase', 'coordinator', 'interfaces', [
			IAboutCoordinator, IBarsCoordinator, ICodeEditorCoordinator,
			ICollectionsCoordinator, IColorsCoordinator, IDateTimeCoordinator,
			IFileTreeCoordinator, IInputsCoordinator, IInteractionCoordinator,
			IOverlaysCoordinator, ISurfaceCoordinator, IThemeBuilderCoordinator,
			ITreeCoordinator, IVulkanCoordinator
		]]
	];

	## Returns the sub-coordinator interface for the About dialog.
	Function of IAboutCoordinator is about();

	## Returns the sub-coordinator interface for [ThemeBuilderView].
	Function of IThemeBuilderCoordinator is themeBuilder();

	## Returns the sub-coordinator interface for [ColorsView].
	Function of IColorsCoordinator is colors();

	## Returns the sub-coordinator interface for [DateTimeView].
	Function of IDateTimeCoordinator is dateTime();

	## Returns the sub-coordinator interface for [CodeEditorPage].
	Function of ICodeEditorCoordinator is codeEditor();

	## Returns the sub-coordinator interface for [FileTreeViewPage].
	Function of IFileTreeCoordinator is fileTree();

	## Returns the sub-coordinator interface for [SurfaceView].
	Function of ISurfaceCoordinator is surface();

	## Returns the sub-coordinator interface for [CollectionsView].
	Function of ICollectionsCoordinator is collections();

	## Returns the sub-coordinator interface for [TreeViewPage].
	Function of ITreeCoordinator is tree();

	## Returns the sub-coordinator interface for [InputsView].
	Function of IInputsCoordinator is inputs();

	## Returns the sub-coordinator interface for [BarsView].
	Function of IBarsCoordinator is bars();

	## Returns the sub-coordinator interface for [OverlaysView].
	Function of IOverlaysCoordinator is overlays();

	## Returns the sub-coordinator interface for [InteractionView].
	Function of IInteractionCoordinator is interaction();

	## Returns the sub-coordinator interface for [VulkanView].
	Function of IVulkanCoordinator is vulkan();

	## Returns the active Suit [Theme].
	Function of Theme is getTheme();

	## Returns the standalone playground [Material] for [MaterialPlaygroundView].
	Function of Material is playgroundMaterial();

	## Returns the reactive navigation route key emitter.
	Function of TextEmitter is routeEmitter();

	## Returns the reactive continuous progress level emitter (`0..100`).
	Function of FloatEmitter is progressLevel();

	## Returns the reactive normalized progress emitter (`0.0..1.0`).
	Function of FloatEmitter is progressNorm();

	## Returns the reactive stepped progress level emitter (`0..10`).
	Function of FloatEmitter is steppedLevel();

	## Returns the reactive normalized stepped progress emitter (`0.0..1.0`).
	Function of FloatEmitter is steppedNorm();

	## Returns the reactive combined progress summary text emitter.
	Function of TextEmitter is progressEcho();

	## Returns the reactive task progress label emitter.
	Function of TextEmitter is taskProgressLabel();

	## Returns the reactive stepped progress label emitter.
	Function of TextEmitter is stepBarLabel();

	## Returns the reactive UI redraw revision emitter.
	Function of IntEmitter is redrawRevision();

	## Requests a UI redraw.
	Function is requestRedraw();

	## Applies [preset] to the active theme and requests a redraw.
	Function is applyThemePreset(ThemePreset is preset);

	## Applies the Light theme preset.
	Function is selectLightTheme();

	## Applies the Dark theme preset.
	Function is selectDarkTheme();

	## Navigates to [r] and requests a redraw.
	Function is selectRoute(ShowcaseRoute is r);

	## Navigates to the route at [idx].
	Function is selectRouteByIndex(Int is idx);

	## Updates the continuous progress level (`0..100`) and derived labels.
	Function is setProgressLevel(Float is v);

	## Sets continuous progress level to `25%`.
	Function is setProgress25();

	## Sets continuous progress level to `85%`.
	Function is setProgress85();

	## Updates the stepped progress level (`0..10`) and derived labels.
	Function is setSteppedLevel(Float is v);

	## Returns all 9 theme [Material]s for live inspection and editing.
	Function of Array of Material is allThemeMaterials();

	## Formats the bottom status bar text from Layer 1 render metrics.
	Function of String is formatBottomStatus(Int is renderUs, Int is gen);
}
