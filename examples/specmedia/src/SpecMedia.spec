#! Package specmedia
#! Entry point for SpecMedia, an inspector and player for opt-in third-party media libraries.

## Composition root launching the SpecMedia window.
Class is SpecMedia{
	replace [String] is namespace: ['specmedia'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'suit', SuitApp],
		['specmedia', 'coordinator', SpecMediaCoordinator],
		['specmedia', 'view', SpecMediaView]
	];

	## Launches the SpecMedia GUI.
	replace Function is init(Map of String is args){
		local SuitApp is app: (
			width: 720,
			height: 640,
			title: 'SpecMedia',
			centerOnOpen: true
		);
		local SpecMediaCoordinator is coord: (onRequestExit: app:stop);
		local SpecMediaView is view: (coord: coord);
		app:setRootView(view: view);
		app:run();
		coord:onRequestExit: local Function(){};
		coord:closeFile();
	}
}
