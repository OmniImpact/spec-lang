#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [SurfaceView].

Interface is ISurfaceCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [EnumEmitter, TextEmitter]],
		['base', 'fabric', Color],
		['base', 'scrap', TabEdge]
	];

	## Returns the reactive [TabContainer] edge emitter.
	Function of EnumEmitter of TabEdge is tabEdge();

	## Returns the reactive inline [NavStack] route emitter.
	Function of TextEmitter is inlineRoute();

	## Returns the reactive dropdown demo status emitter.
	Function of TextEmitter is dropdownStatusText();

	## Handles decorative section selection changes.
	Function is onSectionChanged(Int is _idx);

	## Handles [TabContainer] tab change.
	Function is onTabChanged(Int is _idx);

	## Selects the [TabEdge] at [idx].
	Function is selectTabEdge(Int is idx);

	## Navigates the inline [NavStack] to route `'one'`.
	Function is goRouteOne();

	## Navigates the inline [NavStack] to route `'two'`.
	Function is goRouteTwo();

	## Navigates the inline [NavStack] to route `'three'`.
	Function is goRouteThree();

	## Pops the inline [NavStack] back one route.
	Function is popRoute();

	## Handles [SelectDropdown] selection.
	Function is onSelectDropdown(Int is idx);

	## Handles [ColorSwatchDropdown] color change.
	Function is onColorDropdown(Color is nextCol);

	## Handles [MenuDropdown] action selection.
	Function is onMenuDropdown(Int is idx);
}
