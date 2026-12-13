#! Package specdraw:coordinator:interfaces
#! Capability contract for the SpecDraw Palette panel and editor popover.

## Interface driving [PaletteView] and [PaletteEditorPopover].
Interface is IPaletteCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]]
	];

	## Selected palette dropdown index emitter.
	Function of IntEmitter is selectedPaletteIndex();

	## Revision emitter bumped whenever palettes, swatches, or editor state change.
	Function of IntEmitter is paletteRevision();

	## Whether the palette editor popover is open.
	Function of BoolEmitter is isPaletteEditorOpen();

	## Returns display names for all available palettes (`"Basic"` + custom palettes).
	Function of Array of String is paletteNames();

	## Reactive display name list emitter for palette dropdowns.
	Function of StringListEmitter is paletteNamesEmitter();

	## Returns `true` when the active palette is read-only (`"Basic"`).
	Function of Boolean is isActivePaletteReadOnly();

	## Returns the active palette name.
	Function of String is activePaletteName();

	## Returns the ARGB colors for the active palette.
	Function of Array of Int is activeColors();

	## Returns the currently selected swatch index inside the palette editor.
	Function of Int is selectedEditorSwatchIndex();

	## Switches active palette by [index].
	Function is selectPalette(Int is index);

	## Opens the palette editor popover.
	Function is editPalette();

	## Closes the palette editor popover.
	Function is closePaletteEditor();

	## Creates a new custom palette seeded with the classic 16 VGA colors.
	Function is createPalette();

	## Duplicates the active palette into a new editable custom palette.
	Function is duplicateActivePalette();

	## Renames the active custom palette to [name].
	Function is renameActivePalette(String is name);

	## Deletes the active custom palette (no-op for read-only `"Basic"`).
	Function is deleteActivePalette();

	## Selects swatch [index] in the palette editor.
	Function is selectEditorSwatch(Int is index);

	## Adds a new swatch to the active custom palette.
	Function is addPaletteSwatch();

	## Removes swatch [index] from the active custom palette.
	Function is removePaletteSwatch(Int is index);

	## Moves swatch at [fromIdx] to [toIdx] in the active custom palette.
	Function is reorderPaletteSwatch(Int is fromIdx, Int is toIdx);

	## Updates swatch [index] to [argb] in the active custom palette.
	Function is setPaletteSwatchColor(Int is index, Int is argb);

	## Assigns a clicked palette [payload] to the currently armed swatch target, if any.
	Function is pickPaletteColor(String is payload);
}
