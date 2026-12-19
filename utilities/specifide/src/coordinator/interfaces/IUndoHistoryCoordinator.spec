#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for the Undo History popover timeline.

## Exposes reactive Undo History state and row restoration callback.
Interface is IUndoHistoryCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, ListEmitter]],
		['base', 'struct', Array]
	];

	## Emits whether the Undo History popover is open.
	Function of BoolEmitter is getOpen();

	## Emits formatted timeline rows (`[time, type, summary, action]`).
	Function of ListEmitter of Array of String is getRows();

	## Sets Undo History popover visibility to [next].
	Function is setOpen(Boolean is next);

	## Restores the document history to the step represented by [rowIdx].
	Function is restoreRow(Int is rowIdx);
}
