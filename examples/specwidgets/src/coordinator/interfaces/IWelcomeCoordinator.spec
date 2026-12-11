#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the Welcome screen.

## Capability contract for the initial Welcome screen.
Interface is IWelcomeCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, StringListEmitter, TextEmitter]]
	];

	## Whether the Welcome screen is visible.
	Function of BoolEmitter is isWelcomeVisible();

	## List of recent file paths for display.
	Function of StringListEmitter is recentFiles();

	## Whether the recent files list is currently empty.
	Function of BoolEmitter is isRecentEmpty();

	## Visibility emitter for recent file slot [index].
	Function of BoolEmitter is recentSlotVisible(Int is index);

	## Label emitter for recent file slot [index].
	Function of TextEmitter is recentSlotLabel(Int is index);

	## Creates a new 400x300 widget and opens the editor.
	Function is newWidget();

	## Opens the file picker to load an existing `.json` widget.
	Function is requestOpen();

	## Opens the recent file at [index].
	Function is openRecentAt(Int is index);

	## Removes the recent file at [index] from the recent list.
	Function is removeRecentAt(Int is index);
}
