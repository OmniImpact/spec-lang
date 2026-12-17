#! Package suitshape3d:coordinator
#! CIMV Coordinator for SuitShape3D: owns reactive emitters, rotation speed, and FPS tracking.

## Implements [IShape3DCoordinator] to drive [Shape3DView] and [AboutDialog].
Class of IShape3DCoordinator is Shape3DCoordinator{
	replace [String] is namespace: ['suitshape3d', 'coordinator'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'sys', as Time()],
		['suitshape3d', 'coordinator', 'interfaces', IShape3DCoordinator],
		['suitshape3d', 'model', Shape3DModel],
		['suitshape3d', 'util', Shape3DConstants]
	];

	Shape3DModel is model: ();
	BoolEmitter is runningEmitter: (initial: true);
	BoolEmitter is aboutOpenEmitter: (initial: false);
	IntEmitter is targetFpsEmitter: (initial: Shape3DConstants:FPS_60);
	IntEmitter is speedPercentEmitter: (initial: Shape3DConstants:SPEED_100);
	FloatEmitter is speedMultEmitter: (initial: 1.0);
	TextEmitter is fpsTextEmitter: (initial: Shape3DConstants:INITIAL_FPS_TEXT);
	BoolEmitter is fps30CheckedEmitter: (initial: false);
	BoolEmitter is fps60CheckedEmitter: (initial: true);
	BoolEmitter is fpsUnlockedCheckedEmitter: (initial: false);
	BoolEmitter is speed50CheckedEmitter: (initial: false);
	BoolEmitter is speed100CheckedEmitter: (initial: true);
	BoolEmitter is speed200CheckedEmitter: (initial: false);

	local Int is fpsWindowStartMs: 0;
	local Int is frameCount: 0;
	local Float is emaFps: 0.0;

	## Returns the application display name.
	##
	## @return: App name string.
	replace Function of String is appName(){ model:appName }

	## Returns the application description.
	##
	## @return: Description string.
	replace Function of String is appDescription(){ model:description }

	## Returns the formatted `<appName> v<version>` label.
	##
	## @return: Version label string.
	replace Function of String is versionLabel(){ "{{model:appName}} v{{model:version}}" }

	## Returns the reactive running-state emitter.
	##
	## @return: Running [BoolEmitter].
	replace Function of BoolEmitter is running(){ runningEmitter }

	## Returns the reactive About-dialog visibility emitter.
	##
	## @return: About-open [BoolEmitter].
	replace Function of BoolEmitter is aboutOpen(){ aboutOpenEmitter }

	## Returns the reactive target-FPS emitter.
	##
	## @return: Target-FPS [IntEmitter].
	replace Function of IntEmitter is targetFps(){ targetFpsEmitter }

	## Returns the reactive rotation-speed percentage emitter.
	##
	## @return: Speed-percentage [IntEmitter].
	replace Function of IntEmitter is speedPercent(){ speedPercentEmitter }

	## Returns the reactive rotation-speed multiplier emitter.
	##
	## @return: Speed-multiplier [FloatEmitter].
	replace Function of FloatEmitter is speedMult(){ speedMultEmitter }

	## Returns the reactive FPS status text emitter.
	##
	## @return: FPS [TextEmitter].
	replace Function of TextEmitter is fpsText(){ fpsTextEmitter }

	## Returns the reactive checked-state emitter for the 30 FPS menu item.
	##
	## @return: Checked [BoolEmitter] for 30 FPS.
	replace Function of BoolEmitter is fps30Checked(){ fps30CheckedEmitter }

	## Returns the reactive checked-state emitter for the 60 FPS menu item.
	##
	## @return: Checked [BoolEmitter] for 60 FPS.
	replace Function of BoolEmitter is fps60Checked(){ fps60CheckedEmitter }

	## Returns the reactive checked-state emitter for the Unlocked FPS menu item.
	##
	## @return: Checked [BoolEmitter] for Unlocked FPS.
	replace Function of BoolEmitter is fpsUnlockedChecked(){ fpsUnlockedCheckedEmitter }

	## Returns the reactive checked-state emitter for the 0.5x speed menu item.
	##
	## @return: Checked [BoolEmitter] for 0.5x speed.
	replace Function of BoolEmitter is speed50Checked(){ speed50CheckedEmitter }

	## Returns the reactive checked-state emitter for the 1.0x speed menu item.
	##
	## @return: Checked [BoolEmitter] for 1.0x speed.
	replace Function of BoolEmitter is speed100Checked(){ speed100CheckedEmitter }

	## Returns the reactive checked-state emitter for the 2.0x speed menu item.
	##
	## @return: Checked [BoolEmitter] for 2.0x speed.
	replace Function of BoolEmitter is speed200Checked(){ speed200CheckedEmitter }

	## Updates target FPS to [fps] and emits menu checked states.
	##
	## @param fps: Target FPS (`30`, `60`, or `0` for unlocked).
	Function is setTargetFps(Int is fps){
		targetFpsEmitter:emit(value: fps);
		fps30CheckedEmitter:emit(value: fps == Shape3DConstants:FPS_30);
		fps60CheckedEmitter:emit(value: fps == Shape3DConstants:FPS_60);
		fpsUnlockedCheckedEmitter:emit(value: fps == Shape3DConstants:FPS_UNLOCKED);
	}

	## Updates rotation speed percentage to [pct], updates [speedMultEmitter], and emits menu checked states.
	##
	## @param pct: Speed percentage (`50`, `100`, or `200`).
	Function is setSpeedPercent(Int is pct){
		speedPercentEmitter:emit(value: pct);
		speedMultEmitter:emit(value: toFloat(value: pct) / 100.0);
		speed50CheckedEmitter:emit(value: pct == Shape3DConstants:SPEED_50);
		speed100CheckedEmitter:emit(value: pct == Shape3DConstants:SPEED_100);
		speed200CheckedEmitter:emit(value: pct == Shape3DConstants:SPEED_200);
	}

	## Sets target framerate cap to 30 FPS.
	replace Function is setFps30(){ setTargetFps(fps: Shape3DConstants:FPS_30); }

	## Sets target framerate cap to 60 FPS.
	replace Function is setFps60(){ setTargetFps(fps: Shape3DConstants:FPS_60); }

	## Unlocks target framerate cap (`0`).
	replace Function is setFpsUnlocked(){ setTargetFps(fps: Shape3DConstants:FPS_UNLOCKED); }

	## Sets cube rotation speed to `0.5x` (`50%`).
	replace Function is setSpeed50(){ setSpeedPercent(pct: Shape3DConstants:SPEED_50); }

	## Sets cube rotation speed to `1.0x` (`100%`).
	replace Function is setSpeed100(){ setSpeedPercent(pct: Shape3DConstants:SPEED_100); }

	## Sets cube rotation speed to `2.0x` (`200%`).
	replace Function is setSpeed200(){ setSpeedPercent(pct: Shape3DConstants:SPEED_200); }

	## Requests application exit.
	replace Function is requestQuit(){
		runningEmitter:emit(value: false);
	}

	## Opens the About dialog.
	replace Function is requestAbout(){
		aboutOpenEmitter:emit(value: true);
	}

	## Records a rendered frame from [SuitApp:onBeforeRenderUi].
	##
	## @param width: Current viewport width in pixels.
	## @param height: Current viewport height in pixels.
	## @param scale: Display scale factor.
	replace Function is onBeforeRenderUi(Int is width, Int is height, Float is scale){
		recordFrame(nowMs: monotonicMs());
	}

	## Updates the 200ms moving-average FPS emitter from monotonic [nowMs].
	##
	## @param nowMs: Monotonic timestamp in milliseconds.
	Function is recordFrame(Int is nowMs){
		if { fpsWindowStartMs == 0 } then {
			fpsWindowStartMs: nowMs;
			return;
		}
		frameCount++;
		local Int is fpsElapsed: nowMs - fpsWindowStartMs;
		if { fpsElapsed >= Shape3DConstants:FPS_WINDOW_MS } then {
			local Float is instFps: (toFloat(value: frameCount) * 1000.0) / toFloat(value: fpsElapsed);
			emaFps: if({ emaFps <= 0.0 }, { instFps }, { (emaFps * Shape3DConstants:FPS_EMA_PREV_WEIGHT) + (instFps * Shape3DConstants:FPS_EMA_CURR_WEIGHT) });
			local Int is displayFps: toInt(value: round(value: emaFps));
			fpsTextEmitter:emit(value: "FPS: {{displayFps}}");
			fpsWindowStartMs: nowMs;
			frameCount: 0;
		}
	}
}
