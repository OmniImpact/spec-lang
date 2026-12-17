#! Package suitshowcase
#! Composition root for SuitShowcase (wires ShowcaseCoordinator -> ShowcaseView -> SuitApp).

Class is SuitShowcase{
	replace [String] is namespace: ['suitshowcase'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['suitshowcase', 'util', ShowcaseThemeAdapter],
		['suitshowcase', 'coordinator', ShowcaseCoordinator],
		['suitshowcase', 'view', ShowcaseView]
	];

	replace Function is init(){
		Cli():parseOrExit();
		local ShowcaseThemeAdapter is themeAdapter: ();
		local ShowcaseCoordinator is coord: (themePort: themeAdapter);
		ShowcaseView:build(coord: coord, theme: themeAdapter:getTheme()):run();
	}
}
