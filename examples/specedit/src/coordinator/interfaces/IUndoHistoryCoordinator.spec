#! Package specedit:coordinator:interfaces
#! Interface contract driving the Undo History timeline popover ([UndoHistoryPopoverView]).

Interface is IUndoHistoryCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, ListEmitter]]
	];

	## Reactive popover visibility and formatted timeline rows emitter.
	Function of BoolEmitter is getOpen();
	Function of ListEmitter of Array of String is getRows();

	## User commands.
	Function is setOpen(Boolean is next);
	Function is restoreRow(Int is rowIdx);
}
