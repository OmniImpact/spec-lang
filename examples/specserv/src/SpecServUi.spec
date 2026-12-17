#! Package specserv
#! Theo TUI application (`specservui`) to configure `specserv` JSON files and start/stop `specserv`.

Class is SpecServUi{
	replace [String] is namespace: ['specserv'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'core', SpecError],
		['base', 'theo', [TheoApp, TheoScreen, TheoTheme]],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'sys', as Process()],
		['specserv', 'coordinator', SpecServCoordinator],
		['specserv', 'util', [ServerConfigStoreAdapter, ServerControlAdapter]],
		['specserv', 'view', SpecServFrame]
	];

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();
		local String is cfgPath: cli:getString(name: 'config', default: 'specserv.json');
		local String is logFilePath: cli:getString(name: 'log-file');

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _err){ true },
			body: local Function(ThreadScope is _scope){
				local TheoApp is app: (theme: TheoTheme());
				local SpecServCoordinator is coord: (
					allowThreads: true,
					configPath: cfgPath,
					configStore: ServerConfigStoreAdapter(),
					control: ServerControlAdapter(),
					onQuit: app:quit
				);
				coord:logFilePath: logFilePath;
				local SpecServFrame is frame: (coord: coord);
				local TheoScreen is screen: (root: frame);
				app:run(screen: screen);
				if { !coord:attachedExternal } then {
					coord:stopServers();
				}
			}
		);
	}
}
