#! Package specifide:view:tools
#! View-layer secondary window host managing a standalone [TerminalPaneView] inside [SuitSecondaryWindow].

## Owns the standalone Theo secondary terminal window and its [TerminalPaneView] lifecycle.
Class is TerminalWindowHost{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'suit', [SuitApp, SuitSecondaryWindow]],
		['specifide', 'coordinator', 'interfaces', ITerminalSessionCoordinator],
		['specifide', 'view', 'tools', TerminalPaneView]
	];

	local SuitApp is app;
	local SuitSecondaryWindow is activeSecWin: ();
	local [TerminalPaneView] is activePaneSlot: [];
	local Boolean is hasSecWin: false;

	## Initializes [TerminalWindowHost] with [app].
	replace Function is init(SuitApp is app){
		:app: app;
	}

	local Function is disposeActivePane(){
		if { activePaneSlot:length() > 0 } then {
			activePaneSlot:get(index: 0):dispose();
			activePaneSlot: [];
		}
	}

	## Opens a standalone secondary terminal window hosting [session], calling [onClosed] on close.
	Function is open(String is title, ITerminalSessionCoordinator is session, Function() is onClosed){
		close();
		local TerminalWindowHost is selfRef: :;
		local TerminalPaneView is pane: (session: session);
		activePaneSlot: [pane];
		activeSecWin: app:openSecondaryWindow(
			title: title,
			width: 900,
			height: 560,
			root: pane:scroll,
			onCloseRequest: local Function of Boolean(){
				selfRef:hasSecWin: false;
				selfRef:activeSecWin: SuitSecondaryWindow();
				selfRef:disposeActivePane();
				onClosed();
				true
			}
		);
		if { !activeSecWin:isOpen() } then {
			disposeActivePane();
			activeSecWin: SuitSecondaryWindow();
			hasSecWin: false;
			onClosed();
			return;
		}
		hasSecWin: true;
	}

	## Syncs the active secondary terminal pane viewport after PTY output arrives.
	Function is sync(){
		if { hasSecWin && activePaneSlot:length() > 0 } then {
			activePaneSlot:get(index: 0):syncAndScroll(scrollLocked: false);
		}
	}

	## Closes the secondary window (if open) and disposes its [TerminalPaneView].
	Function is close(){
		if { hasSecWin } then {
			hasSecWin: false;
			app:closeSecondaryWindow(sec: activeSecWin);
			activeSecWin: SuitSecondaryWindow();
		}
		disposeActivePane();
	}
}
