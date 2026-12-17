#! Package suitshowcase:coordinator
#! Shared CIMV Coordinator holding persistent application, theme, navigation, and gallery sub-coordinators
#! across lazy NavStack page mounts/unmounts.

Class of IShowcaseCoordinator is ShowcaseCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'signal', [FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'fabric', [Color, LinearFill, ThemePreset]],
		['base', 'suit', [Theme, Material, MaterialBackground, MaterialEdge, MaterialLayer]],
		['suitshowcase', 'util', [ShowcaseNumerics, ShowcaseRoute, ShowcaseStrings]],
		['suitshowcase', 'model', ShowcaseGalleryModel],
		['suitshowcase', 'coordinator', [
			AboutCoordinator, BarsCoordinator, CodeEditorCoordinator,
			CollectionsCoordinator, ColorsCoordinator, DateTimeCoordinator,
			FileTreeCoordinator, InputsCoordinator, InteractionCoordinator,
			OverlaysCoordinator, SurfaceCoordinator, ThemeBuilderCoordinator,
			TreeCoordinator, VulkanCoordinator
		]],
		['suitshowcase', 'coordinator', 'interfaces', [
			IAboutCoordinator, IBarsCoordinator, ICodeEditorCoordinator,
			ICollectionsCoordinator, IColorsCoordinator, IDateTimeCoordinator,
			IFileTreeCoordinator, IInputsCoordinator, IInteractionCoordinator,
			IOverlaysCoordinator, IShowcaseCoordinator, ISurfaceCoordinator,
			IThemeBuilderCoordinator, ITreeCoordinator, IVulkanCoordinator
		]]
	];

	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	ShowcaseGalleryModel is galleryModel: ();
	AboutCoordinator is aboutCoord: ();
	local BarsCoordinator is barsCoord: ();
	local CollectionsCoordinator is collectionsCoord: (model: galleryModel);
	local DateTimeCoordinator is dateTimeCoord: (model: galleryModel);
	local InteractionCoordinator is interactionCoord: ();
	local OverlaysCoordinator is overlaysCoord: ();
	local VulkanCoordinator is vulkanCoord: ();

	local ThemeBuilderCoordinator is themeBuilderCoord: ();
	local ColorsCoordinator is colorsCoord: ();
	local CodeEditorCoordinator is codeEditorCoord: ();
	local FileTreeCoordinator is fileTreeCoord: ();
	local SurfaceCoordinator is surfaceCoord: ();
	local TreeCoordinator is treeCoord: ();
	local InputsCoordinator is inputsCoord: ();

	local Material is playgroundMat: (
		name: 'playground',
		background: MaterialBackground(fill: LinearFill(
			colorA: Color(r: 52, g: 92, b: 168),
			colorB: Color(r: 120, g: 185, b: 245)
		)),
		edge: MaterialEdge(thicknessPt: 1.5, cornerRadiusPt: 8.0),
		layer: MaterialLayer(shadowBlurPt: 8.0, shadowOffsetYPt: 3.0)
	);

	local TextEmitter is routeEm: (initial: ShowcaseRoute:INTRO:key());
	ShowcaseRoute is activeRoute: ShowcaseRoute:INTRO;
	Boolean is isDarkTheme: false;
	local FloatEmitter is progressLevelEm: (initial: ShowcaseNumerics:PROGRESS_DEFAULT_LEVEL);
	local FloatEmitter is progressNormEm: (initial: ShowcaseNumerics:PROGRESS_DEFAULT_NORM);
	local FloatEmitter is steppedLevelEm: (initial: ShowcaseNumerics:STEPPED_DEFAULT_LEVEL);
	local FloatEmitter is steppedNormEm: (initial: ShowcaseNumerics:STEPPED_DEFAULT_NORM);
	local TextEmitter is progressEchoEm: (initial: ShowcaseStrings:INITIAL_PROGRESS_ECHO);
	local TextEmitter is taskProgressLabelEm: (initial: ShowcaseStrings:INITIAL_TASK_PROGRESS);
	local TextEmitter is stepBarLabelEm: (initial: ShowcaseStrings:INITIAL_STEP_LABEL);
	local IntEmitter is redrawRevEm: (initial: 0);

	replace Function is init(){
		local Function is redrawCb: requestRedraw;
		themeBuilderCoord: ThemeBuilderCoordinator(theme: theme, onRedraw: redrawCb);
		colorsCoord: ColorsCoordinator(model: galleryModel, onRedraw: redrawCb);
		codeEditorCoord: CodeEditorCoordinator(model: galleryModel, theme: theme, onRedraw: redrawCb);
		fileTreeCoord: FileTreeCoordinator(onRedraw: redrawCb);
		surfaceCoord: SurfaceCoordinator(onRedraw: redrawCb);
		treeCoord: TreeCoordinator(onRedraw: redrawCb);
		inputsCoord: InputsCoordinator(onRedraw: redrawCb);
	}

	replace Function of IAboutCoordinator is about(){ return aboutCoord; }
	replace Function of IThemeBuilderCoordinator is themeBuilder(){ return themeBuilderCoord; }
	replace Function of IColorsCoordinator is colors(){ return colorsCoord; }
	replace Function of IDateTimeCoordinator is dateTime(){ return dateTimeCoord; }
	replace Function of ICodeEditorCoordinator is codeEditor(){ return codeEditorCoord; }
	replace Function of IFileTreeCoordinator is fileTree(){ return fileTreeCoord; }
	replace Function of ISurfaceCoordinator is surface(){ return surfaceCoord; }
	replace Function of ICollectionsCoordinator is collections(){ return collectionsCoord; }
	replace Function of ITreeCoordinator is tree(){ return treeCoord; }
	replace Function of IInputsCoordinator is inputs(){ return inputsCoord; }
	replace Function of IBarsCoordinator is bars(){ return barsCoord; }
	replace Function of IOverlaysCoordinator is overlays(){ return overlaysCoord; }
	replace Function of IInteractionCoordinator is interaction(){ return interactionCoord; }
	replace Function of IVulkanCoordinator is vulkan(){ return vulkanCoord; }

	replace Function of Theme is getTheme(){ return theme; }
	replace Function of Material is playgroundMaterial(){ return playgroundMat; }
	replace Function of TextEmitter is routeEmitter(){ return routeEm; }
	replace Function of FloatEmitter is progressLevel(){ return progressLevelEm; }
	replace Function of FloatEmitter is progressNorm(){ return progressNormEm; }
	replace Function of FloatEmitter is steppedLevel(){ return steppedLevelEm; }
	replace Function of FloatEmitter is steppedNorm(){ return steppedNormEm; }
	replace Function of TextEmitter is progressEcho(){ return progressEchoEm; }
	replace Function of TextEmitter is taskProgressLabel(){ return taskProgressLabelEm; }
	replace Function of TextEmitter is stepBarLabel(){ return stepBarLabelEm; }
	replace Function of IntEmitter is redrawRevision(){ return redrawRevEm; }

	replace Function is requestRedraw(){
		redrawRevEm:emit(value: redrawRevEm:current() + 1);
	}

	replace Function is applyThemePreset(ThemePreset is preset){
		theme:applyPreset(preset: preset);
		isDarkTheme: preset == ThemePreset:DARK;
		requestRedraw();
	}

	replace Function is selectLightTheme(){
		applyThemePreset(preset: ThemePreset:LIGHT);
	}

	replace Function is selectDarkTheme(){
		applyThemePreset(preset: ThemePreset:DARK);
	}

	replace Function is selectRoute(ShowcaseRoute is r){
		activeRoute: r;
		routeEm:emit(value: r:key());
		requestRedraw();
	}

	replace Function is selectRouteByIndex(Int is idx){
		selectRoute(r: ShowcaseRoute:byIndex(idx: idx));
	}

	replace Function is setProgressLevel(Float is v){
		progressLevelEm:emit(value: v);
		local Int is pct: (v + 0.5) as Int;
		local Int is stp: (steppedLevelEm:current() + 0.5) as Int;
		progressNormEm:emit(value: v / 100.0);
		taskProgressLabelEm:emit(value: "Task {{pct}}% complete");
		progressEchoEm:emit(value: "Level: {{pct}}%  |  Step: {{stp}} / 10");
	}

	replace Function is setProgress25(){ setProgressLevel(v: 25.0); }
	replace Function is setProgress85(){ setProgressLevel(v: 85.0); }

	replace Function is setSteppedLevel(Float is v){
		steppedLevelEm:emit(value: v);
		local Int is stp: (v + 0.5) as Int;
		local Int is pct: (progressLevelEm:current() + 0.5) as Int;
		stepBarLabelEm:emit(value: "Step {{stp}} / 10");
		steppedNormEm:emit(value: v / 10.0);
		progressEchoEm:emit(value: "Level: {{pct}}%  |  Step: {{stp}} / 10");
	}

	replace Function of Array of Material is allThemeMaterials(){
		return themeBuilderCoord:allThemeMaterials();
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
