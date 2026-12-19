#! Package specifide:view:tools
#! Single terminal tab pane bundling [ITerminalSessionCoordinator], [TerminalView], and [ScrollView].

## Renders one live terminal session inside `TerminalsView`.
Class is TerminalPaneView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'scrap', ScrollView],
		['base', 'wardrobe', 'terminal', TerminalView],
		['specifide', 'coordinator', 'interfaces', ITerminalSessionCoordinator]
	];

	Int is tabId: 0;
	ITerminalSessionCoordinator is session;
	TerminalView is view;
	ScrollView is scroll: ();

	## Initializes a [TerminalPaneView] bound to [tabId] and [session].
	replace Function is init(Int is tabId: 0, ITerminalSessionCoordinator is session){
		:tabId: tabId;
		:session: session;
		view: TerminalView(session: session);
		scroll: ScrollView(
			child: view,
			compact: true,
			showEndCaps: true,
			showJumpButtons: false
		);
	}

	## Syncs viewport bounds and snaps to bottom when [scrollLocked] is false and at tail.
	Function is syncAndScroll(Boolean is scrollLocked){
		if { scroll:bounds:width <= 0 || scroll:bounds:height <= 0 } then { return; }
		local Int is maxBefore: scroll:contentH - scroll:bounds:height;
		local Boolean is atBottom: maxBefore <= 0 || scroll:scrollY >= (maxBefore - 24);
		view:markLayoutDirty();
		scroll:markLayoutDirty();
		scroll:onArrange(bounds: scroll:bounds);
		if { session:shouldSnapToBottom(atBottom: atBottom, scrollLocked: scrollLocked) } then {
			scroll:scrollTo(x: 0, y: 99999999, animate: false);
		}
	}

	## Disposes child views on tab close or teardown.
	Function is dispose(){
		view:dispose();
		scroll:dispose();
	}
}
