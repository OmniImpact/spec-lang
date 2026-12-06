#! Package spectoolkit:model
#! Background SpecUnit suite discovery batch for [BrowserWorkers].

Class is UnitDiscoveryBatch{
	replace [String] is namespace: ['spectoolkit', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'unit', SpecUnitSuiteWork]
	];

	String is dirPath: '';
	Array of SpecUnitSuiteWork is suites: Array();
}
