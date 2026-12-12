#! Package specdraw:coordinator:interfaces
#! Capability contract for the SpecDraw Properties panel.

## Interface driving [PropertiesView] (currently Page size, units, and background).
Interface is IPropertiesCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter]]
	];

	## Whether the Page properties section is visible.
	Function of BoolEmitter is isPageVisible();

	## Whether the empty-properties hint is visible.
	Function of BoolEmitter is isEmptyVisible();

	## Page width emitter.
	Function of FloatEmitter is pageWidth();

	## Page height emitter.
	Function of FloatEmitter is pageHeight();

	## Page unit dropdown index emitter (`0` = Pixels, `1` = Points).
	Function of IntEmitter is pageUnitIndex();

	## Page background ARGB color emitter.
	Function of IntEmitter is pageBackgroundColor();

	## Updates the active document width.
	Function is setPageWidth(Float is width);

	## Updates the active document height.
	Function is setPageHeight(Float is height);

	## Updates the active document unit (`0` = Pixels, `1` = Points).
	Function is setPageUnitIndex(Int is index);

	## Applies a dropped palette color [payload] to the active document background.
	Function is dropPageBackgroundColor(String is payload);
}
