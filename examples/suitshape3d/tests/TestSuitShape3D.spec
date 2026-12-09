#! specunit: suite
#! CIMV tests for [Shape3DModel], [Shape3DCoordinator], and [Shape3DView].

Class of SpecUnitTest is TestSuitShape3D{
	replace [String] is namespace: ['suitshape3d', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'suit', SuitApp],
		['suitshape3d', 'coordinator', Shape3DCoordinator],
		['suitshape3d', 'model', Shape3DModel],
		['suitshape3d', 'util', Shape3DConstants],
		['suitshape3d', 'view', Shape3DView]
	];

	replace [Str] is testGroup: ['examples', 'suitshape3d'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testModelDefaultsAndAutoInit(){
		local Shape3DModel is def: ();
		Assert:areEqualString(Shape3DConstants:DEFAULT_APP_NAME, def:appName);
		Assert:areEqualString(Shape3DConstants:DEFAULT_VERSION, def:version);

		local Shape3DModel is custom: (appName: 'CubeDemo', version: '2.0.0', description: 'Custom');
		Assert:areEqualString('CubeDemo', custom:appName);
		Assert:areEqualString('2.0.0', custom:version);
		Assert:areEqualString('Custom', custom:description);
	}

	Function is testCoordinatorEmittersMenuChecksAndFps(){
		local Shape3DCoordinator is coord: (model: Shape3DModel(appName: 'SuitShape3D', version: '0.1.0'));
		Assert:areEqualString('SuitShape3D v0.1.0', coord:versionLabel());
		Assert:isTrue(coord:running():current());
		Assert:isFalse(coord:aboutOpen():current());
		Assert:areEqualInt(Shape3DConstants:FPS_60, coord:targetFps():current());
		Assert:isTrue(coord:isFps60());
		Assert:areEqualInt(Shape3DConstants:SPEED_100, coord:speedPercent():current());
		Assert:isTrue(coord:isSpeed100());

		local Int is menuUpdates: 0;
		local Int is redraws: 0;
		local Int is lastFpsCallback: -1;
		local Boolean is stopped: false;
		coord:bindViewCallbacks(
			onStop: { stopped: true; },
			onTargetFps: local Function(Int is fps){ lastFpsCallback: fps; },
			onRedraw: { redraws: redraws + 1; },
			onMenuStateChanged: { menuUpdates: menuUpdates + 1; }
		);

		coord:setFps30();
		Assert:areEqualInt(30, coord:targetFps():current());
		Assert:areEqualInt(30, lastFpsCallback);
		Assert:isTrue(coord:isFps30());
		Assert:isFalse(coord:isFps60());

		coord:setFpsUnlocked();
		Assert:areEqualInt(0, coord:targetFps():current());
		Assert:isTrue(coord:isFpsUnlocked());

		coord:setSpeed50();
		Assert:areEqualInt(50, coord:speedPercent():current());
		Assert:isTrue(coord:isSpeed50());
		Assert:areClose(0.5, coord:speedMult():current(), 0.01);

		coord:setSpeed200();
		Assert:areEqualInt(200, coord:speedPercent():current());
		Assert:isTrue(coord:isSpeed200());
		Assert:areClose(2.0, coord:speedMult():current(), 0.01);

		Assert:areEqualInt(4, menuUpdates);
		Assert:areEqualInt(4, redraws);

		coord:recordFrame(nowMs: 1000);
		repeat 12 { coord:recordFrame(nowMs: 1200); }
		Assert:isTrue(coord:fpsText():current():startsWith(prefix: 'FPS: '));

		coord:requestAbout();
		Assert:isTrue(coord:aboutOpen():current());
		coord:requestQuit();
		Assert:isFalse(coord:running():current());
		Assert:isTrue(stopped);
	}

	Function is testHeadlessAppRendersFrames(){
		local Shape3DCoordinator is coord: ();
		local SuitApp is app: SuitApp(
			title: coord:appName(),
			width: Shape3DConstants:WINDOW_WIDTH_PX,
			height: Shape3DConstants:WINDOW_HEIGHT_PX,
			targetFps: coord:targetFps():current()
		):setRootView(view: Shape3DView(coord: coord));
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
