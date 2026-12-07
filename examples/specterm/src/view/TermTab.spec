#! Package specterm:view
#! Single shell tab session bundling [TerminalViewModel], [TerminalView], [ScrollView],
#! and per-tab Scroll Lock state.

Class is TermTab{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'scrap', ScrollView],
		['specterm', 'viewmodel', TerminalViewModel],
		['specterm', 'view', TerminalView]
	];

	String is title: '';
	TerminalViewModel is vm: TerminalViewModel();
	TerminalView is view: TerminalView();
	ScrollView is scroll: ScrollView();
	Boolean is scrollLocked: false;
	Boolean is overwriteMode: false;

	## Initializes a [TermTab] with [title], [vm], and font/input callbacks.
	replace Function is init(
		String is title: '',
		TerminalViewModel is vm: TerminalViewModel(),
		Function is onFontDelta: local Function(Float is _d){},
		Function is onFontReset: local Function(){},
		Function is onUserInput: local Function(){}
	){
		:title: title;
		:vm: vm;
		view: TerminalView(
			vm: vm,
			onFontDelta: onFontDelta,
			onFontReset: onFontReset,
			onUserInput: onUserInput
		);
		scroll: ScrollView(
			child: view,
			compact: true,
			showEndCaps: true,
			showJumpButtons: false
		);
	}

	## Syncs viewport dimensions, re-lays out scroll content, and snaps to bottom unless Scroll Lock is on.
	Function is syncViewportAndScrollBottom(){
		if { scroll:bounds:width <= 0 || scroll:bounds:height <= 0 } then { return; }
		view:viewportH: scroll:bounds:height;
		view:viewportTopY: scroll:bounds:y;
		view:markLayoutDirty();
		scroll:markLayoutDirty();
		scroll:onArrange(bounds: scroll:bounds);
		if { !scrollLocked || vm:buffer:inAltScreen } then {
			scroll:scrollTo(x: 0, y: 99999999, animate: false);
		}
	}

	## Polls PTY output, updates scroll height, and keeps the bottom line visible when unlocked and at tail.
	Function of Boolean is pollAndSync(){
		local Boolean is hasBounds: scroll:bounds:width > 0 && scroll:bounds:height > 0;
		if { hasBounds } then {
			view:viewportH: scroll:bounds:height;
			view:viewportTopY: scroll:bounds:y;
		}
		local Int is maxBefore: scroll:contentH - scroll:bounds:height;
		local Boolean is atBottom: maxBefore <= 0 || scroll:scrollY >= (maxBefore - 24);
		if { vm:poll() } then {
			if { hasBounds } then {
				view:markLayoutDirty();
				scroll:markLayoutDirty();
				scroll:onArrange(bounds: scroll:bounds);
				if { (!scrollLocked && atBottom) || vm:buffer:inAltScreen } then {
					scroll:scrollTo(x: 0, y: 99999999, animate: false);
				}
			}
			return true;
		}
		return false;
	}

	## Snaps scroll view to bottom on user input unless Scroll Lock is active.
	Function is handleUserInput(){
		if { !scrollLocked && !vm:buffer:inAltScreen } then {
			scroll:scrollTo(x: 0, y: 99999999, animate: false);
		}
	}

	## Toggles Insert/Overwrite mode (forwards `ESC [ 2 ~` to alt-screen TUI apps; handled on input in normal shells).
	Function is toggleOverwriteMode(){
		overwriteMode: !overwriteMode;
		view:overwriteMode: overwriteMode;
		if { vm:buffer:inAltScreen } then {
			vm:sendInput(text: "{{String:fromCodePoint(code: 27)}}[2~");
		}
	}

	## Terminates this tab's underlying PTY session.
	Function is shutdown(){
		vm:shutdown();
	}
}
