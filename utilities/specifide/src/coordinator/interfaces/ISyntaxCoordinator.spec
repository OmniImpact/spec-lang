#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for syntax highlighting language selection.

## Exposes reactive syntax dropdown emitters and selection callback.
Interface is ISyntaxCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]]
	];

	## Emits display labels for the syntax selector dropdown.
	Function of StringListEmitter is getOptions();

	## Emits the active selected index in [getOptions].
	Function of IntEmitter is getSelectedIndex();

	## Emits whether the syntax selector is visible.
	Function of BoolEmitter is getVisible();

	## Selects the syntax highlighter at [idx] in [getOptions].
	Function is selectByIndex(Int is idx);
}
