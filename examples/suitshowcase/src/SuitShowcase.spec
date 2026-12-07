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
		local Cli is cli: Cli():parseOrExit();
		local Int is durationMs: cli:getInt(name: 'duration-ms', default: 0);

		local ShowcaseViewModel is vm: ShowcaseViewModel();
		local SuitApp is app: ShowcaseView:build(vm: vm);

		if { durationMs > 0 } then {
			app:runHeadless(durationMs: durationMs);
		} else {
			app:run(durationMs: 0);
		}
	}
}
