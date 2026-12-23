#! Package specdraw
#! Entry point for SpecDraw 2D vector drawing application.

## Application entry point for SpecDraw.
Class is SpecDraw{
	replace [String] is namespace: ['specdraw'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'fabric', ThemePreset],
		['base', 'media', MediaRegistry],
		['base', 'signal', SignalBag],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [Bundle, as Dir(), as File()]],
		['base', 'suit', [SuitApp, Theme]],
		['pluginlib', 'ffmpeg', FfmpegBackend],
		['pluginlib', 'stb', StbImageBackend],
		['specdraw', 'util', [DrawHostAdapter, FileStoreAdapter, SpecDrawConsts, SpecDrawStrings]],
		['specdraw', 'coordinator', SpecDrawCoordinator],
		['specdraw', 'view', SpecDrawView]
	];

	replace Function is init(Map of String is args){
		MediaRegistry:shared:register(backend: StbImageBackend());
		MediaRegistry:shared:register(backend: FfmpegBackend());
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
			iconSvg: loadAppIconSvg()
		);
		coord:onRequestExit: app:stop;
		coord:bindHost(host: DrawHostAdapter(app: app));
		if { initialFile:length() > 0 } then {
			coord:openPath(path: initialFile);
		}
		local SignalBag is appBag: ();
		appBag:track(slot: 'title', emitter: coord:windowTitle(), collector: coord:windowTitle():collect(onEmit: app:setTitle));
		appBag:track(slot: 'theme', emitter: coord:themePreset(), collector: coord:themePreset():collect(
			onEmit: local Function(ThemePreset is preset){
				app:setTheme(theme: Theme:forPreset(preset: preset));
			}
		));
		local SpecDrawView is view: (coord: coord);
		app:setTheme(theme: Theme:forPreset(preset: coord:themePreset():current()));
		app:setRootView(view: view);
		app:setMenuBar(menuBar: view:getMenuBar());
		app:run();
		appBag:clear();
		coord:destroy();
	}

	local Function of String is loadAppIconSvg(){
		local Bundle is b: ();
		local String is bundled: b:readText(path: 'resources/icons/app-icon.svg', default: '');
		if { bundled:length() > 0 } then { return bundled; }
		if { fileExists(path: 'resources/icons/app-icon.svg') } then {
			return fileRead(path: 'resources/icons/app-icon.svg', default: '');
		}
		if { fileExists(path: 'examples/specdraw/resources/icons/app-icon.svg') } then {
			return fileRead(path: 'examples/specdraw/resources/icons/app-icon.svg', default: '');
		}
		local String is exeRel: exeDir() . '/../examples/specdraw/resources/icons/app-icon.svg';
		if { fileExists(path: exeRel) } then {
			return fileRead(path: exeRel, default: '');
		}
		return '';
	}
}
