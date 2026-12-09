#! Package specedit:coordinator:interfaces
#! Interface contract driving the status-bar syntax highlighter selector ([SelectDropdown]).

Interface is ISyntaxCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]]
	];

	## Reactive dropdown options, selected index, and visibility.
	Function of StringListEmitter is getOptions();
	Function of IntEmitter is getSelectedIndex();
	Function of BoolEmitter is getVisible();

	## Selects syntax mode by dropdown option index.
	Function is selectByIndex(Int is idx);
}
