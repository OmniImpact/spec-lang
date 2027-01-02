#! Package base:tooling:install
#! Subset of `.specbuild/config.json` read from installed binaries by [AppInspector].

## Subset of `.specbuild/config.json` read from installed binaries by [AppInspector].
Class of JsonModel is EmbeddedBuildConfig{
	replace [String] is namespace: ['base', 'tooling', 'install'];

	merge [[String]] is using: [
		['base', 'data', JsonModel]
	];

	String is name: '';
	String is displayName: '';
	String is version: '';
	String is description: '';
	Int is buildTimestamp: 0;
	String is backend: '';
}
