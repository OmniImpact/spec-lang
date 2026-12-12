#! Package specdraw
#! Entry point for SpecDraw 2D vector drawing application.

## Application entry point for SpecDraw.
Class is SpecDraw{
	replace [String] is namespace: ['specdraw'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'struct', [Array, Map]],
		['base', 'sys', Bundle],
		['base', 'suit', SuitApp],
		['specdraw', 'util', [FileStoreAdapter, SpecDrawConsts, SpecDrawStrings]],
		['specdraw', 'coordinator', SpecDrawCoordinator],
		['specdraw', 'view', SpecDrawView]
	];

	replace Function is init(Map of String is args){
		local Cli is cli: ();
		cli:parseOrExitMap(args: args);
		local Array of String is pos: cli:positionals();
		local String is initialFile: if({ pos:length() > 0 }, { pos:get(index: 0) }, { '' });

		local FileStoreAdapter is store: ();
		local SpecDrawCoordinator is coord: (fileStore: store, recentStore: store, settingsStore: store);
		local SuitApp is app: (
			title: SpecDrawStrings:APP_TITLE,
			width: SpecDrawConsts:DEFAULT_WIN_WIDTH,
			height: SpecDrawConsts:DEFAULT_WIN_HEIGHT,
			minWidth: SpecDrawConsts:MIN_WIN_WIDTH,
			minHeight: SpecDrawConsts:MIN_WIN_HEIGHT,
			centerOnOpen: true,
			iconSvg: Bundle():readText(path: 'resources/icons/app-icon.svg', default: '')
		);
		coord:onRequestExit: app:stop;
		if { initialFile:length() > 0 } then {
			coord:openPath(path: initialFile);
		}
		app:setRootView(view: SpecDrawView(coord: coord));
		app:run();
	}
}
