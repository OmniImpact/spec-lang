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

	## Whether the Shape properties section is visible.
	Function of BoolEmitter is isShapeVisible();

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

	## Selected shape border thickness emitter.
	Function of FloatEmitter is shapeBorderWidth();

	## Selected shape border ARGB color emitter.
	Function of IntEmitter is shapeBorderColor();

	## Selected shape fill ARGB color emitter.
	Function of IntEmitter is shapeFillColor();

	## Updates the active document width.
	Function is setPageWidth(Float is width);

	## Updates the active document height.
	Function is setPageHeight(Float is height);

	## Updates the active document unit (`0` = Pixels, `1` = Points).
	Function is setPageUnitIndex(Int is index);

	## Applies a dropped palette color [payload] to the active document background.
	Function is dropPageBackgroundColor(String is payload);

	## Updates the selected shape's border thickness.
	Function is setShapeBorderWidth(Float is width);

	## Applies a dropped palette color [payload] to the selected shape's border.
	Function is dropShapeBorderColor(String is payload);

	## Applies a dropped palette color [payload] to the selected shape's fill.
	Function is dropShapeFillColor(String is payload);
}
