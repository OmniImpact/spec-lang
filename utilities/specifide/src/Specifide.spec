#! Package specifide
#! Entry point for `specifide` ("Specified - the Spec IDE").

## Application composition root wiring theme, ports, coordinators, and [IdeRootView].
Class is Specifide{
	replace [String] is namespace: ['specifide'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['specifide', 'coordinator', IdeCoordinator],
		['specifide', 'util', [
			AppConfigStoreAdapter, FileTreeProviderAdapter, IdeConstants, IdeHostAdapter, IdeIcons,
			ProjectInspectorAdapter, ProjectManifestStoreAdapter, ProjectScaffolderAdapter, RecentStoreAdapter
		]],
		['specifide', 'view', IdeRootView]
	];

	## Launches the Specified desktop IDE window.
	replace Function is init(){
		local SuitApp is app: (
			title: IdeConstants:APP_TITLE,
			width: IdeConstants:DEFAULT_WIDTH,
			height: IdeConstants:DEFAULT_HEIGHT,
			iconSvg: IdeIcons:shared:appIcon
		);
		app:setTheme(theme: Theme:forPreset(preset: ThemePreset:DARK));

		local IdeCoordinator is coord: (
			recentStore: RecentStoreAdapter(),
			configStore: AppConfigStoreAdapter(),
			inspector: ProjectInspectorAdapter(),
			manifestStore: ProjectManifestStoreAdapter(),
			fileTreeProvider: FileTreeProviderAdapter(),
			scaffolder: ProjectScaffolderAdapter(),
			host: IdeHostAdapter(app: app)
		);
		app:setRootView(view: IdeRootView(coord: coord));
		app:run();
		coord:destroy();
	}
}
