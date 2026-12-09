#! Package suitshape3d:coordinator:interfaces
#! Interface contract driving [Shape3DView] and [AboutDialog].

## Cohesive CIMV interface exposing reactive emitters, metadata queries, and menu/render intents.
Interface is IShape3DCoordinator{
	replace [String] is namespace: ['suitshape3d', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]]
	];

	## Registers app-level lifecycle callbacks from [Shape3DView:onAttach].
	##
	## @param onStop: Callback invoked to stop the [SuitApp] loop.
	## @param onTargetFps: Callback invoked with the new target FPS cap.
	## @param onRedraw: Callback invoked when menu/UI state requires a redraw.
	## @param onMenuStateChanged: Callback invoked when FPS or speed radio checks change.
	Function is bindViewCallbacks(
		Function() is onStop,
		Function(Int) is onTargetFps,
		Function() is onRedraw,
		Function() is onMenuStateChanged
	);

	## Returns the application display name.
	##
	## @return: App name string.
	Function of String is appName();

	## Returns the application description shown in the About dialog.
	##
	## @return: Description string.
	Function of String is appDescription();

	## Returns the formatted `<appName> v<version>` label.
	##
	## @return: Version label string.
	Function of String is versionLabel();

	## Returns the reactive running-state emitter.
	##
	## @return: Running [BoolEmitter].
	Function of BoolEmitter is running();

	## Returns the reactive About-dialog visibility emitter.
	##
	## @return: About-open [BoolEmitter].
	Function of BoolEmitter is aboutOpen();

	## Returns the reactive target-FPS emitter.
	##
	## @return: Target-FPS [IntEmitter].
	Function of IntEmitter is targetFps();

	## Returns the reactive rotation-speed percentage emitter.
	##
	## @return: Speed-percentage [IntEmitter].
	Function of IntEmitter is speedPercent();

	## Returns the reactive rotation-speed multiplier emitter (`0.5`, `1.0`, `2.0`).
	##
	## @return: Speed-multiplier [FloatEmitter].
	Function of FloatEmitter is speedMult();

	## Returns the reactive FPS status text emitter (`FPS: <n>`).
	##
	## @return: FPS [TextEmitter].
	Function of TextEmitter is fpsText();

	## Returns `true` when target FPS is `30`.
	##
	## @return: Checked state for 30 FPS menu item.
	Function of Boolean is isFps30();

	## Returns `true` when target FPS is `60`.
	##
	## @return: Checked state for 60 FPS menu item.
	Function of Boolean is isFps60();

	## Returns `true` when target FPS is unlocked (`0`).
	##
	## @return: Checked state for Unlocked menu item.
	Function of Boolean is isFpsUnlocked();

	## Returns `true` when rotation speed is `50%`.
	##
	## @return: Checked state for 0.5x speed menu item.
	Function of Boolean is isSpeed50();

	## Returns `true` when rotation speed is `100%`.
	##
	## @return: Checked state for 1.0x speed menu item.
	Function of Boolean is isSpeed100();

	## Returns `true` when rotation speed is `200%`.
	##
	## @return: Checked state for 2.0x speed menu item.
	Function of Boolean is isSpeed200();

	## Sets target framerate cap to 30 FPS.
	Function is setFps30();

	## Sets target framerate cap to 60 FPS.
	Function is setFps60();

	## Unlocks target framerate cap (`0`).
	Function is setFpsUnlocked();

	## Sets cube rotation speed to `0.5x` (`50%`).
	Function is setSpeed50();

	## Sets cube rotation speed to `1.0x` (`100%`).
	Function is setSpeed100();

	## Sets cube rotation speed to `2.0x` (`200%`).
	Function is setSpeed200();

	## Requests application exit.
	Function is requestQuit();

	## Opens the About dialog.
	Function is requestAbout();

	## Records a rendered frame from [SuitApp:onBeforeRenderUi].
	##
	## @param width: Current viewport width in pixels.
	## @param height: Current viewport height in pixels.
	## @param scale: Display scale factor.
	Function is onBeforeRenderUi(Int is width, Int is height, Float is scale);
}
