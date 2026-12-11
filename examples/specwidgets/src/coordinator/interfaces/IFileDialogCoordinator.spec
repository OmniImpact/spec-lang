#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the File Open/Save dialog.

## Capability contract for driving [FileDialog] from [EditorView].
Interface is IFileDialogCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Whether the file dialog is open.
	Function of BoolEmitter is getOpen();

	## Whether the dialog is in Save mode.
	Function of BoolEmitter is getSaveMode();

	## Dialog title emitter.
	Function of TextEmitter is getTitle();

	## Suggested file name emitter.
	Function of TextEmitter is getSuggestedName();

	## Invoked when the user confirms file selection.
	Function is onSelected(Array of String is paths);

	## Invoked when the user cancels the dialog.
	Function is cancel();
}
