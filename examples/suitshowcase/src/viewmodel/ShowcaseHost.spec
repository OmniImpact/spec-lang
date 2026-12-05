#! Package suitshowcase:viewmodel
#! Interface contract for host-level callbacks from [ShowcaseViewModel] to the showcase shell.

Class is ShowcaseHost{
	replace [String] is namespace: ['suitshowcase', 'viewmodel'];

	merge [[String]] is using: [
		['suitshowcase', 'util', ShowcaseRoute]
	];

	## Requests a UI redraw from the host window.
	Function is onRedraw();

	## Notifies the host that [route] was selected.
	Function is onRouteSelect(ShowcaseRoute is route);
}
