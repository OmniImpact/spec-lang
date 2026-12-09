#! Package specedit:coordinator:interfaces
#! Interface contract driving the SpecEdit [FileDialog].

Interface is IFileDialogCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Reactive dialog configuration emitters.
	Function of BoolEmitter is getOpen();
	Function of BoolEmitter is getSaveMode();
	Function of BoolEmitter is getDirectoryMode();
	Function of TextEmitter is getTitle();
	Function of TextEmitter is getSuggestedName();
	Function of Boolean is isAllowMultiple();

	## Dialog completion commands.
	Function is onSelected(Array of String is paths);
	Function is cancel();
}
