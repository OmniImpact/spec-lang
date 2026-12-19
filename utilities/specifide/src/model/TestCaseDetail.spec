#! Package specifide:model
#! Display model for a single executed SpecUnit test case with optional extracted docstring.

## Carries pass/fail status, [doc] comment, and captured [output] for a test case [Accordion].
Class is TestCaseDetail{
	replace [String] is namespace: ['specifide', 'model'];

	String is name: '';
	Boolean is passed: false;
	String is doc: '';
	String is output: '';
}
