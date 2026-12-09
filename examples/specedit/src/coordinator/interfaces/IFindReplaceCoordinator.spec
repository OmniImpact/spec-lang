#! Package specedit:coordinator:interfaces
#! Interface contract driving the in-editor Find & Replace bar ([FindReplaceBarView]).

Interface is IFindReplaceCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Reactive visibility, focus, query, mode, and status emitters.
	Function of BoolEmitter is getOpen();
	Function of BoolEmitter is getReplaceMode();
	Function of BoolEmitter is getFindInputFocused();
	Function of BoolEmitter is getReplaceInputFocused();
	Function of TextEmitter is getCountText();
	Function of BoolEmitter is getMatchCase();
	Function of BoolEmitter is getWholeWord();
	Function of BoolEmitter is getUseRegex();
	Function of BoolEmitter is getReplaceEnabled();
	Function of BoolEmitter is getHasMatches();

	## User commands.
	Function is onFindQueryChanged(String is query);
	Function is onFindSubmit(String is val);
	Function is onReplaceQueryChanged(String is replacement);
	Function is onReplaceSubmit(String is val);
	Function is toggleMatchCase();
	Function is toggleWholeWord();
	Function is toggleRegex();
	Function is setReplaceMode(Boolean is next);
	Function is findNext();
	Function is findPrev();
	Function is replaceCurrent();
	Function is replaceAll();
	Function is close();
}
