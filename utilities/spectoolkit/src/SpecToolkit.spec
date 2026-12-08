#! Package spectoolkit
#! Composition root for SpecToolkit (wires [BrowserViewModel] -> [BrowserView] -> [SuitApp]).

Class is SpecToolkit{
	replace [String] is namespace: ['spectoolkit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'suit', SuitApp],
		['spectoolkit', 'viewmodel', BrowserViewModel],
		['spectoolkit', 'view', BrowserView]
	];

	replace Function is init(){
		local Cli is cli: Cli():parseOrExit();
		local String is initialDirArg: cli:getString(name: 'dir');

		local BrowserViewModel is vm: ();
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local SuitApp is app: BrowserView():build(
					vm: vm,
					scope: scope,
					initialDir: initialDirArg
				);
				app:run(durationMs: 0);
				vm:shutdown();
			}
		);
	}
}
