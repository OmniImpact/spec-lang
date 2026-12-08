#! Package suitshowcase
#! Composition root for SuitShowcase (wires ShowcaseViewModel -> ShowcaseView -> SuitApp).

Class is SuitShowcase{
	replace [String] is namespace: ['suitshowcase'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'suit', SuitApp],
		['suitshowcase', 'viewmodel', ShowcaseViewModel],
		['suitshowcase', 'view', ShowcaseView]
	];

	replace Function is init(){
		local Cli is _cli: Cli():parseOrExit();

		local ShowcaseViewModel is vm: ();
		local SuitApp is app: ShowcaseView:build(vm: vm);
		app:run(durationMs: 0);
	}
}
