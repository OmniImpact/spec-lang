#! Package specifide:util
#! Concrete [IIdeHost] adapter delegating exit, redraw, and UI-thread marshaling to [SuitApp].

## [SuitApp] adapter implementing [IIdeHost].
Class of IIdeHost is IdeHostAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['base', 'struct', Array],
		['base', 'suit', [SuitApp, SuitSecondaryWindow, Theme]],
		['base', 'sys', [SpinLock, as Defer()]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, ITerminalSessionCoordinator]],
		['specifide', 'view', 'tools', TerminalPaneView]
	];

	local SuitApp is app;
	local SpinLock is lock: ();
	local Array of Function is uiQueue: Array();
	local Function() is onFrameDrainCb: local Function(){};
	local SuitSecondaryWindow is activeSecWin: ();
	local [TerminalPaneView] is activeTermPaneSlot: [];
	local Boolean is hasSecWin: false;

	## Initializes [IdeHostAdapter] with [app] and installs the UI-thread action drain hook.
	replace Function is init(SuitApp is app){
		:app: app;
		:app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){
			drainUiQueue();
			local Function() is drainCb: onFrameDrainCb;
			drainCb();
		};
	}

	## Registers a non-blocking [action] run on the UI thread before every frame.
	Function is setOnFrameDrain(Function() is action){
		onFrameDrainCb: action;
	}

	## Clears the frame-drain callback and closes any open secondary window during teardown.
	Function is destroy(){
		closeTerminalWindow();
		onFrameDrainCb: local Function(){};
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
		closeTerminalWindow();
		local IdeHostAdapter is selfRef: :;
		local TerminalPaneView is pane: (session: session);
		activeTermPaneSlot: [pane];
		activeSecWin: app:openSecondaryWindow(
			title: title,
			width: 900,
			height: 560,
			root: pane:scroll,
			onCloseRequest: local Function of Boolean(){
				selfRef:hasSecWin: false;
				selfRef:activeSecWin: SuitSecondaryWindow();
				selfRef:disposeActiveTermPane();
				onClosed();
				true
			}
		);
		if { !activeSecWin:isOpen() } then {
			pane:dispose();
			activeTermPaneSlot: [];
			activeSecWin: SuitSecondaryWindow();
			hasSecWin: false;
			onClosed();
			return;
		}
		hasSecWin: true;
	}

	replace Function is syncTerminalWindow(){
		if { hasSecWin && activeTermPaneSlot:length() > 0 } then {
			activeTermPaneSlot:get(index: 0):syncAndScroll(scrollLocked: false);
		}
	}

	local Function is disposeActiveTermPane(){
		if { activeTermPaneSlot:length() > 0 } then {
			activeTermPaneSlot:get(index: 0):dispose();
			activeTermPaneSlot: [];
		}
	}

	replace Function is closeTerminalWindow(){
		if { hasSecWin } then {
			hasSecWin: false;
			app:closeSecondaryWindow(sec: activeSecWin);
			activeSecWin: SuitSecondaryWindow();
		}
		disposeActiveTermPane();
	}

	replace Function is applyAppearance(ThemePreset is preset, Float is baseTextPt, Float is uiScaleFactor){
		local Theme is t: Theme:forPreset(preset: preset);
		t:sizes:baseTextPt: baseTextPt;
		t:sizes:uiScaleFactor: uiScaleFactor;
		app:setTheme(theme: t, markLayoutDirty: true);
		app:requestUiRedraw();
	}
}
