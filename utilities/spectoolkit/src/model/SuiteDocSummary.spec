#! Package spectoolkit:model
#! Extracted class-level and per-test method documentation for a SpecUnit suite file.

Class is SuiteDocSummary{
	replace [String] is namespace: ['spectoolkit', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Map]
	];

	String is classDoc: '';
	Map of String to String is methodDocs: [:];
}
