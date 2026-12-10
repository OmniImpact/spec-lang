#! Package specunit:model
#! Recorded pass/fail verdict and diagnostics for one SpecUnit suite or negative case.

Class is SuiteResult{
	replace [String] is namespace: ['specunit', 'model'];

	String is name: '';
	Boolean is passed: true;
	String is note: '';
	String is report: '';
	Int is scopeLevel: 2;
	Int is expectedTests: 1;
	Int is tPassed: 0;
	Int is tFailed: 0;

	## Initializes a [SuiteResult] for [suiteName].
	replace Function is init(
		String is suiteName: '',
		Boolean is passed: true,
		String is note: '',
		String is report: '',
		Int is scopeLevel: 2,
		Int is expectedTests: 1,
		Int is tPassed: 0,
		Int is tFailed: 0
	){
		name: suiteName;
		:passed: passed;
		:note: note;
		:report: report;
		:scopeLevel: scopeLevel;
		:expectedTests: expectedTests;
		:tPassed: tPassed;
		:tFailed: tFailed;
	}
}
