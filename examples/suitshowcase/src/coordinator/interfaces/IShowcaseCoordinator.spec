#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [ShowcaseView] and all 18 gallery views.

Interface is IShowcaseCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [FloatEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [Theme, Material]],
		['suitshowcase', 'util', ShowcaseRoute],
		['suitshowcase', 'coordinator', 'interfaces', [IAboutCoordinator, IShowcaseHost]]
	];

	## Returns the sub-coordinator interface for the About dialog.
	Function of IAboutCoordinator is about();

	## Returns the active Suit [Theme].
	Function of Theme is getTheme();

	## Returns the reactive navigation route key emitter.
	Function of TextEmitter is routeEmitter();

	## Returns the reactive 3D rotation speed multiplier emitter.
	Function of FloatEmitter is speedMult();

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

	## Binds the outbound [IShowcaseHost] port.
	Function is bindHost(IShowcaseHost is host);

	## Requests a host UI redraw.
	Function is requestRedraw();

	## Applies [preset] to the active theme and requests a redraw.
	Function is applyThemePreset(ThemePreset is preset);

	## Navigates to [r] and notifies the host.
	Function is selectRoute(ShowcaseRoute is r);

	## Navigates to the route at [idx].
	Function is selectRouteByIndex(Int is idx);

	## Updates the 3D rotation speed multiplier to [v].
	Function is setSpeedMult(Float is v);

	## Updates the continuous progress level (`0..100`) and derived labels.
	Function is setProgressLevel(Float is v);

	## Updates the stepped progress level (`0..10`) and derived labels.
	Function is setSteppedLevel(Float is v);

	## Returns all 9 theme [Material]s for live inspection and editing.
	Function of Array of Material is allThemeMaterials();

	## Formats the bottom status bar text from Layer 1 render metrics.
	Function of String is formatBottomStatus(Int is renderUs, Int is gen);
}
