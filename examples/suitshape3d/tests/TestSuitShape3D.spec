#! specunit: suite

Class of SpecUnitTest is TestSuitShape3D{
	replace [String] is namespace: ['suitshape3d', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'suit', SuitApp],
		['suitshape3d', 'model', Shape3DModel],
		['suitshape3d', 'viewmodel', Shape3DViewModel],
		['suitshape3d', 'view', Shape3DView]
	];

	replace [Str] is testGroup: ['examples', 'suitshape3d'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testModelDefaultsAndAutoInit(){
		local Shape3DModel is def: ();
		Assert:areEqualString('SuitShape3D', def:appName);
		Assert:areEqualString('0.1.0', def:version);

		local Shape3DModel is custom: (appName: 'CubeDemo', version: '2.0.0', description: 'Custom');
		Assert:areEqualString('CubeDemo', custom:appName);
		Assert:areEqualString('2.0.0', custom:version);
		Assert:areEqualString('Custom', custom:description);
	}

	Function is testViewModelEmittersAndFps(){
		local Shape3DViewModel is vm: (model: Shape3DModel(appName: 'SuitShape3D', version: '0.1.0'));
		Assert:areEqualString('SuitShape3D v0.1.0', vm:versionLabel());
		Assert:isTrue(vm:running:current());
		Assert:isFalse(vm:aboutOpen:current());
		Assert:areEqualInt(60, vm:targetFps:current());
		Assert:areEqualInt(100, vm:speedPercent:current());

		vm:setTargetFps(fps: 30);
		Assert:areEqualInt(30, vm:targetFps:current());
		vm:setSpeedPercent(pct: 200);
		Assert:areEqualInt(200, vm:speedPercent:current());
		Assert:isTrue(vm:speedMult:current() > 1.99 && vm:speedMult:current() < 2.01);

		vm:recordFrame(nowMs: 1000);
		repeat 12 { vm:recordFrame(nowMs: 1200); }
		Assert:isTrue(vm:fpsText:current():startsWith(prefix: 'FPS: '));

		vm:requestAbout();
		Assert:isTrue(vm:aboutOpen:current());
		vm:requestQuit();
		Assert:isFalse(vm:running:current());
	}

	Function is testHeadlessAppRendersFrames(){
		local Shape3DViewModel is vm: ();
		local SuitApp is app: Shape3DView():build(vm: vm);
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
