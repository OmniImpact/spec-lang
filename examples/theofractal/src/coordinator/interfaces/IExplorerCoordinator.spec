#! Package theofractal:coordinator:interfaces
#! Cohesive CIMV interface contract for the TheoFractal interactive explorer.

## Exposes reactive rendering/dialog emitters and user intent methods for [ExplorerFrame], [FractalCanvas], and [NavOverlay].
Interface is IExplorerCoordinator{
	replace [String] is namespace: ['theofractal', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]]
	];

	## Reactive fractal-selected state.
	Function of BoolEmitter is hasFractalEmitter();

	## Reactive antialiasing toggle state.
	Function of BoolEmitter is antialiasing();

	## Reactive palette-rotation toggle state.
	Function of BoolEmitter is paletteRotate();

	## Reactive Help modal open state.
	Function of BoolEmitter is helpOpen();

	## Reactive performance metrics title for the bottom bar.
	Function of TextEmitter is metricsTitle();

	## Monotonic render revision emitter incremented whenever the canvas needs repainting.
	Function of IntEmitter is renderVersion();

	## Available fractal dropdown option labels.
	Function of [String] is fractalOptions();

	## Returns `true` when a fractal is currently selected.
	Function of Boolean is hasFractal();

	## Updates the canvas pixel dimensions ([w], [h]) and refreshes cached pixels if needed.
	Function is setCanvasSize(Int is w, Int is h);

	## Returns the current cached RGB pixel buffer.
	Function of [Int] is currentPixels();

	## Returns the current cached pixel buffer width.
	Function of Int is currentPixelWidth();

	## Returns the current cached pixel buffer height.
	Function of Int is currentPixelHeight();

	## Computes or returns cached RGB pixels for viewport size ([w], [h]).
	Function of [Int] is ensurePixels(Int is w, Int is h);

	## Selects a fractal by display [name].
	Function is selectFractal(String is name);

	## Selects a color theme by display [name].
	Function is selectTheme(String is name);

	## Enables or disables supersampled antialiasing.
	Function is setAntialiasing(Boolean is enabled);

	## Enables or disables palette rotation animation.
	Function is setPaletteRotate(Boolean is enabled);

	## Pans the viewport left.
	Function is panLeft();

	## Pans the viewport right.
	Function is panRight();

	## Pans the viewport up.
	Function is panUp();

	## Pans the viewport down.
	Function is panDown();

	## Zooms the viewport in.
	Function is zoomIn();

	## Zooms the viewport out.
	Function is zoomOut();

	## Resets the viewport to the active fractal's default bounds.
	Function is resetView();

	## Opens the Help overlay.
	Function is openHelp();

	## Closes the Help overlay.
	Function is closeHelp();

	## Quits the application.
	Function is quit();

	## Advances palette rotation animation on each tick; returns `true` if redraw needed.
	Function of Boolean is tickPalette();

	## Handles a keyboard shortcut ([key], [ctrl]); returns `true` if consumed.
	Function of Boolean is handleShortcut(String is key, Boolean is ctrl);

	## Handles a frame key event ([key], [ctrl], [isChar]); returns `true` if consumed.
	Function of Boolean is handleKey(String is key, Boolean is ctrl, Boolean is isChar);
}
