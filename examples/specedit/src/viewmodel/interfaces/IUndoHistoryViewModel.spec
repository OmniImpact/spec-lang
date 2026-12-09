#! Package specedit:viewmodel:interfaces
#! Interface contract driving the Undo History timeline popover ([UndoHistoryPopoverView]).

Interface is IUndoHistoryViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, IntEmitter]]
	];

	## Reactive popover visibility and change-revision emitters.
	Function of BoolEmitter is getOpen();
	Function of IntEmitter is getRevision();

	## Formatted timeline data computed by the ViewModel.
	Function of Array of Array of String is rows();
	Function of Array of Int is stepIndices();
	Function of Int is currentCursorIndex();

	## User commands.
	Function is setOpen(Boolean is next);
	Function is restoreStep(Int is stepIdx);
}
