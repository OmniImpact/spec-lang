#! Package specifide
#! Entry point for `specifide` ("Specifide - the Spec IDE").

## Application composition root wiring theme, `ThreadScope`, ports, coordinators, and [IdeRootView].
Class is Specifide{
	replace [String] is namespace: ['specifide'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'sys', as Stderr()],
		['base', 'sys', 'thread', ThreadScope],
		['specifide', 'coordinator', IdeCoordinator],
		['specifide', 'coordinator', 'interfaces', IPtyPort],
		['specifide', 'util', [
			AppConfigStoreAdapter, AppRunnerAdapter, AppSettingsStoreAdapter, BuildServiceAdapter, DapSessionAdapter,
			FileStoreAdapter, FileTreeProviderAdapter, FileWatcherAdapter, IdeConstants, IdeHostAdapter, IdeIcons,
			ParserServiceAdapter, ProjectInspectorAdapter, ProjectManifestStoreAdapter,
			ProjectScaffolderAdapter, ProjectSettingsStoreAdapter, PtyPortAdapter, RecentStoreAdapter
		]],
		['specifide', 'view', IdeRootView],
		['specifide', 'view', 'tools', TerminalWindowHost]
	];

	## Launches the Specifide desktop IDE window with background parser and PTY workers.
	replace Function is init(){
		local SuitApp is app: (
			title: IdeConstants:APP_TITLE,
			width: IdeConstants:DEFAULT_WIDTH,
			height: IdeConstants:DEFAULT_HEIGHT,
			iconSvg: IdeIcons:shared:appIcon
		);
		app:setTheme(theme: Theme:forPreset(preset: ThemePreset:DARK));

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is err){
				Stderr:line("[specifide] worker error: {{err:description}}");
				return true;
			},
			body: local Function(ThreadScope is scope){
			local IdeHostAdapter is host: (app: app);
			local TerminalWindowHost is termWinHost: (app: app);
			host:setTerminalWindowHooks(
				onOpen: termWinHost:open,
				onSync: termWinHost:sync,
				onClose: termWinHost:close
			);
			local ParserServiceAdapter is parserSvc: (spawnTask: local Function(Function is task){
				scope:spawn(task: task);
			});
			local IdeCoordinator is coord: (
				recentStore: RecentStoreAdapter(),
				configStore: AppConfigStoreAdapter(),
				appSettingsStore: AppSettingsStoreAdapter(),
				inspector: ProjectInspectorAdapter(),
				manifestStore: ProjectManifestStoreAdapter(),
				fileTreeProvider: FileTreeProviderAdapter(),
				fileStore: FileStoreAdapter(),
				fileWatcher: FileWatcherAdapter(
					spawnTask: local Function(Function is task){
						scope:spawn(task: task);
					},
					host: host,
					enableWorker: true
				),
				settingsStore: ProjectSettingsStoreAdapter(),
				parserService: parserSvc,
				ptyFactory: local Function of IPtyPort(){
					return PtyPortAdapter(spawnTask: local Function(Function is task){
						scope:spawn(task: task);
					}) as IPtyPort;
				},
				buildService: BuildServiceAdapter(
					spawnTask: local Function(Function is task){
						scope:spawn(task: task);
					},
					host: host,
					enableWorker: true
				),
				appRunner: AppRunnerAdapter(
					spawnTask: local Function(Function is task){
						scope:spawn(task: task);
					},
					host: host,
					enableWorker: true
				),
				debugSession: DapSessionAdapter(
					spawnTask: local Function(Function is task){
						scope:spawn(task: task);
					},
					host: host,
					enableWorker: true
				),
				spawnTask: local Function(Function is task){
					scope:spawn(task: task);
				},
				enableWorkers: true,
				useHeadlessBuild: true,
				scaffolder: ProjectScaffolderAdapter(),
				host: host
			);
			local IdeRootView is rootView: (coord: coord);
			host:setOnFrameDrain(action: local Function(){
				if { coord:drainBackgroundWork() } then {
					rootView:syncActiveTerminal();
				}
			});
			parserSvc:start(host: host);
			app:interceptClose: true;
			app:onCloseRequest: local Function of Boolean(){
				coord:requestQuit();
				return false;
			};
			app:setRootView(view: rootView);
			app:run();
			coord:destroy();
			host:destroy();
			}
		);
	}
}
