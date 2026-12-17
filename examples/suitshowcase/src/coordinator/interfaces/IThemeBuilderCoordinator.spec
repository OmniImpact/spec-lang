#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [ThemeBuilderView].

Interface is IThemeBuilderCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', Color],
		['base', 'suit', [Theme, Material]]
	];

	## Returns the active [Theme] for binding editors.
	Function of Theme is getTheme();

	## Returns all 9 theme [Material]s for anchor choices.
	Function of Array of Material is allThemeMaterials();

	## Returns the reactive cursor width label emitter.
	Function of TextEmitter is cursorWidthText();

	## Returns the initial secondary cursor color.
	Function of Color is initialSecondaryCursorColor();

	## Returns the initial cursor stroke style index (`0..5`).
	Function of Int is initialCursorStyleIndex();

	## Requests a UI redraw after material or style edits.
	Function is onEdited();

	## Handles tab change in the ThemeBuilder [TabContainer].
	Function is onTabChanged(Int is _idx);

	## Updates cursor width in points.
	Function is setCursorWidth(Float is v);

	## Updates cursor primary color.
	Function is setCursorPrimaryColor(Color is nextCol);

	## Updates cursor secondary color.
	Function is setCursorSecondaryColor(Color is nextCol);

	## Enables or disables cursor secondary color.
	Function is setCursorSecondaryEnabled(Boolean is next);

	## Selects cursor stroke style by dropdown index [idx].
	Function is selectCursorStyle(Int is idx);

	## Updates a semantic tint color by [key].
	Function is setTintColor(String is key, Color is nextCol);

	## Updates `theme:tints:positive`.
	Function is setTintPositive(Color is nextCol);

	## Updates `theme:tints:negative`.
	Function is setTintNegative(Color is nextCol);

	## Updates `theme:tints:neutral`.
	Function is setTintNeutral(Color is nextCol);

	## Updates `theme:tints:alert`.
	Function is setTintAlert(Color is nextCol);

	## Updates `theme:tints:hint`.
	Function is setTintHint(Color is nextCol);

	## Updates `theme:tints:passive`.
	Function is setTintPassive(Color is nextCol);

	## Updates `theme:sizes:baseTextPt`.
	Function is setBaseTextPt(Float is v);

	## Updates `theme:sizes:controlPaddingPt`.
	Function is setControlPaddingPt(Float is v);

	## Updates `theme:sizes:compactControlPaddingPt`.
	Function is setCompactControlPaddingPt(Float is v);

	## Updates `theme:sizes:scrollbarSizePt`.
	Function is setScrollbarSizePt(Float is v);

	## Updates `theme:sizes:compactScrollbarSizePt`.
	Function is setCompactScrollbarSizePt(Float is v);

	## Updates `theme:sizes:containerSpacingPt`.
	Function is setContainerSpacingPt(Float is v);

	## Updates `theme:sizes:containerPaddingPt`.
	Function is setContainerPaddingPt(Float is v);

	## Updates `theme:sizes:dividerRatio`.
	Function is setDividerRatio(Float is v);

	## Updates hover effect brightness (`-100..100`).
	Function is setHoverBrightness(Float is v);

	## Updates hover effect saturation (`-100..100`).
	Function is setHoverSaturation(Float is v);

	## Updates hover effect tint shift in degrees.
	Function is setHoverTint(Float is v);

	## Updates focus effect brightness (`-100..100`).
	Function is setFocusBrightness(Float is v);

	## Updates focus effect saturation (`-100..100`).
	Function is setFocusSaturation(Float is v);

	## Updates focus effect tint shift in degrees.
	Function is setFocusTint(Float is v);

	## Updates press effect brightness (`-100..100`).
	Function is setPressBrightness(Float is v);

	## Updates press effect saturation (`-100..100`).
	Function is setPressSaturation(Float is v);

	## Updates press effect tint shift in degrees.
	Function is setPressTint(Float is v);

	## Updates active effect brightness (`-100..100`).
	Function is setActiveBrightness(Float is v);

	## Updates active effect saturation (`-100..100`).
	Function is setActiveSaturation(Float is v);

	## Updates active effect tint shift in degrees.
	Function is setActiveTint(Float is v);
}
