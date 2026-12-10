#! Package suitshowcase:coordinator:interfaces
#! Outbound host port contract for callbacks from [ShowcaseCoordinator] to the showcase shell.

Interface is IShowcaseHost{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['suitshowcase', 'util', ShowcaseRoute]
	];

	## Requests a UI redraw from the host window.
	Function is onRedraw();

	## Notifies the host that [route] was selected.
	Function is onRouteSelect(ShowcaseRoute is route);
}
