#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface driving the main-area `Settings` tab.

## Feature coordinator interface for app appearance, editor defaults, and build configuration navigation.
Interface is ISettingsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'struct', Array]
	];

	## Ordered sidebar category labels (`['Appearance', 'Editor', 'Build Config']`).
	Function of Array of String is categoryLabels();

	## Ordered theme preset labels (`['Light', 'Dark']`).
	Function of Array of String is themeLabels();

	## Ordered UI zoom labels (`['70%', '100%', '115%', '130%']`).
	Function of Array of String is zoomLabels();

	## Active navigation route name (`'appearance'`, `'editor'`, `'build'`).
	Function of TextEmitter is selectedRoute();

	## Active sidebar category index.
	Function of IntEmitter is selectedCategoryIdx();

	## Active theme preset index (`0 = Light`, `1 = Dark`).
	Function of IntEmitter is themePresetIdx();

	## Active UI zoom index (`0 = 70%`, `1 = 100%`, `2 = 115%`, `3 = 130%`).
	Function of IntEmitter is zoomPresetIdx();

	## Base UI font size in points.
	Function of FloatEmitter is baseTextPt();

	## Editor font offset relative to base UI font size.
	Function of FloatEmitter is docTextDeltaPt();

	## Default monospace toggle for the code editor.
	Function of BoolEmitter is defaultMonospace();

	## Default word-wrap toggle for the code editor.
	Function of BoolEmitter is defaultWrap();

	## Default line-numbers toggle for the code editor.
	Function of BoolEmitter is defaultLineNumbers();

	## Default hidden-files visibility toggle for Project Explorer.
	Function of BoolEmitter is defaultShowHidden();

	## Undo history limit represented as a float for [NumberInput].
	Function of FloatEmitter is undoLimit();

	## Selects settings category by sidebar index.
	Function is selectCategoryByIndex(Int is idx);

	## Selects theme preset by segmented index (`0 = Light`, `1 = Dark`).
	Function is selectThemeByIndex(Int is idx);

	## Selects UI zoom preset by segmented index.
	Function is selectZoomByIndex(Int is idx);

	## Sets base UI font size in points.
	Function is setBaseTextPt(Float is next);

	## Resets base UI font size to `10.0pt`.
	Function is resetBaseTextPt();

	## Sets editor font size offset in points.
	Function is setDocTextDelta(Float is next);

	## Resets editor font offset to `0.0pt`.
	Function is resetDocTextDelta();

	## Resets theme, zoom, and font sizes to defaults.
	Function is resetAppearance();

	## Updates default monospace setting.
	Function is setDefaultMonospace(Boolean is next);

	## Updates default word-wrap setting.
	Function is setDefaultWrap(Boolean is next);

	## Updates default line-numbers setting.
	Function is setDefaultLineNumbers(Boolean is next);

	## Updates default hidden-files setting.
	Function is setDefaultShowHidden(Boolean is next);

	## Updates undo limit from [NumberInput].
	Function is setUndoLimitFloat(Float is next);

	## Resets undo limit to default (`200`).
	Function is resetUndoLimit();
}
