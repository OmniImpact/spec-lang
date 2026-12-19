#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for the inline Find & Replace bar.

## Exposes reactive Find & Replace emitters and actions.
Interface is IFindReplaceCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Emits whether the Find & Replace bar is visible.
	Function of BoolEmitter is getOpen();

	## Emits whether Replace inputs/controls are expanded.
	Function of BoolEmitter is getReplaceMode();

	## Emits focus requests for the Find text input.
	Function of BoolEmitter is getFindInputFocused();

	## Emits focus requests for the Replace text input.
	Function of BoolEmitter is getReplaceInputFocused();

	## Emits the match count summary (e.g. `'1 of 3'`, `'0 results'`).
	Function of TextEmitter is getCountText();

	## Emits whether case-sensitive matching is enabled.
	Function of BoolEmitter is getMatchCase();

	## Emits whether whole-word matching is enabled.
	Function of BoolEmitter is getWholeWord();

	## Emits whether regular-expression matching is enabled.
	Function of BoolEmitter is getUseRegex();

	## Emits whether Replace actions are currently enabled.
	Function of BoolEmitter is getReplaceEnabled();

	## Emits whether at least one match exists in the active buffer.
	Function of BoolEmitter is getHasMatches();

	## Updates the search query and refreshes matches.
	Function is onFindQueryChanged(String is query);

	## Updates the replacement text used by [replaceCurrent] and [replaceAll].
	Function is onReplaceQueryChanged(String is replacement);

	## Handles Enter pressed in the Find input (navigates to next match).
	Function is onFindSubmit(String is value);

	## Handles Enter pressed in the Replace input (replaces current match).
	Function is onReplaceSubmit(String is value);

	## Toggles case-sensitive matching.
	Function is toggleMatchCase();

	## Toggles whole-word matching.
	Function is toggleWholeWord();

	## Toggles regular-expression matching.
	Function is toggleRegex();

	## Shows or hides Replace mode based on [enabled].
	Function is setReplaceMode(Boolean is enabled);

	## Selects and highlights the next match.
	Function is findNext();

	## Selects and highlights the previous match.
	Function is findPrev();

	## Replaces the currently selected match and advances.
	Function is replaceCurrent();

	## Replaces all matches in the active buffer.
	Function is replaceAll();

	## Closes the Find & Replace bar and clears highlights.
	Function is close();
}
