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
		['suitshowcase', 'viewmodel', [AboutViewModel, ShowcaseHost]]
	];

	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	AboutViewModel is aboutVm: AboutViewModel();
	TextEmitter is routeEmitter: TextEmitter(initial: ShowcaseRoute:INTRO:key());
	ShowcaseRoute is activeRoute: ShowcaseRoute:INTRO;
	Boolean is isDarkTheme: false;
	FloatEmitter is speedMult: FloatEmitter(initial: ShowcaseNumerics:SPEED_DEFAULT_MULT);
	FloatEmitter is progressLevel: FloatEmitter(initial: ShowcaseNumerics:PROGRESS_DEFAULT_LEVEL);
	FloatEmitter is progressNorm: FloatEmitter(initial: ShowcaseNumerics:PROGRESS_DEFAULT_NORM);
	FloatEmitter is steppedLevel: FloatEmitter(initial: ShowcaseNumerics:STEPPED_DEFAULT_LEVEL);
	FloatEmitter is steppedNorm: FloatEmitter(initial: ShowcaseNumerics:STEPPED_DEFAULT_NORM);
	TextEmitter is progressEcho: TextEmitter(initial: ShowcaseStrings:INITIAL_PROGRESS_ECHO);
	TextEmitter is taskProgressLabel: TextEmitter(initial: ShowcaseStrings:INITIAL_TASK_PROGRESS);
	TextEmitter is stepBarLabel: TextEmitter(initial: ShowcaseStrings:INITIAL_STEP_LABEL);

	ShowcaseHost is host: ShowcaseHost();

	Function is bindHost(ShowcaseHost is host){
		:host: host;
	}

	Function is requestRedraw(){
		:host:onRedraw();
	}

	Function is applyThemePreset(ThemePreset is preset){
		:theme:applyPreset(preset: preset);
		:isDarkTheme: preset == ThemePreset:DARK;
		:requestRedraw();
	}

	Function is selectRoute(ShowcaseRoute is r){
		:activeRoute: r;
		:routeEmitter:emit(value: r:key());
		:host:onRouteSelect(route: r);
		:requestRedraw();
	}

	Function is selectRouteByIndex(Int is idx){
		:selectRoute(r: ShowcaseRoute:byIndex(idx: idx));
	}

	Function is setSpeedMult(Float is v){
		:speedMult:emit(value: v);
	}

	Function is setProgressLevel(Float is v){
		:progressLevel:emit(value: v);
		local Int is pct: (v + 0.5) as Int;
		local Int is stp: (:steppedLevel:current() + 0.5) as Int;
		:progressNorm:emit(value: v / 100.0);
		:taskProgressLabel:emit(value: 'Task ' . (pct as String) . '% complete');
		:progressEcho:emit(value: 'Level: ' . (pct as String) . '%  |  Step: ' . (stp as String) . ' / 10');
	}

	Function is setSteppedLevel(Float is v){
		:steppedLevel:emit(value: v);
		local Int is stp: (v + 0.5) as Int;
		local Int is pct: (:progressLevel:current() + 0.5) as Int;
		:stepBarLabel:emit(value: 'Step ' . (stp as String) . ' / 10');
		:steppedNorm:emit(value: v / 10.0);
		:progressEcho:emit(value: 'Level: ' . (pct as String) . '%  |  Step: ' . (stp as String) . ' / 10');
	}

	Function of Array of Material is allThemeMaterials(){
		return Array([
			:theme:background,
			:theme:panel,
			:theme:surface,
			:theme:button,
			:theme:groove,
			:theme:layer,
			:theme:foreground,
			:theme:highlight,
			:theme:accent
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
		return 'UI Layer 1: ' . (uiFps as String) . ' FPS  (' . (wholeMs as String) . '.' . (fracMs as String) . ' ms / ' . (renderUs as String) . ' us)  |  Gen: ' . (gen as String) . '  |  RSS: ' . (memMb as String) . '.' . (memTenth as String) . ' MB (peak ' . (peakMb as String) . '.' . (peakTenth as String) . ' MB)';
	}
}
