#! Package specedit:coordinator:interfaces
#! Interface contract driving the Find Across Files popover ([FileSearchPopoverView]).

Interface is IFileSearchCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]]
	];

	## Reactive popover state emitters.
	Function of BoolEmitter is getOpen();
	Function of BoolEmitter is getQueryInputFocused();
	Function of BoolEmitter is getFilterInputFocused();
	Function of BoolEmitter is getMatchCase();
	Function of BoolEmitter is getWholeWord();
	Function of TextEmitter is getStatusText();
	Function of StringListEmitter is getLocationLabels();
	Function of IntEmitter is getSelectedLocationIndex();
	Function of StringListEmitter is getResultLabels();

	## User commands.
	Function is onQueryChanged(String is query);
	Function is onFilterChanged(String is filter);
	Function is onSearchSubmit(String is val);
	Function is toggleMatchCase();
	Function is toggleWholeWord();
	Function is selectLocation(Int is idx);
	Function is runSearch();
	Function is selectResult(Int is idx);
	Function is close();
}
