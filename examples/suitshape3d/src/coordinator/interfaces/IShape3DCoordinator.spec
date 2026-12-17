#! Package suitshape3d:coordinator:interfaces
#! Interface contract driving [Shape3DView] and [AboutDialog].

## Cohesive CIMV interface exposing reactive emitters, metadata queries, and menu/render intents.
Interface is IShape3DCoordinator{
	replace [String] is namespace: ['suitshape3d', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]]
	];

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

	## Returns the reactive checked-state emitter for the 30 FPS menu item.
	##
	## @return: Checked [BoolEmitter] for 30 FPS.
	Function of BoolEmitter is fps30Checked();

	## Returns the reactive checked-state emitter for the 60 FPS menu item.
	##
	## @return: Checked [BoolEmitter] for 60 FPS.
	Function of BoolEmitter is fps60Checked();

	## Returns the reactive checked-state emitter for the Unlocked FPS menu item.
	##
	## @return: Checked [BoolEmitter] for Unlocked FPS.
	Function of BoolEmitter is fpsUnlockedChecked();

	## Returns the reactive checked-state emitter for the 0.5x speed menu item.
	##
	## @return: Checked [BoolEmitter] for 0.5x speed.
	Function of BoolEmitter is speed50Checked();

	## Returns the reactive checked-state emitter for the 1.0x speed menu item.
	##
	## @return: Checked [BoolEmitter] for 1.0x speed.
	Function of BoolEmitter is speed100Checked();

	## Returns the reactive checked-state emitter for the 2.0x speed menu item.
	##
	## @return: Checked [BoolEmitter] for 2.0x speed.
	Function of BoolEmitter is speed200Checked();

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
