#! Package specbuild:model
#! Nested `tests` configuration section of a `specbuild.json` manifest.

Class is TestsManifest{
	replace [String] is namespace: ['specbuild', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Array of String is dirs: Array();
	String is runner: 'specunit';
}
