#! Package specdraw:coordinator:interfaces
#! Capability contract for the About dialog.

## Interface driving [AboutDialogView].
Interface is IAboutCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter]
	];

	## Whether the About dialog is currently open.
	Function of BoolEmitter is isOpen();

	## Opens the About dialog.
	Function is open();

	## Closes the About dialog.
	Function is close();
}
