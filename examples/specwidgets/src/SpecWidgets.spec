#! Package specwidgets
#! Entry point for Spectacular Widgets (editor + in-process Run-mode controller and widget windows).

## Application entry point for Spectacular Widgets.
Class is SpecWidgets{
	replace [String] is namespace: ['specwidgets'];

	merge [[String]] is using: [
		['base', 'sys', Bundle],
		['base', 'cli', Cli],
		['base', 'fabric', ThemePreset],
		['base', 'signal', SignalBag],
		['base', 'struct', [Array, Map]],
		['base', 'suit', [SuitApp, Theme]],
		['specwidgets', 'util', [FileStoreAdapter, RunnerHostAdapter, SpecWidgetsConsts, SpecWidgetsStrings]],
		['specwidgets', 'coordinator', SpecWidgetsCoordinator],
		['specwidgets', 'view', SpecWidgetsView]
	];

	replace Function is init(Map of String is args){
		local Cli is cli: ();
		cli:parseOrExitMap(args: args);
		local Array of String is pos: cli:positionals();
		local String is initialFile: if({ pos:length() > 0 }, { pos:get(index: 0) }, { '' });

		local FileStoreAdapter is store: ();
		local RunnerHostAdapter is runner: ();
		local SpecWidgetsCoordinator is coord: (fileStore: store, recentStore: store, runnerHost: runner);
		local SuitApp is app: (
			title: SpecWidgetsStrings:APP_TITLE,
			width: SpecWidgetsConsts:DEFAULT_WIN_WIDTH,
			height: SpecWidgetsConsts:DEFAULT_WIN_HEIGHT,
			minWidth: SpecWidgetsConsts:MIN_WIN_WIDTH,
			minHeight: SpecWidgetsConsts:MIN_WIN_HEIGHT,
			centerOnOpen: true,
			iconSvg: Bundle():readText(path: 'resources/icons/app-icon.svg', default: '')
		);
		runner:bindApp(app: app);
		runner:onRunEnded: coord:pollRunState;
		coord:onRequestExit: app:stop;
		if { initialFile:length() > 0 } then {
			coord:openPath(path: initialFile);
		}
		local SignalBag is appBag: ();
		appBag:track(slot: 'title', emitter: coord:windowTitle(), collector: coord:windowTitle():collect(onEmit: app:setTitle));
		app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _s){
			coord:pollRunState();
		};
		local SpecWidgetsView is view: (coord: coord);
		app:setTheme(theme: Theme:forPreset(preset: ThemePreset:DARK));
		app:setRootView(view: view);
		app:setMenuBar(menuBar: view:getMenuBar());
		app:run();
		appBag:clear();
		runner:stopRun();
		coord:destroy();
	}
}
