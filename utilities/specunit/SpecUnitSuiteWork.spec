#! Package specunit
#! Discovered SpecUnit runnable work item (`suite`, `negative`, `negative-case`, or `run-fail`).

Class is SpecUnitSuiteWork{
	replace [String] is namespace: ['specunit'];

	String is path: '';
	String is kind: '';
	[String] is expect: [];
	String is inlineSource: '';
	Int is expectedTests: 1;
	Int is priorityPosition: 0;
}
