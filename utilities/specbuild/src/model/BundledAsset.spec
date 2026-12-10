#! Package specbuild:model
#! Single asset entry in a `specbuild.json` manifest's `bundled` array.

Class is BundledAsset{
	replace [String] is namespace: ['specbuild', 'model'];

	String is src: '';
	String is dest: '';
}
