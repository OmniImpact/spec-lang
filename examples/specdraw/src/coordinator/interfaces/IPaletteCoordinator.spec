#! Package specdraw:coordinator:interfaces
#! Capability contract for the SpecDraw Palette panel.

## Interface driving [PaletteView] (palette selector, Edit button, and draggable swatches).
Interface is IPaletteCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', IntEmitter]
	];

	## Selected palette dropdown index emitter.
	Function of IntEmitter is selectedPaletteIndex();

	## Switches active palette by [index].
	Function is selectPalette(Int is index);

	## Placeholder handler for the Palette Edit button.
	Function is editPalette();

	## Returns the ARGB colors for the active palette (transparent + 256 basic colors).
	Function of Array of Int is activeColors();

	## Assigns a clicked palette [payload] to the currently armed swatch target, if any.
	Function is pickPaletteColor(String is payload);
}
