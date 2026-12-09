#! Package specedit:viewmodel:interfaces
#! Interface contract driving the SpecEdit [FileDialog].

Interface is IFileDialogViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Reactive file dialog state.
	Function of BoolEmitter is getOpen();
	Function of BoolEmitter is getSaveMode();
	Function of BoolEmitter is getDirectoryMode();
	Function of TextEmitter is getTitle();
	Function of TextEmitter is getSuggestedName();
	Function of Boolean is isAllowMultiple();

	## Dialog actions.
	Function is onSelected(Array of String is paths);
	Function is cancel();
}
