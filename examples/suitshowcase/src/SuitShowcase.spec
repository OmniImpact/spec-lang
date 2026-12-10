#! Package suitshowcase
#! Composition root for SuitShowcase (wires ShowcaseCoordinator -> ShowcaseView -> SuitApp).

Class is SuitShowcase{
	replace [String] is namespace: ['suitshowcase'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['suitshowcase', 'coordinator', ShowcaseCoordinator],
		['suitshowcase', 'view', ShowcaseView]
	];

	replace Function is init(){
		Cli():parseOrExit();
		ShowcaseView:build(coord: ShowcaseCoordinator()):run();
	}
}
