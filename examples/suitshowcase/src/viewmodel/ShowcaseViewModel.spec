#! Package suitshowcase:viewmodel
#! Shared ViewModel holding persistent application, theme, navigation, and page state
#! across lazy NavStack page mounts/unmounts.

Class is ShowcaseViewModel{
	replace [String] is namespace: ['suitshowcase', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [Theme, Material]],
		['suitshowcase', 'util', ShowcaseRoute],
		['suitshowcase', 'viewmodel', AboutViewModel]
	];

	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	AboutViewModel is aboutVm: AboutViewModel();
	TextEmitter is routeEmitter: TextEmitter(initial: ShowcaseRoute:keyOf(r: ShowcaseRoute:INTRO));
	ShowcaseRoute is activeRoute: ShowcaseRoute:INTRO;
	Boolean is isDarkTheme: false;
	Float is speedMult: 1.0;
	Float is progressLevel: 65.0;
	Float is steppedLevel: 4.0;

	Function is onRedraw: local Function(){};
	Function is onRouteSelect: local Function(ShowcaseRoute is r){};

	replace Function is init(
		Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT),
		Function is onRedraw: local Function(){},
		Function is onRouteSelect: local Function(ShowcaseRoute is r){}
	){
		:theme: theme;
		:onRedraw: onRedraw;
		:onRouteSelect: onRouteSelect;
	}

	Function is requestRedraw(){
		:onRedraw();
	}

	Function is applyThemePreset(ThemePreset is preset){
		:theme:applyPreset(preset: preset);
		:isDarkTheme: preset == ThemePreset:DARK;
		:requestRedraw();
	}

	Function is selectRoute(ShowcaseRoute is r){
		:activeRoute: r;
		:onRouteSelect(r);
		:requestRedraw();
	}

	Function is selectRouteByIndex(Int is idx){
		:selectRoute(r: ShowcaseRoute:byIndex(idx: idx));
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
