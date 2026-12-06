#! Package specunit
#! Parsed single test case result (`[PASS]`/`[FAIL]`) from a SpecUnit suite run.

Class is SpecUnitCaseResult{
	replace [String] is namespace: ['specunit'];

	String is name: '';
	Boolean is passed: true;
	String is output: '';
}
