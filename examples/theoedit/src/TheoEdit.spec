#! Package theoedit
#! CLI entry point for theoedit: parses command-line options and launches TheoApp.

Class is TheoEdit{
	replace [String] is namespace: ['theoedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'theo', [TheoApp, TheoScreen]],
		['base', 'struct', Map],
		['theoedit', 'vm', EditorViewModel],
		['theoedit', 'view', EditorFrame]
	];

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();

		local String is filePath: cli:positionals():get(index: 0, default: '');
		local TheoApp is app: ();
		local EditorViewModel is vm: (filePath: filePath);
		local EditorFrame is rootFrame: (
			vm: vm,
			onQuit: { app:quit(); }
		);
		local TheoScreen is screen: (root: rootFrame);
		rootFrame:bindScreen(screen: screen);
		app:run(screen: screen);
	}
}
