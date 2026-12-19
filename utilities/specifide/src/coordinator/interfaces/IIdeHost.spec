#! Package specifide:coordinator:interfaces
#! Outbound host port for window exit, UI redraw, and folder-picker presentation.

## Outbound host port isolating `SuitApp` and platform window operations from [IdeCoordinator].
Interface is IIdeHost{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['specifide', 'coordinator', 'interfaces', ITerminalSessionCoordinator]
	];

	## Requests that the host exit the application event loop.
	Function is requestExit();

	## Requests an asynchronous UI redraw.
	Function is requestUiRedraw();

	## Marshals [action] onto the UI thread for safe widget/emitter updates.
	Function is postUi(Function() is action);

	## Opens a standalone secondary terminal window hosting [session], invoking [onClosed] when closed by the user.
	Function is openTerminalWindow(String is title, ITerminalSessionCoordinator is session, Function() is onClosed);

	## Syncs the standalone secondary terminal window viewport after PTY output arrives.
	Function is syncTerminalWindow();

	## Closes the currently open standalone secondary terminal window, if any.
	Function is closeTerminalWindow();

	## Applies theme preset, base UI text size, and UI zoom factor to the active host window.
	Function is applyAppearance(ThemePreset is preset, Float is baseTextPt, Float is uiScaleFactor);
}

## No-op [IIdeHost] implementation for headless unit tests and teardown.
Class of IIdeHost is NoOpIdeHost{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IIdeHost]
	];

	Boolean is exitRequested: false;
	Int is redrawCount: 0;
	Boolean is secondaryOpen: false;
	String is lastSecondaryTitle: '';

	replace Function is requestExit(){
		exitRequested: true;
	}

	replace Function is requestUiRedraw(){
		redrawCount: redrawCount + 1;
	}

	replace Function is postUi(Function() is action){
		action();
	}

	replace Function is openTerminalWindow(String is title, ITerminalSessionCoordinator is _session, Function() is _onClosed){
		secondaryOpen: true;
		lastSecondaryTitle: title;
	}

	replace Function is syncTerminalWindow(){}

	replace Function is closeTerminalWindow(){
		secondaryOpen: false;
	}

	replace Function is applyAppearance(ThemePreset is _preset, Float is _baseTextPt, Float is _uiScaleFactor){}
}
