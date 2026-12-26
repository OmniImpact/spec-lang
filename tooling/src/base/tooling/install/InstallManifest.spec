#! Package base:tooling:install
#! Serialized package metadata embedded inside an installer bundle (`installer/meta.json`).

## Serialized package metadata embedded inside an installer bundle (`installer/meta.json`).
Class of JsonModel is InstallManifest{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'data', JsonModel],
		['base', 'struct', Array]
	];

	String is name: '';
	String is displayName: '';
	String is version: '0.1.0';
	String is description: '';
	String is category: '';
	Int is buildTimestamp: 0;
	String is iconRelPath: '';
	String is iconExt: '';
	Boolean is hasLibs: false;
	Array is fileExtensions: Array();
	Array of String is defaultExtensions: Array();
}
