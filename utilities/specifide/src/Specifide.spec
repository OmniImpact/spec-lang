#! Package specifide
#! Composition root for Specified (`specifide`).

## Entrypoint wiring `IdeCoordinator`, outbound adapters, and `IdeRootView` into `SuitApp`.
Class is Specifide{
	replace [String] is namespace: ['specifide'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'fabric', ThemePreset],
		['base', 'struct', Array],
		['base', 'suit', [SuitApp, Theme]],
		['specifide', 'coordinator', IdeCoordinator],
		['specifide', 'util', [IdeConstants, IdeHostAdapter, IdeIcons, ProjectInspectorAdapter, ProjectScaffolderAdapter, RecentStoreAdapter]],
		['specifide', 'view', IdeRootView]
	];

	replace Function is init(){
		local Cli is cli: Cli():parseOrExit();
		local String is dirArg: cli:getString(name: 'dir');
		if { dirArg == '' } then {
			local Array of String is pos: cli:positionals();
			if { pos:length() > 0 } then {
				dirArg: pos:get(index: 0);
			}
		}

		local SuitApp is app: (
			title: IdeConstants:APP_TITLE,
			width: IdeConstants:DEFAULT_WIDTH,
			height: IdeConstants:DEFAULT_HEIGHT,
			centerOnOpen: true,
			iconSvg: IdeIcons:shared:appIcon
		);
		local Theme is theme: Theme:forPreset(preset: ThemePreset:DARK);
		app:setTheme(theme: theme);

		local IdeHostAdapter is host: (app: app);
		local IdeCoordinator is coord: (
			recentStore: RecentStoreAdapter(),
			inspector: ProjectInspectorAdapter(),
			scaffolder: ProjectScaffolderAdapter(),
			host: host
		);
		if { dirArg != '' } then {
			coord:openProjectDir(dirPath: dirArg);
		}

		app:setRootView(view: IdeRootView(coord: coord));
		app:run(durationMs: 0);
		coord:destroy();
	}
}
