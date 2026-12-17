#! Package specdraw:coordinator:interfaces
#! Capability contract for the Welcome dialog overlay.

## Interface driving [WelcomeDialogView] (New, Open, Open Recent with invalidation/removal).
Interface is IWelcomeCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, StringListEmitter, TextEmitter]]
	];

	## Whether the Welcome dialog is open over the main window.
	Function of BoolEmitter is isOpen();

	## Whether the recent-files list is currently empty.
	Function of BoolEmitter is isRecentEmpty();

	## List of recent file paths for display.
	Function of StringListEmitter is recentFiles();

	## Visibility emitter for recent file slot [index].
	Function of BoolEmitter is recentSlotVisible(Int is index);

	## Display label emitter for recent file slot [index].
	Function of TextEmitter is recentSlotLabel(Int is index);

	## Creates a new blank drawing and dismisses the Welcome dialog.
	Function is newDrawing();

	## Opens the file-chooser dialog to open an existing drawing.
	Function is requestOpen();

	## Opens the recent drawing at [index], pruning it if the file no longer exists.
	Function is openRecentAt(Int is index);

	## Removes the recent drawing entry at [index] from the persisted list.
	Function is removeRecentAt(Int is index);

	## Dismisses the Welcome dialog.
	Function is close();
}
