#! Package specifide:util
#! Concrete [IIdeHost] adapter delegating exit, redraw, theme, and UI-thread marshaling to [SuitApp].

## [SuitApp] adapter implementing [IIdeHost] without importing view-layer classes.
Class of IIdeHost is IdeHostAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['base', 'struct', Array],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'sys', [SpinLock, as Defer()]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, ITerminalSessionCoordinator]]
	];

	local SuitApp is app;
	local SpinLock is lock: ();
	local Array of Function is uiQueue: Array();
	local Function() is onFrameDrainCb: local Function(){};
	local Function(String, ITerminalSessionCoordinator, Function()) is onOpenTermWinCb:
		local Function(String is _t, ITerminalSessionCoordinator is _s, Function() is _c){};
	local Function() is onSyncTermWinCb: local Function(){};
	local Function() is onCloseTermWinCb: local Function(){};

	## Initializes [IdeHostAdapter] with [app] and installs the UI-thread action drain hook.
	replace Function is init(SuitApp is app){
		:app: app;
		:app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){
			drainUiQueue();
			local Function() is drainCb: onFrameDrainCb;
			drainCb();
		};
	}

	## Registers view-layer secondary terminal window callbacks from the composition root.
	Function is setTerminalWindowHooks(
		Function(String, ITerminalSessionCoordinator, Function()) is onOpen,
		Function() is onSync,
		Function() is onClose
	){
		onOpenTermWinCb: onOpen;
		onSyncTermWinCb: onSync;
		onCloseTermWinCb: onClose;
	}

	## Registers a non-blocking [action] run on the UI thread before every frame.
	Function is setOnFrameDrain(Function() is action){
		onFrameDrainCb: action;
	}

	## Clears callbacks and closes any open secondary window during teardown.
	Function is destroy(){
		closeTerminalWindow();
		onFrameDrainCb: local Function(){};
		onOpenTermWinCb: local Function(String is _t, ITerminalSessionCoordinator is _s, Function() is _c){};
		onSyncTermWinCb: local Function(){};
		onCloseTermWinCb: local Function(){};
	}

	local Function of Array of Function is takeUiQueueBatch(){
		local Array of Function is batch: Array();
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		times uiQueue:length() { (Int is i)
			batch:add(item: uiQueue:get(index: i));
		}
		uiQueue:clear();
		return batch;
	}

	local Function is drainUiQueue(){
		local Array of Function is batch: takeUiQueueBatch();
		times batch:length() { (Int is j)
			local Function is fn: batch:get(index: j);
			fn();
		}
	}

	replace Function is requestExit(){
		app:stop();
	}

	replace Function is requestUiRedraw(){
		app:requestUiRedraw();
	}

	replace Function is postUi(Function() is action){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		uiQueue:add(item: action);
		app:requestUiRedraw();
	}

	replace Function is openTerminalWindow(String is title, ITerminalSessionCoordinator is session, Function() is onClosed){
		local Function(String, ITerminalSessionCoordinator, Function()) is cb: onOpenTermWinCb;
		cb(title, session, onClosed);
	}

	replace Function is syncTerminalWindow(){
		local Function() is cb: onSyncTermWinCb;
		cb();
	}

	replace Function is closeTerminalWindow(){
		local Function() is cb: onCloseTermWinCb;
		cb();
	}

	replace Function is applyAppearance(ThemePreset is preset, Float is baseTextPt, Float is uiScaleFactor){
		local Theme is t: Theme:forPreset(preset: preset);
		t:sizes:baseTextPt: baseTextPt;
		t:sizes:uiScaleFactor: uiScaleFactor;
		app:setTheme(theme: t, markLayoutDirty: true);
		app:requestUiRedraw();
	}
}
