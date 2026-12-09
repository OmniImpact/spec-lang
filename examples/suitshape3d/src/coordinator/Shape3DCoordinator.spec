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

	local Int is fpsWindowStartMs: 0;
	local Int is frameCount: 0;
	local Float is emaFps: 0.0;

	Function() is onStop: {};
	Function(Int) is onTargetFps: local Function(Int is fps){};
	Function() is onRedraw: {};
	Function() is onMenuStateChanged: {};

	## Registers app-level lifecycle callbacks from [Shape3DView:onAttach].
	##
	## @param onStop: Callback invoked to stop the [SuitApp] loop.
	## @param onTargetFps: Callback invoked with the new target FPS cap.
	## @param onRedraw: Callback invoked when menu/UI state requires a redraw.
	## @param onMenuStateChanged: Callback invoked when FPS or speed radio checks change.
	replace Function is bindViewCallbacks(
		Function() is onStop,
		Function(Int) is onTargetFps,
		Function() is onRedraw,
		Function() is onMenuStateChanged
	){
		:onStop: onStop;
		:onTargetFps: onTargetFps;
		:onRedraw: onRedraw;
		:onMenuStateChanged: onMenuStateChanged;
	}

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

	## Returns `true` when target FPS is `30`.
	##
	## @return: Checked state for 30 FPS.
	replace Function of Boolean is isFps30(){ targetFpsEmitter:current() == Shape3DConstants:FPS_30 }

	## Returns `true` when target FPS is `60`.
	##
	## @return: Checked state for 60 FPS.
	replace Function of Boolean is isFps60(){ targetFpsEmitter:current() == Shape3DConstants:FPS_60 }

	## Returns `true` when target FPS is unlocked (`0`).
	##
	## @return: Checked state for Unlocked FPS.
	replace Function of Boolean is isFpsUnlocked(){ targetFpsEmitter:current() == Shape3DConstants:FPS_UNLOCKED }

	## Returns `true` when rotation speed is `50%`.
	##
	## @return: Checked state for 0.5x speed.
	replace Function of Boolean is isSpeed50(){ speedPercentEmitter:current() == Shape3DConstants:SPEED_50 }

	## Returns `true` when rotation speed is `100%`.
	##
	## @return: Checked state for 1.0x speed.
	replace Function of Boolean is isSpeed100(){ speedPercentEmitter:current() == Shape3DConstants:SPEED_100 }

	## Returns `true` when rotation speed is `200%`.
	##
	## @return: Checked state for 2.0x speed.
	replace Function of Boolean is isSpeed200(){ speedPercentEmitter:current() == Shape3DConstants:SPEED_200 }

	## Updates target FPS to [fps], updates menu state, and requests redraw.
	##
	## @param fps: Target FPS (`30`, `60`, or `0` for unlocked).
	Function is setTargetFps(Int is fps){
		targetFpsEmitter:emit(value: fps);
		onTargetFps(fps);
		onMenuStateChanged();
		onRedraw();
	}

	## Updates rotation speed percentage to [pct], updates [speedMultEmitter], and requests redraw.
	##
	## @param pct: Speed percentage (`50`, `100`, or `200`).
	Function is setSpeedPercent(Int is pct){
		speedPercentEmitter:emit(value: pct);
		speedMultEmitter:emit(value: toFloat(value: pct) / 100.0);
		onMenuStateChanged();
		onRedraw();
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
		onStop();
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
