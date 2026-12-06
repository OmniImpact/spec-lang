#! Package base:tooling:unit
#! Completed outcome and parsed per-test cases for one [SpecUnitSuiteWork] execution.

Class is SpecUnitSuiteOutcome{
	replace [String] is namespace: ['base', 'tooling', 'unit'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'unit', SpecUnitCaseResult]
	];

	String is path: '';
	String is kind: '';
	Boolean is passed: true;
	String is note: '';
	String is rawOutput: '';
	Int is testsPassed: 0;
	Int is testsFailed: 0;
	Array of SpecUnitCaseResult is cases: Array();
}
