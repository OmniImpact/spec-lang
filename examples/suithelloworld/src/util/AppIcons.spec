#! Package suithelloworld:util
#! Bundled SVG icon loader for SuitHelloWorld.

Class is AppIcons{
	replace [String] is namespace: ['suithelloworld', 'util'];

	merge [[String]] is using: [
		['base', 'sys', Bundle]
	];

	## Returns the bundled application SVG icon, or `''` if not running from a bundle.
	held Function of String is appIcon(){
		return Bundle():readText(path: 'resources/icons/app-icon.svg');
	}
}
