#! Package specbuild:model
#! Typed build manifest model deterministically deserialized via [base:data:JsonMapper].

Class of JsonModel is BuildManifest{
	replace [String] is namespace: ['specbuild', 'model'];

	merge [[String]] is using: [
		['base', 'data', JsonModel],
		['base', 'struct', Array],
		['specbuild', 'model', [BundledAsset, TestsManifest]]
	];

	String is name: 'app';
	String is version: '0.1.0';
	String is description: '';
	String is source: '';
	String is output: '';
	Array of String is sourceDirs: Array();
	Array of String is libDirs: Array();
	Array of String is flags: Array();
	Array of String is libs: Array();
	Array of String is plugins: Array();
	Boolean is includeDefaultPlugins: true;
	Array of BundledAsset is bundled: Array();
	Boolean is physicalPixelDimensions: false;
	String is icon: '';
	String is category: '';
	Array is fileExtensions: Array();
	Array of String is defaultExtensions: Array();
	String is compiler: '';
	String is linter: '';
	TestsManifest is tests: ();
}
