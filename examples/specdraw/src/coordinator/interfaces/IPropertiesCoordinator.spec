#! Package specdraw:coordinator:interfaces
#! Capability contract for the SpecDraw Properties panel.

## Interface driving [PropertiesView] (currently Page size, units, and background).
Interface is IPropertiesCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', GradientStop],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['specdraw', 'model', SwatchTarget]
	];

	## Whether the Page properties section is visible.
	Function of BoolEmitter is isPageVisible();

	## Whether the Shape properties section is visible.
	Function of BoolEmitter is isShapeVisible();

	## Whether the Rectangle corner-radius row is visible.
	Function of BoolEmitter is isRectCornerVisible();

	## Whether the Text / Text Box properties section is visible.
	Function of BoolEmitter is isTextVisible();

	## Whether the gradient secondary fill row is visible.
	Function of BoolEmitter is isGradientVisible();

	## Whether the linear gradient angle row is visible.
	Function of BoolEmitter is isLinearGradVisible();

	## Whether the solid fill swatch row is visible.
	Function of BoolEmitter is isSolidFillVisible();

	## Revision emitter for gradient stop list/selection changes.
	Function of IntEmitter is gradStopRev();

	## Selected gradient stop index emitter.
	Function of IntEmitter is selectedGradStopIndex();

	## Selected gradient stop offset percentage emitter (`0..100`).
	Function of FloatEmitter is selectedGradStopOffsetPct();

	## Selected gradient stop ARGB color emitter.
	Function of IntEmitter is selectedGradStopColor();

	## Selected gradient stop alpha percentage emitter (`0..100`).
	Function of FloatEmitter is selectedGradStopAlphaPct();

	## Whether removing the selected gradient stop is allowed (`stops > 2`).
	Function of BoolEmitter is canRemoveGradStop();

	## Returns the active shape's [GradientStop] list.
	Function of Array of GradientStop is activeGradStops();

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

	## Whether the document grid overlay is enabled.
	Function of BoolEmitter is pageGridEnabled();

	## Whether snapping to the document grid is enabled.
	Function of BoolEmitter is pageSnapToGrid();

	## Document grid spacing emitter (in document units).
	Function of FloatEmitter is pageGridSpacing();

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

	## Selected text shape content emitter.
	Function of TextEmitter is shapeTextContent();

	## Selected text shape font size emitter.
	Function of FloatEmitter is shapeFontSize();

	## Selected text shape bold emitter.
	Function of BoolEmitter is shapeTextBold();

	## Selected text shape italic emitter.
	Function of BoolEmitter is shapeTextItalic();

	## Selected text shape monospace emitter.
	Function of BoolEmitter is shapeTextMono();

	## Selected text shape alignment index emitter (`0` = Left, `1` = Center, `2` = Right).
	Function of IntEmitter is shapeTextAlignIndex();

	## Updates the active document width.
	Function is setPageWidth(Float is width);

	## Updates the active document height.
	Function is setPageHeight(Float is height);

	## Updates the active document unit (`0` = Pixels, `1` = Points).
	Function is setPageUnitIndex(Int is index);

	## Applies a dropped palette color [payload] to the active document background.
	Function is dropPageBackgroundColor(String is payload);

	## Enables or disables the document grid overlay.
	Function is setPageGridEnabled(Boolean is enabled);

	## Enables or disables snapping to the document grid.
	Function is setPageSnapToGrid(Boolean is enabled);

	## Updates the document grid spacing.
	Function is setPageGridSpacing(Float is spacing);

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

	## Returns the armed-state emitter for swatch [target].
	Function of BoolEmitter is isSwatchTargetArmed(SwatchTarget is target);

	## Returns the armed-state emitter for the page background swatch target.
	Function of BoolEmitter is isPageBgTargetArmed();

	## Returns the armed-state emitter for the shape border swatch target.
	Function of BoolEmitter is isBorderTargetArmed();

	## Returns the armed-state emitter for the shape primary fill swatch target.
	Function of BoolEmitter is isFill1TargetArmed();

	## Arms or toggles swatch [target] for click-to-assign from the palette.
	Function is armSwatchTarget(SwatchTarget is target);

	## Arms or toggles the page background swatch target.
	Function is armPageBgTarget();

	## Arms or toggles the shape border swatch target.
	Function is armBorderTarget();

	## Arms or toggles the shape primary fill swatch target.
	Function is armFill1Target();

	## Updates the selected shape's linear gradient angle in degrees.
	Function is setShapeGradAngle(Float is angle);

	## Selects gradient stop [index].
	Function is selectGradStop(Int is index);

	## Adds a gradient stop at normalized [offset] (`< 0` inserts at midpoint) and selects it.
	Function is addGradStop(Float is offset: -1.0);

	## Adds a gradient stop at the default midpoint offset.
	Function is addDefaultGradStop();

	## Removes the currently selected gradient stop (if more than 2 stops exist).
	Function is removeSelectedGradStop();

	## Removes gradient stop [index] (if more than 2 stops exist).
	Function is removeGradStop(Int is index);

	## Moves gradient stop [index] to normalized [offset01] (`0..1`), optionally committing undo.
	Function is setGradStopOffset(Int is index, Float is offset01, Boolean is commitUndo: true);

	## Sets the selected gradient stop offset in percent (`0..100`).
	Function is setSelectedGradStopOffsetPct(Float is pct);

	## Sets the selected gradient stop alpha in percent (`0..100`).
	Function is setSelectedGradStopAlphaPct(Float is pct);

	## Applies a dropped palette color [payload] to the selected gradient stop.
	Function is dropSelectedGradStopColor(String is payload);

	## Applies a dropped palette color [payload] to gradient stop [index].
	Function is dropGradStopColor(Int is index, String is payload);

	## Swaps the colors of gradient stops [fromIdx] and [toIdx] (for drag-sort).
	Function is swapGradStopColors(Int is fromIdx, Int is toIdx);

	## Updates the selected text shape's content.
	Function is setShapeTextContent(String is text);

	## Updates the selected text shape's font size in pixels/points.
	Function is setShapeFontSize(Float is size);

	## Updates whether the selected text shape uses bold weight.
	Function is setShapeTextBold(Boolean is bold);

	## Updates whether the selected text shape uses italic style.
	Function is setShapeTextItalic(Boolean is italic);

	## Updates whether the selected text shape uses monospace font.
	Function is setShapeTextMono(Boolean is mono);

	## Updates the selected text shape's horizontal alignment (`0` = Left, `1` = Center, `2` = Right).
	Function is setShapeTextAlignIndex(Int is index);
}
