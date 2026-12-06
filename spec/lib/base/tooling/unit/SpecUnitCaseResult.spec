#! Package base:tooling:unit
#! Parsed single test case result (`[PASS]`/`[FAIL]`) from a SpecUnit suite run.

Class is SpecUnitCaseResult{
	replace [String] is namespace: ['base', 'tooling', 'unit'];

	String is name: '';
	Boolean is passed: true;
	String is output: '';
}
