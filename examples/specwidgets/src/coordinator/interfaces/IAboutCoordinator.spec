#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the About dialog.

## Capability contract for the About dialog.
Interface is IAboutCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter]
	];

	## Whether the About dialog is open.
	Function of BoolEmitter is isOpen();

	## Opens the About dialog.
	Function is open();

	## Closes the About dialog.
	Function is close();
}
