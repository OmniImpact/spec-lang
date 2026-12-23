#! Package specmedia
#! Entry point for SpecMedia, an inspector and player for opt-in third-party media libraries.

## Composition root launching the SpecMedia window.
Class is SpecMedia{
	replace [String] is namespace: ['specmedia'];

	merge [[String]] is using: [
		['base', 'media', MediaRegistry],
		['base', 'struct', Map],
		['base', 'suit', SuitApp],
		['pluginlib', 'stb', StbImageBackend],
		['pluginlib', 'miniaudio', MiniaudioBackend],
		['pluginlib', 'ffmpeg', FfmpegBackend],
		['specmedia', 'coordinator', SpecMediaCoordinator],
		['specmedia', 'view', SpecMediaView]
	];

	## Launches the SpecMedia GUI.
	replace Function is init(Map of String is args){
		MediaRegistry:shared:register(backend: StbImageBackend());
		MediaRegistry:shared:register(backend: MiniaudioBackend());
		MediaRegistry:shared:register(backend: FfmpegBackend());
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
