#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [ColorsView].

Interface is IColorsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'fabric', Color]
	];

	## Returns the reactive configurator status text emitter.
	Function of TextEmitter is configStatusText();

	## Returns the reactive linear-picker mode emitter.
	Function of BoolEmitter is linear();

	## Returns the reactive compact-picker mode emitter.
	Function of BoolEmitter is compact();

	## Returns the reactive alpha-channel visibility emitter.
	Function of BoolEmitter is showAlpha();

	## Returns the reactive current-swatch visibility emitter.
	Function of BoolEmitter is hasCurrent();

	## Returns the reactive ARGB color emitter for the configurable dropdown.
	Function of IntEmitter is selectedColorInt();

	## Returns the reactive ARGB color emitter fired when a color is committed.
	Function of IntEmitter is committedColorInt();

	## Returns the initial configurator [Color].
	Function of Color is initialColor();

	## Returns the initial swatch history colors.
	Function of Array of Color is initialHistoryColors();

	## Sets linear picker mode.
	Function is setLinear(Boolean is next);

	## Sets compact picker mode.
	Function is setCompact(Boolean is next);

	## Sets alpha visibility.
	Function is setShowAlpha(Boolean is next);

	## Sets current-swatch visibility.
	Function is setHasCurrent(Boolean is next);

	## Handles live color changes from [ColorSelector].
	Function is onSelectorChange(Color is next);

	## Handles committed color changes from [ColorSelector].
	Function is onSelectorCommit(Color is next);

	## Handles color changes from [ColorSwatchDropdown].
	Function is onDropdownChange(Color is next);

	## Handles color selection from [ColorSwatchHistory].
	Function is onHistorySelect(Color is next);
}
