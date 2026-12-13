#! Package base:suit
#! Per-instance cross-thread state shared between [SuitApp]'s main OS thread and secondary UI thread.

Class is SuitAppState{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', SpinLock],
		['base', 'sys', as Defer()]
	];

	local |Boolean| is running: false;
	local |Boolean| is uiDirty: true;
	local |Boolean| is cursorDirty: true;
	local |Int| is targetFps: 0;
	local |Int| is targetCursor: 0;
	local |Int| is overrideCursor: -1;
	local |Boolean| is cursorVisibleFlag: true;
	local |Int| is uiRenderUs: 0;
	local |Int| is uiRenderGen: 0;

	local SpinLock is sizeLock: ();
	local Int is targetW: 1024;
	local Int is targetH: 680;
	local Float is targetScale: 1.0;

	replace Function is init(Int is width: 800, Int is height: 600, Float is scale: 1.0, Int is targetFps: 0){
		targetW: if({ width > 0 }, { width }, { 800 });
		targetH: if({ height > 0 }, { height }, { 600 });
		targetScale: scale;
		:targetFps:set(value: if({ targetFps > 0 }, { targetFps }, { 0 }));
	}

	## Starts the run loop state with the initial viewport dimensions and DPI scale.
	Function is beginRun(Int is width, Int is height, Float is scale){
		sizeLock:lock();
		Defer:push(action: { sizeLock:unlock(); });
		targetW: width;
		targetH: height;
		targetScale: scale;
		running:set(value: true);
		uiDirty:set(value: true);
	}

	## Stops the run loop.
	Function is stop(){
		running:set(value: false);
	}

	## Returns `true` while the app run loop is active.
	Function of Boolean is isRunning(){
		return running:get();
	}

	## Marks the Layer 1 UI as needing a redraw.
	Function is markUiDirty(){
		uiDirty:set(value: true);
	}

	## Atomically reads and clears the UI dirty flag.
	Function of Boolean is consumeUiDirty(){
		return uiDirty:cas(expected: true, desired: false);
	}

	## Sets the target UI framerate cap (`0` = unlocked).
	Function is setTargetFps(Int is fps){
		targetFps:set(value: if({ fps > 0 }, { fps }, { 0 }));
	}

	## Returns the current target UI framerate cap (`0` = unlocked).
	Function of Int is getTargetFps(){
		return targetFps:get();
	}

	## Records the latest UI frame render duration and published generation.
	Function is recordUiFrame(Int is elapsedUs, Int is gen, Boolean is animating){
		uiRenderUs:set(value: elapsedUs);
		uiRenderGen:set(value: gen);
		if { animating } then {
			uiDirty:set(value: true);
		}
	}

	## Returns the last measured Layer 1 UI render duration in microseconds.
	Function of Int is lastUiRenderUs(){
		return uiRenderUs:get();
	}

	## Returns the last published Layer 1 frame generation.
	Function of Int is lastUiGen(){
		return uiRenderGen:get();
	}

	## Updates the requested cursor shape; optionally forces re-application on the window thread.
	Function is setTargetCursor(Int is shape, Boolean is force: false){
		targetCursor:set(value: shape);
		if { force } then {
			cursorDirty:set(value: true);
		}
	}

	## Returns the currently requested cursor shape (preferring [overrideCursor] when active).
	Function of Int is getTargetCursor(){
		local Int is ov: overrideCursor:get();
		if { ov >= 0 } then { return ov; }
		return targetCursor:get();
	}

	## Sets an override cursor ID (`>= 0`) that takes precedence over `Node:cursorAt` until cleared.
	Function is setCursorOverride(Int is id){
		overrideCursor:set(value: id);
		cursorDirty:set(value: true);
	}

	## Clears the active cursor override, restoring `Node:cursorAt` hit-testing.
	Function is clearCursorOverride(){
		overrideCursor:set(value: -1);
		cursorDirty:set(value: true);
	}

	## Atomically reads and clears the forced cursor-dirty flag.
	Function of Boolean is consumeCursorDirty(){
		return cursorDirty:cas(expected: true, desired: false);
	}

	## Sets OS/Suit cursor visibility and marks cursor state dirty.
	Function is setCursorVisible(Boolean is visible){
		cursorVisibleFlag:set(value: visible);
		cursorDirty:set(value: true);
	}

	## Returns `true` when the cursor is visible.
	Function of Boolean is isCursorVisible(){
		return cursorVisibleFlag:get();
	}

	## Updates viewport dimensions and DPI scale if changed, marking UI dirty when updated.
	Function of Boolean is updateViewport(Int is width, Int is height, Float is scale){
		sizeLock:lock();
		Defer:push(action: { sizeLock:unlock(); });
		if { width != targetW || height != targetH || scale != targetScale } then {
			targetW: width;
			targetH: height;
			targetScale: scale;
			uiDirty:set(value: true);
			return true;
		}
		return false;
	}

	## Invokes [action] with a consistent `(width, height, scale)` viewport snapshot.
	Function is withViewport(Function(Int, Int, Float) is action){
		sizeLock:lock();
		local Int is w: targetW;
		local Int is h: targetH;
		local Float is sc: targetScale;
		sizeLock:unlock();
		action(w, h, sc);
	}
}
