#! Package suitshape3d:viewmodel
#! Pure MVVM ViewModel for SuitShape3D: owns Theme, rotation speed, FPS tracking, and app actions.

Class is Shape3DViewModel{
	replace [String] is namespace: ['suitshape3d', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'fabric', ThemePreset],
		['base', 'suit', Theme],
		['suitshape3d', 'model', Shape3DModel]
	];

	Shape3DModel is model: Shape3DModel();
	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	Float is speedMult: 1.0;
	String is fpsText: 'FPS: --';
	Int is windowWidth: 800;
	Int is windowHeight: 600;

	Function is onRedraw: local Function(){};
	Function is onQuit: local Function(){};
	Function is onAbout: local Function(){};
	Function is onThemeChanged: local Function(Theme is _t){};

	local Int is fpsWindowStartMs: 0;
	local Int is frameCount: 0;
	local Float is emaFps: 0.0;

	Function of String is versionLabel(){
		return :model:appName . ' v' . :model:version;
	}

	Function is setSpeed(Float is speed){
		:speedMult: speed;
		:requestRedraw();
	}

	Function is applyThemePreset(ThemePreset is preset){
		local Theme is nextTheme: Theme:forPreset(preset: preset);
		:theme:background: nextTheme:background;
		:theme:panel: nextTheme:panel;
		:theme:surface: nextTheme:surface;
		:theme:button: nextTheme:button;
		:theme:groove: nextTheme:groove;
		:theme:layer: nextTheme:layer;
		:theme:foreground: nextTheme:foreground;
		:theme:highlight: nextTheme:highlight;
		:theme:accent: nextTheme:accent;
		:theme:tints: nextTheme:tints;
		:theme:cursor: nextTheme:cursor;
		:theme:effects: nextTheme:effects;
		:onThemeChanged(:theme);
		:requestRedraw();
	}

	Function is requestRedraw(){
		:onRedraw();
	}

	Function is requestQuit(){
		:onQuit();
	}

	Function is requestAbout(){
		:onAbout();
	}

	## Updates the 200ms moving-average FPS counter from monotonic [nowMs].
	Function of String is recordFrame(Int is nowMs){
		if({ :fpsWindowStartMs == 0 }, {
			:fpsWindowStartMs: nowMs;
			return :fpsText;
		});
		:frameCount++;
		local Int is fpsElapsed: nowMs - :fpsWindowStartMs;
		if({ fpsElapsed >= 200 }, {
			local Float is instFps: (toFloat(value: :frameCount) * 1000.0) / toFloat(value: fpsElapsed);
			:emaFps: if({ :emaFps <= 0.0 }, { instFps }, { (:emaFps * 0.6) + (instFps * 0.4) });
			local Int is displayFps: toInt(value: round(value: :emaFps));
			:fpsText: "FPS: {{displayFps}}";
			:fpsWindowStartMs: nowMs;
			:frameCount: 0;
		});
		return :fpsText;
	}
}
