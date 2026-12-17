#! specunit: suite

Class of SpecUnitTest is TestSuitShowcase{
	replace [String] is namespace: ['suitshowcase', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'fabric', Color],
		['base', 'suit', SuitApp],
		['base', 'scrap', TabEdge],
		['suitshowcase', 'model', [ShowcaseGalleryModel, ShowcaseThemeMode]],
		['suitshowcase', 'util', [ShowcaseRoute, ShowcaseThemeAdapter]],
		['suitshowcase', 'coordinator', [ShowcaseCoordinator, AboutCoordinator]],
		['suitshowcase', 'coordinator', 'interfaces', [
			IShowcaseCoordinator, IAboutCoordinator, IBarsCoordinator,
			ICodeEditorCoordinator, ICollectionsCoordinator, IColorsCoordinator,
			IDateTimeCoordinator, IFileTreeCoordinator, IInputsCoordinator,
			IInteractionCoordinator, IOverlaysCoordinator, ISurfaceCoordinator,
			IThemeBuilderCoordinator, ITreeCoordinator, IVulkanCoordinator
		]],
		['suitshowcase', 'view', ShowcaseView]
	];

	replace [Str] is testGroup: ['examples', 'suitshowcase'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testShowcaseRoutes(){
		Assert:areEqualInt(18, ShowcaseRoute:all():length());
		Assert:areEqualInt(18, ShowcaseRoute:titles():length());
		Assert:isTrue(ShowcaseRoute:INTRO == ShowcaseRoute:INTRO);
		Assert:isFalse(ShowcaseRoute:INTRO == ShowcaseRoute:COLORS);
		Assert:areEqualInt(0, ShowcaseRoute:INTRO:ordinal());
		Assert:areEqualString('intro', ShowcaseRoute:INTRO:key());
		Assert:areEqualString('Vulkan', ShowcaseRoute:byKey(key: 'vulkan'):title():substring(start: 5, end: 11));
		Assert:isTrue(ShowcaseRoute:byIndex(idx: 0) == ShowcaseRoute:INTRO);
		Assert:isTrue(ShowcaseRoute:byIndex(idx: 999) == ShowcaseRoute:INTRO);
	}

	Function is testCoordinatorStateAndTheme(){
		local ShowcaseThemeAdapter is themeAdapter: ();
		local ShowcaseCoordinator is coord: (themePort: themeAdapter);
		local IShowcaseCoordinator is iface: coord;
		Assert:isFalse(coord:isDarkTheme);
		Assert:areEqualInt(9, themeAdapter:allThemeMaterials():length());

		iface:applyThemeMode(mode: ShowcaseThemeMode:DARK);
		Assert:isTrue(coord:isDarkTheme);

		iface:selectRoute(r: ShowcaseRoute:COLORS);
		Assert:isTrue(coord:activeRoute == ShowcaseRoute:COLORS);
		Assert:areEqualString('colors', iface:routeEmitter():current());

		iface:setProgressLevel(v: 60.0);
		Assert:areEqualString('Task 60% complete', iface:taskProgressLabel():current());

		local String is status: iface:formatBottomStatus(renderUs: 2500, gen: 4);
		Assert:isTrue(status:contains(needle: 'UI Layer 1:'));
		Assert:isTrue(status:contains(needle: 'Gen: 4'));
	}

	Function is testAboutCoordinator(){
		local IAboutCoordinator is ac: AboutCoordinator();
		Assert:isFalse(ac:isOpen():current());
		Assert:isTrue(ac:processStatsText():current():contains(needle: 'PID '));
		ac:requestOpen();
		Assert:isTrue(ac:isOpen():current());
		ac:requestClose();
		Assert:isFalse(ac:isOpen():current());
	}

	Function is testGalleryModel(){
		local ShowcaseGalleryModel is m: ();
		Assert:areEqualInt(6, m:getEditorLanguages():length());
		Assert:areEqualString('json', m:editorLanguageAt(idx: 1));
		Assert:areEqualInt(8, m:getListBaseItems():length());
		Assert:areEqualString('Alpha Component', m:listBaseItemAt(idx: 0));
		m:setColorLinear(next: true);
		Assert:isTrue(m:isColorLinear());
	}

	Function is testGallerySubCoordinators(){
		local ShowcaseThemeAdapter is themeAdapter: ();
		local IShowcaseCoordinator is coord: ShowcaseCoordinator(themePort: themeAdapter);

		local IColorsCoordinator is col: coord:colors();
		col:setLinear(next: true);
		Assert:isTrue(col:linear():current());
		col:onSelectorChange(next: Color(r: 10, g: 20, b: 30, a: 255));
		Assert:isTrue(col:configStatusText():current():contains(needle: 'Selected:'));

		local ICodeEditorCoordinator is ce: coord:codeEditor();
		ce:setWrap(next: false);
		Assert:isFalse(ce:wrap():current());
		Assert:isTrue(ce:horizontalScroll():current());
		ce:selectLanguage(idx: 1);
		Assert:areEqualString('json', ce:language():current());

		local ISurfaceCoordinator is sf: coord:surface();
		sf:selectTabEdge(idx: 2);
		Assert:isTrue(sf:tabEdge():current() == TabEdge:LEFT);
		sf:goRouteTwo();
		Assert:areEqualString('two', sf:inlineRoute():current());
		sf:popRoute();
		Assert:areEqualString('one', sf:inlineRoute():current());

		local ICollectionsCoordinator is cc: coord:collections();
		cc:onBaseListSelect(idx: 0);
		Assert:isTrue(cc:listStatusText():current():contains(needle: 'Alpha Component'));

		local IVulkanCoordinator is vk: coord:vulkan();
		vk:setSpecularity(v: 80.0);
		Assert:areEqualString('80%', vk:specularityText():current());

		local IInputsCoordinator is inp: coord:inputs();
		inp:onAnimationsChanged(next: false);
		Assert:areEqualString('Checkbox: unchecked', inp:statusText():current());

		local IBarsCoordinator is br: coord:bars();
		br:onToggleGrid();
		Assert:isTrue(br:statusText():current():contains(needle: 'OFF'));

		local IOverlaysCoordinator is ov: coord:overlays();
		ov:onInfoPopoverChange(open: true);
		Assert:areEqualString('Info Popover: open', ov:popoverStatusText():current());

		local IInteractionCoordinator is ia: coord:interaction();
		ia:onDrop(payload: 'alpha');
		Assert:areEqualString('Dropped: alpha', ia:dropZoneText():current());

		local IFileTreeCoordinator is ft: coord:fileTree();
		ft:onSelectFile(path: 'src/Main.spec', isDir: false);
		Assert:areEqualString('File: src/Main.spec', ft:statusText():current());

		local IDateTimeCoordinator is dt: coord:dateTime();
		Assert:isTrue(dt:liveReadout():current():contains(needle: 'Selected:'));

		local ITreeCoordinator is tr: coord:tree();
		Assert:areEqualInt(2, tr:roots():length());

		local IThemeBuilderCoordinator is tb: coord:themeBuilder();
		tb:setBaseTextPt(v: 13.0);
		Assert:areEqualFloat(13.0, themeAdapter:getTheme():sizes:baseTextPt, 0.01);
	}

	Function is testHeadlessShowcaseRenders(){
		local ShowcaseThemeAdapter is themeAdapter: ();
		local IShowcaseCoordinator is coord: ShowcaseCoordinator(themePort: themeAdapter);
		local SuitApp is app: ShowcaseView:build(coord: coord, theme: themeAdapter:getTheme());
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
