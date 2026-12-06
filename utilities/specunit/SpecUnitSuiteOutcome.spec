#! Package specunit
#! Completed outcome and parsed per-test cases for one [SpecUnitSuiteWork] execution.

Class is SpecUnitSuiteOutcome{
	replace [String] is namespace: ['specunit'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['specunit', SpecUnitCaseResult]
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
