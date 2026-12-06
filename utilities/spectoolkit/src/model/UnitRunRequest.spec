#! Package spectoolkit:model
#! Background SpecUnit suite execution request for [BrowserWorkers].

Class is UnitRunRequest{
	replace [String] is namespace: ['spectoolkit', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'unit', SpecUnitSuiteWork]
	];

	String is rootDir: '';
	Array of SpecUnitSuiteWork is suites: Array();
}
