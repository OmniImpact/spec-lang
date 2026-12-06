#! Package base:tooling:lint
#! Aggregated directory/project lint report produced by [LintRunner].

Class is LintReport{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'lint', LintFileResult]
	];

	String is rootDir: '';
	Int is files: 0;
	Int is warnings: 0;
	Int is notices: 0;
	Int is broken: 0;
	Int is elapsedMs: 0;
	Array of LintFileResult is fileResults: Array();

	replace Function is init(String is rootDir: ''){
		:rootDir: rootDir;
		:fileResults: Array();
	}
}
