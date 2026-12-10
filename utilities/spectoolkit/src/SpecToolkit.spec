#! Package spectoolkit
#! Composition root for SpecToolkit (wires [BrowserCoordinator] -> [BrowserView] -> [SuitApp]).

Class is SpecToolkit{
	replace [String] is namespace: ['spectoolkit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'sys', 'thread', ThreadScope],
		['spectoolkit', 'coordinator', BrowserCoordinator],
		['spectoolkit', 'view', BrowserView]
	];

	replace Function is init(){
		local Cli is cli: Cli():parseOrExit();
		local String is initialDirArg: cli:getString(name: 'dir');

		local BrowserCoordinator is vm: ();
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				BrowserView():build(
					vm: vm,
					scope: scope,
					initialDir: initialDirArg
				):run();
				vm:shutdown();
			}
		);
	}
}
