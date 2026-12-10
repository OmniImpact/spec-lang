#! Package suitshowcase:coordinator
#! Shared CIMV Coordinator holding persistent application, theme, navigation, and page state
#! across lazy NavStack page mounts/unmounts.

Class of IShowcaseCoordinator is ShowcaseCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'signal', [FloatEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [Theme, Material]],
		['suitshowcase', 'util', [ShowcaseNumerics, ShowcaseRoute, ShowcaseStrings]],
		['suitshowcase', 'coordinator', [AboutCoordinator, NoOpShowcaseHost]],
		['suitshowcase', 'coordinator', 'interfaces', [IAboutCoordinator, IShowcaseCoordinator, IShowcaseHost]]
	];

	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	AboutCoordinator is aboutCoord: ();
	local TextEmitter is routeEm: (initial: ShowcaseRoute:INTRO:key());
	ShowcaseRoute is activeRoute: ShowcaseRoute:INTRO;
	Boolean is isDarkTheme: false;
	local FloatEmitter is speedMultEm: (initial: ShowcaseNumerics:SPEED_DEFAULT_MULT);
	local FloatEmitter is progressLevelEm: (initial: ShowcaseNumerics:PROGRESS_DEFAULT_LEVEL);
	local FloatEmitter is progressNormEm: (initial: ShowcaseNumerics:PROGRESS_DEFAULT_NORM);
	local FloatEmitter is steppedLevelEm: (initial: ShowcaseNumerics:STEPPED_DEFAULT_LEVEL);
	local FloatEmitter is steppedNormEm: (initial: ShowcaseNumerics:STEPPED_DEFAULT_NORM);
	local TextEmitter is progressEchoEm: (initial: ShowcaseStrings:INITIAL_PROGRESS_ECHO);
	local TextEmitter is taskProgressLabelEm: (initial: ShowcaseStrings:INITIAL_TASK_PROGRESS);
	local TextEmitter is stepBarLabelEm: (initial: ShowcaseStrings:INITIAL_STEP_LABEL);

	IShowcaseHost is host: NoOpShowcaseHost();

	replace Function of IAboutCoordinator is about(){ return aboutCoord; }
	replace Function of Theme is getTheme(){ return theme; }
	replace Function of TextEmitter is routeEmitter(){ return routeEm; }
	replace Function of FloatEmitter is speedMult(){ return speedMultEm; }
	replace Function of FloatEmitter is progressLevel(){ return progressLevelEm; }
	replace Function of FloatEmitter is progressNorm(){ return progressNormEm; }
	replace Function of FloatEmitter is steppedLevel(){ return steppedLevelEm; }
	replace Function of FloatEmitter is steppedNorm(){ return steppedNormEm; }
	replace Function of TextEmitter is progressEcho(){ return progressEchoEm; }
	replace Function of TextEmitter is taskProgressLabel(){ return taskProgressLabelEm; }
	replace Function of TextEmitter is stepBarLabel(){ return stepBarLabelEm; }

	replace Function is bindHost(IShowcaseHost is host){
		:host: host;
	}

	replace Function is requestRedraw(){
		host:onRedraw();
	}

	replace Function is applyThemePreset(ThemePreset is preset){
		theme:applyPreset(preset: preset);
		isDarkTheme: preset == ThemePreset:DARK;
		requestRedraw();
	}

	replace Function is selectRoute(ShowcaseRoute is r){
		activeRoute: r;
		routeEm:emit(value: r:key());
		host:onRouteSelect(route: r);
		requestRedraw();
	}

	replace Function is selectRouteByIndex(Int is idx){
		selectRoute(r: ShowcaseRoute:byIndex(idx: idx));
	}

	replace Function is setSpeedMult(Float is v){
		speedMultEm:emit(value: v);
	}

	replace Function is setProgressLevel(Float is v){
		progressLevelEm:emit(value: v);
		local Int is pct: (v + 0.5) as Int;
		local Int is stp: (steppedLevelEm:current() + 0.5) as Int;
		progressNormEm:emit(value: v / 100.0);
		taskProgressLabelEm:emit(value: "Task {{pct}}% complete");
		progressEchoEm:emit(value: "Level: {{pct}}%  |  Step: {{stp}} / 10");
	}

	replace Function is setSteppedLevel(Float is v){
		steppedLevelEm:emit(value: v);
		local Int is stp: (v + 0.5) as Int;
		local Int is pct: (progressLevelEm:current() + 0.5) as Int;
		stepBarLabelEm:emit(value: "Step {{stp}} / 10");
		steppedNormEm:emit(value: v / 10.0);
		progressEchoEm:emit(value: "Level: {{pct}}%  |  Step: {{stp}} / 10");
	}

	replace Function of Array of Material is allThemeMaterials(){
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

	replace Function of String is formatBottomStatus(Int is renderUs, Int is gen){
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
