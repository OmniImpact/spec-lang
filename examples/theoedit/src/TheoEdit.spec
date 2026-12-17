#! Package theoedit
#! Composition root for theoedit: parses command-line options and wires CIMV coordinators, frames, and TheoScreen.

## Entry point and screen-stack router for the TheoEdit TUI text editor.
Class is TheoEdit{
	replace [String] is namespace: ['theoedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'theo', [Frame, TheoApp, TheoScreen]],
		['base', 'struct', Map],
		['theoedit', 'coordinator', EditorCoordinator],
		['theoedit', 'coordinator', 'interfaces', IFileManagerCoordinator],
		['theoedit', 'util', DiskFileStore],
		['theoedit', 'view', [EditorFrame, FileManagerFrame]]
	];

	local TheoScreen is screen: (root: Frame());

	## Pushes a [FileManagerFrame] onto [screen] for [fmCoord].
	##
	## @param fmCoord: File manager coordinator contract.
	local Function is pushFileManager(IFileManagerCoordinator is fmCoord){
		screen:push(frame: FileManagerFrame(coord: fmCoord));
	}

	## Parses CLI flags, wires [EditorCoordinator] and [EditorFrame], and runs [TheoApp].
	##
	## @param args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();

		local String is filePath: cli:positionals():get(index: 0, default: '');
		local TheoApp is app: ();
		local EditorCoordinator is coord: (filePath: filePath, fileStore: DiskFileStore());
		local EditorFrame is rootFrame: (coord: coord);
		screen: TheoScreen(root: rootFrame);
		coord:bindCallbacks(
			onQuit: app:quit,
			onPushFileManager: pushFileManager,
			onPopFileManager: screen:pop
		);
		app:run(screen: screen);
	}
}
