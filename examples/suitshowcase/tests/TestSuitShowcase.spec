#! specunit: suite

Class of SpecUnitTest is TestSuitShowcase{
	replace [String] is namespace: ['suitshowcase', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', SuitApp],
		['suitshowcase', 'util', ShowcaseRoute],
		['suitshowcase', 'viewmodel', [ShowcaseViewModel, AboutViewModel]],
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

	Function is testViewModelStateAndTheme(){
		local ShowcaseViewModel is vm: ();
		Assert:isFalse(vm:isDarkTheme);
		Assert:areEqualInt(9, vm:allThemeMaterials():length());

		vm:applyThemePreset(preset: ThemePreset:DARK);
		Assert:isTrue(vm:isDarkTheme);

		vm:selectRoute(r: ShowcaseRoute:COLORS);
		Assert:isTrue(vm:activeRoute == ShowcaseRoute:COLORS);
		Assert:areEqualString('colors', vm:activeRoute:key());

		local String is status: vm:formatBottomStatus(renderUs: 2500, gen: 4);
		Assert:isTrue(status:contains(needle: 'UI Layer 1:'));
		Assert:isTrue(status:contains(needle: 'Gen: 4'));
	}

	Function is testAboutViewModel(){
		local AboutViewModel is avm: ();
		Assert:isFalse(avm:open:current());
		Assert:isTrue(avm:processStatsText:current():contains(needle: 'PID '));
		avm:requestOpen();
		Assert:isTrue(avm:open:current());
		avm:requestClose();
		Assert:isFalse(avm:open:current());
	}

	Function is testHeadlessShowcaseRenders(){
		local ShowcaseViewModel is vm: ();
		local SuitApp is app: ShowcaseView:build(vm: vm);
		local Int is frames: app:runHeadless(durationMs: 60);
		Assert:isTrue(frames > 0);
	}
}
