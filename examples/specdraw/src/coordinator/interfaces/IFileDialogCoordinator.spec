#! Package specdraw:coordinator:interfaces
#! Capability contract for driving [FileDialog].

## Interface binding [FileDialog] emitters and callbacks.
Interface is IFileDialogCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Whether the file dialog is open.
	Function of BoolEmitter is getOpen();

	## Whether the file dialog is in save mode.
	Function of BoolEmitter is getSaveMode();

	## Dialog title emitter.
	Function of TextEmitter is getTitle();

	## Suggested filename emitter.
	Function of TextEmitter is getSuggestedName();

	## Handles selected file [paths].
	Function is onSelected(Array of String is paths);

	## Cancels and closes the file dialog.
	Function is cancel();
}
