#! Package base:tooling:init
#! Structured result returned by [ProjectScaffolder:scaffold].

Class is ScaffoldResult{
	replace [String] is namespace: ['base', 'tooling', 'init'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Boolean is ok: false;
	String is projectName: '';
	String is targetPath: '';
	String is manifestPath: '';
	String is modeLabel: 'application';
	String is errorMessage: '';
	Array of String is createdFiles: Array();
}
