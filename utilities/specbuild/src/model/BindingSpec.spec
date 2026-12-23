#! Package specbuild:model
#! Typed `bindings` entry in a build or plugin manifest for automatic `specbind` execution.

Class of JsonModel is BindingSpec{
	replace [String] is namespace: ['specbuild', 'model'];

	merge [[String]] is using: [
		['base', 'data', JsonModel],
		['base', 'struct', Array]
	];

	String is spec: '';
	String is template: '';
	String is output: '';
	String is lib: '';
	Array of String is includeDirs: Array();
	Array of String is os: Array();
}
