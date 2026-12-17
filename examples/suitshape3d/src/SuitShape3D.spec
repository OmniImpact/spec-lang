#! Package suitshape3d
#! Composition root for SuitShape3D (wires Model -> Coordinator -> View -> SuitApp).

## Entry point wiring CLI metadata, [Shape3DModel], [Shape3DCoordinator], [Shape3DView], and [SuitApp].
Class is SuitShape3D{
	replace [String] is namespace: ['suitshape3d'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'signal', SignalBag],
		['base', 'struct', Map],
		['base', 'suit', SuitApp],
		['suitshape3d', 'coordinator', Shape3DCoordinator],
		['suitshape3d', 'model', Shape3DModel],
		['suitshape3d', 'util', Shape3DConstants],
		['suitshape3d', 'view', Shape3DView]
	];

	## Parses CLI flags, builds [Shape3DCoordinator] and [Shape3DView], and runs [SuitApp].
	##
	## @param args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();

		local String is name: if({ cli:appName != '' }, { cli:appName }, { Shape3DConstants:DEFAULT_APP_NAME });
		local String is ver: if({ cli:appVersion != '' }, { cli:appVersion }, { Shape3DConstants:DEFAULT_VERSION });
		local String is desc: if({ cli:appDescription != '' }, { cli:appDescription }, { Shape3DConstants:DEFAULT_DESCRIPTION });

		local Shape3DModel is model: (appName: name, version: ver, description: desc);
		local Shape3DCoordinator is coord: (model: model);
		local SuitApp is app: (
			title: model:appName,
			width: Shape3DConstants:WINDOW_WIDTH_PX,
			height: Shape3DConstants:WINDOW_HEIGHT_PX,
			minWidth: Shape3DConstants:WINDOW_MIN_WIDTH_PX,
			minHeight: Shape3DConstants:WINDOW_MIN_HEIGHT_PX,
			targetFps: coord:targetFps():current()
		);
		local SignalBag is bag: ();
		bag:track(
			slot: 'running',
			emitter: coord:running(),
			collector: coord:running():collect(onEmit: local Function(Boolean is isRunning){
				unless { isRunning } then {
					app:stop();
				}
			})
		);
		app:setRootView(
			view: Shape3DView(coord: coord)
		):run();
		bag:clear();
	}
}
