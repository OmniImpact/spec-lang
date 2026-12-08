#! Package specedit
#! Composition root for SpecEdit (wires Model -> ViewModel -> View -> SuitApp).

Class is SpecEdit{
	replace [String] is namespace: ['specedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'view', EditorView]
	];

	replace Function is init(Map of String is args){
		EditorView(
			vm: EditorViewModel(
				files: Cli():parseOrExit():positionals()
			)
		):build():run();
	}
}
