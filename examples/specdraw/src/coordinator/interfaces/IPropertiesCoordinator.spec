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

	## Whether the Rectangle corner-radius row is visible.
	Function of BoolEmitter is isRectCornerVisible();

	## Whether the gradient secondary fill row is visible.
	Function of BoolEmitter is isGradientVisible();

	## Whether the linear gradient angle row is visible.
	Function of BoolEmitter is isLinearGradVisible();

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

	## Selected shape corner radius emitter.
	Function of FloatEmitter is shapeCornerRadius();

	## Selected shape fill mode index emitter (`0` = Solid, `1` = Linear, `2` = Radial).
	Function of IntEmitter is shapeFillKindIndex();

	## Selected shape border ARGB color emitter.
	Function of IntEmitter is shapeBorderColor();

	## Selected shape fill ARGB color emitter.
	Function of IntEmitter is shapeFillColor();

	## Selected shape secondary gradient ARGB color emitter.
	Function of IntEmitter is shapeFillColor2();

	## Selected shape linear gradient angle emitter (degrees).
	Function of FloatEmitter is shapeGradAngle();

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

	## Updates the selected rectangle's corner radius.
	Function is setShapeCornerRadius(Float is radius);

	## Updates the selected shape's fill mode (`0` = Solid, `1` = Linear, `2` = Radial).
	Function is setShapeFillKindIndex(Int is index);

	## Applies a dropped palette color [payload] to the selected shape's border.
	Function is dropShapeBorderColor(String is payload);

	## Applies a dropped palette color [payload] to the selected shape's primary fill.
	Function is dropShapeFillColor(String is payload);

	## Applies a dropped palette color [payload] to the selected shape's secondary gradient fill.
	Function is dropShapeFillColor2(String is payload);

	## Returns the armed-state emitter for swatch target [targetId].
	Function of BoolEmitter is isSwatchTargetArmed(String is targetId);

	## Arms or toggles swatch target [targetId] for click-to-assign from the palette.
	Function is armSwatchTarget(String is targetId);

	## Updates the selected shape's linear gradient angle in degrees.
	Function is setShapeGradAngle(Float is angle);
}
