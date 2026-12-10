#! Package suitshowcase:coordinator
#! Default no-op [IShowcaseHost] implementation for headless execution and tests.

Class of IShowcaseHost is NoOpShowcaseHost{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['suitshowcase', 'util', ShowcaseRoute],
		['suitshowcase', 'coordinator', 'interfaces', IShowcaseHost]
	];

	replace Function is onRedraw(){}
	replace Function is onRouteSelect(ShowcaseRoute is _route){}
}
