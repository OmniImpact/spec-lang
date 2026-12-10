#! Package base:suit
#! Standard theming and DPI scaling contract implemented by [Node], [Dialog], and Suit widgets.

Interface is IThemeable{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', Theme],
		['base', 'suit', 'layout', Scale]
	];

	## Propagates [theme] styling tokens to this element and its subtree.
	Function is applyTheme(Theme is theme);

	## Propagates DPI [scale] to this element and its subtree.
	Function is setScale(Scale is scale);
}
