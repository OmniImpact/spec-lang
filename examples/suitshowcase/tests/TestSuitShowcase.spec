#! specunit: suite

Class of SpecUnitTest is TestSuitShowcase{
	replace [String] is namespace: ['suitshowcase', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', SuitApp],
		['suitshowcase', 'util', ShowcaseRoute],
		['suitshowcase', 'coordinator', [ShowcaseCoordinator, AboutCoordinator]],
		['suitshowcase', 'coordinator', 'interfaces', [IShowcaseCoordinator, IAboutCoordinator]],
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
		local ShowcaseCoordinator is coord: ();
		local IShowcaseCoordinator is iface: coord;
		Assert:isFalse(coord:isDarkTheme);
		Assert:areEqualInt(9, iface:allThemeMaterials():length());

		iface:applyThemePreset(preset: ThemePreset:DARK);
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

	Function is testHeadlessShowcaseRenders(){
		local IShowcaseCoordinator is coord: ShowcaseCoordinator();
		local SuitApp is app: ShowcaseView:build(coord: coord);
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
