#! Package theofractal
#! CLI entry point for TheoFractal: an interactive terminal fractal explorer built with Theo.

Class is TheoFractal{
	replace [String] is namespace: ['theofractal'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'theo', [TheoApp, TheoScreen, TheoTheme]],
		['base', 'struct', Map],
		['theofractal', 'coordinator', ExplorerCoordinator],
		['theofractal', 'view', ExplorerFrame]
	];

	replace Function is init(Map of String is args){
		Cli():parseOrExit();
		local TheoApp is app: (theme: TheoTheme());
		local ExplorerCoordinator is coord: (onQuit: app:quit);
		local ExplorerFrame is mainFrame: (coord: coord);
		local TheoScreen is screen: (root: mainFrame);
		app:run(screen: screen);
	}
}
