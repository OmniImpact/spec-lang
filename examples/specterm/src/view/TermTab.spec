#! Package specterm:view
#! Single shell tab view bundling [ITerminalSessionCoordinator], [TerminalView], and [ScrollView].

Class is TermTab{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'scrap', ScrollView],
		['base', 'wardrobe', 'terminal', TerminalView],
		['specterm', 'coordinator', 'interfaces', ITerminalSessionCoordinator]
	];

	Int is tabId: 0;
	ITerminalSessionCoordinator is coord;
	TerminalView is view;
	ScrollView is scroll: ();
	Boolean is scrollLocked: false;

	## Initializes a [TermTab] with [tabId], [coord], and font/input callbacks.
	replace Function is init(
		Int is tabId: 0,
		ITerminalSessionCoordinator is coord,
		Function is onFontDelta: local Function(Float is _d){},
		Function is onFontReset: local Function(){},
		Function is onUserInput: local Function(){}
	){
		:tabId: tabId;
		:coord: coord;
		view: TerminalView(
			session: coord,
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
		if { coord:shouldSnapToBottom(atBottom: true, scrollLocked: scrollLocked) } then {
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
		if { coord:poll() } then {
			if { hasBounds } then {
				view:markLayoutDirty();
				scroll:markLayoutDirty();
				scroll:onArrange(bounds: scroll:bounds);
				if { coord:shouldSnapToBottom(atBottom: atBottom, scrollLocked: scrollLocked) } then {
					scroll:scrollTo(x: 0, y: 99999999, animate: false);
				}
			}
			return true;
		}
		return false;
	}

	## Snaps scroll view to bottom on user input unless Scroll Lock is active.
	Function is handleUserInput(){
		if { coord:shouldSnapToBottom(atBottom: true, scrollLocked: scrollLocked) } then {
			scroll:scrollTo(x: 0, y: 99999999, animate: false);
		}
	}

	## Disposes the tab's views and releases callback closures.
	Function is dispose(){
		view:onFontDelta: local Function(Float is _d){};
		view:onFontReset: local Function(){};
		view:onUserInput: local Function(){};
		view:dispose();
		scroll:dispose();
	}
}
