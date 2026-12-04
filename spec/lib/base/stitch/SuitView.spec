#! Package base:stitch
#! Reactive [SuitView] extending `base:suit:SuitView` and replacing `base:scrap` imports with `base:stitch`.

Class of SuitView is SuitView{
	replace [String] is namespace: ['base', 'stitch'];

	replace [[String]] is using: [
		['base', 'suit', SuitView],
		['base', 'suit', SuitApp],
		['base', 'suit', 'layout'],
		['base', 'stitch']
	];
}
