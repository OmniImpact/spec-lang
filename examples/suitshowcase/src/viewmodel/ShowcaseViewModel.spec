#! Package suitshowcase:viewmodel
#! Shared ViewModel holding persistent application, theme, navigation, and page state
#! across lazy NavStack page mounts/unmounts.

Class is ShowcaseViewModel{
	replace [String] is namespace: ['suitshowcase', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'signal', [FloatEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [Theme, Material]],
		['suitshowcase', 'util', [ShowcaseNumerics, ShowcaseRoute, ShowcaseStrings]],
		['suitshowcase', 'viewmodel', [AboutViewModel, ShowcaseHost, NoOpShowcaseHost]]
	];

	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	AboutViewModel is aboutVm: ();
	TextEmitter is routeEmitter: (initial: ShowcaseRoute:INTRO:key());
	ShowcaseRoute is activeRoute: ShowcaseRoute:INTRO;
	Boolean is isDarkTheme: false;
	FloatEmitter is speedMult: (initial: ShowcaseNumerics:SPEED_DEFAULT_MULT);
	FloatEmitter is progressLevel: (initial: ShowcaseNumerics:PROGRESS_DEFAULT_LEVEL);
	FloatEmitter is progressNorm: (initial: ShowcaseNumerics:PROGRESS_DEFAULT_NORM);
	FloatEmitter is steppedLevel: (initial: ShowcaseNumerics:STEPPED_DEFAULT_LEVEL);
	FloatEmitter is steppedNorm: (initial: ShowcaseNumerics:STEPPED_DEFAULT_NORM);
	TextEmitter is progressEcho: (initial: ShowcaseStrings:INITIAL_PROGRESS_ECHO);
	TextEmitter is taskProgressLabel: (initial: ShowcaseStrings:INITIAL_TASK_PROGRESS);
	TextEmitter is stepBarLabel: (initial: ShowcaseStrings:INITIAL_STEP_LABEL);

	ShowcaseHost is host: NoOpShowcaseHost();

	Function is bindHost(ShowcaseHost is host){
		:host: host;
	}

	Function is requestRedraw(){
		host:onRedraw();
	}

	Function is applyThemePreset(ThemePreset is preset){
		theme:applyPreset(preset: preset);
		isDarkTheme: preset == ThemePreset:DARK;
		requestRedraw();
	}

	Function is selectRoute(ShowcaseRoute is r){
		activeRoute: r;
		routeEmitter:emit(value: r:key());
		host:onRouteSelect(route: r);
		requestRedraw();
	}

	Function is selectRouteByIndex(Int is idx){
		selectRoute(r: ShowcaseRoute:byIndex(idx: idx));
	}

	Function is setSpeedMult(Float is v){
		speedMult:emit(value: v);
	}

	Function is setProgressLevel(Float is v){
		progressLevel:emit(value: v);
		local Int is pct: (v + 0.5) as Int;
		local Int is stp: (steppedLevel:current() + 0.5) as Int;
		progressNorm:emit(value: v / 100.0);
		taskProgressLabel:emit(value: "Task {{pct}}% complete");
		progressEcho:emit(value: "Level: {{pct}}%  |  Step: {{stp}} / 10");
	}

	Function is setSteppedLevel(Float is v){
		steppedLevel:emit(value: v);
		local Int is stp: (v + 0.5) as Int;
		local Int is pct: (progressLevel:current() + 0.5) as Int;
		stepBarLabel:emit(value: "Step {{stp}} / 10");
		steppedNorm:emit(value: v / 10.0);
		progressEcho:emit(value: "Level: {{pct}}%  |  Step: {{stp}} / 10");
	}

	Function of Array of Material is allThemeMaterials(){
		return Array([
			theme:background,
			theme:panel,
			theme:surface,
			theme:button,
			theme:groove,
			theme:layer,
			theme:foreground,
			theme:highlight,
			theme:accent
		]);
	}

	Function of String is formatBottomStatus(Int is renderUs, Int is gen){
		local Int is wholeMs: renderUs / 1000;
		local Int is fracMs: (renderUs % 1000) / 100;
		local Int is uiFps: if({ renderUs > 0 }, { 1000000 / renderUs }, { 0 });
		local Int is memKb: Process:currentMemoryKb();
		local Int is peakKb: Process:peakMemoryKb();
		local Int is memMb: memKb / 1024;
		local Int is memTenth: ((memKb % 1024) * 10) / 1024;
		local Int is peakMb: peakKb / 1024;
		local Int is peakTenth: ((peakKb % 1024) * 10) / 1024;
		return "UI Layer 1: {{uiFps}} FPS  ({{wholeMs}}.{{fracMs}} ms / {{renderUs}} us)  |  Gen: {{gen}}  |  RSS: {{memMb}}.{{memTenth}} MB (peak {{peakMb}}.{{peakTenth}} MB)";
	}
}
