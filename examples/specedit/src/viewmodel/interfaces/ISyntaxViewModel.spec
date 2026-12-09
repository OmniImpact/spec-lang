#! Package specedit:viewmodel:interfaces
#! Interface contract driving the status-bar syntax-language selector ([SelectDropdown]).

Interface is ISyntaxViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter]]
	];

	## Reactive syntax dropdown state.
	Function of StringListEmitter is getOptions();
	Function of IntEmitter is getSelectedIndex();
	Function of BoolEmitter is getVisible();

	## User syntax selection command.
	Function is selectByIndex(Int is idx);
}
