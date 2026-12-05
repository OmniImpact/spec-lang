#! Package suitshape3d:viewmodel
#! Pure MVVM ViewModel for SuitShape3D: owns reactive Emitters, rotation speed, and FPS tracking (no UI imports).

Class is Shape3DViewModel{
	replace [String] is namespace: ['suitshape3d', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['suitshape3d', 'model', Shape3DModel]
	];

	Shape3DModel is model: Shape3DModel();
	BoolEmitter is running: BoolEmitter(initial: true);
	BoolEmitter is aboutOpen: BoolEmitter(initial: false);
	IntEmitter is targetFps: IntEmitter(initial: 60);
	IntEmitter is speedPercent: IntEmitter(initial: 100);
	FloatEmitter is speedMult: FloatEmitter(initial: 1.0);
	TextEmitter is fpsText: TextEmitter(initial: 'FPS: --');
	Int is windowWidth: 800;
	Int is windowHeight: 600;

	local Int is fpsWindowStartMs: 0;
	local Int is frameCount: 0;
	local Float is emaFps: 0.0;

	Function of String is versionLabel(){ :model:appName . ' v' . :model:version }

	Function is setTargetFps(Int is fps){
		:targetFps:emit(value: fps);
	}

	Function is setSpeedPercent(Int is pct){
		:speedPercent:emit(value: pct);
		:speedMult:emit(value: (pct as Float) / 100.0);
	}

	Function is requestQuit(){
		:running:emit(value: false);
	}

	Function is requestAbout(){
		:aboutOpen:emit(value: true);
	}

	## Updates the 200ms moving-average FPS emitter from monotonic [nowMs].
	Function is recordFrame(Int is nowMs){
		if({ :fpsWindowStartMs == 0 }, {
			:fpsWindowStartMs: nowMs;
			return;
		});
		:frameCount++;
		local Int is fpsElapsed: nowMs - :fpsWindowStartMs;
		if({ fpsElapsed >= 200 }, {
			local Float is instFps: (toFloat(value: :frameCount) * 1000.0) / toFloat(value: fpsElapsed);
			:emaFps: if({ :emaFps <= 0.0 }, { instFps }, { (:emaFps * 0.6) + (instFps * 0.4) });
			local Int is displayFps: toInt(value: round(value: :emaFps));
			:fpsText:emit(value: "FPS: {{displayFps}}");
			:fpsWindowStartMs: nowMs;
			:frameCount: 0;
		});
	}
}
