#! Package base:tooling:unit
#! Compiled binary or early-finished outcome produced by [SpecUnitBatchRunner:compileStep].

Class is SpecUnitReadyRun{
	replace [String] is namespace: ['base', 'tooling', 'unit'];

	replace [[String]] is using: [
		['base', 'tooling', 'unit', [SpecUnitSuiteOutcome, SpecUnitSuiteWork]]
	];

	Int is idx: -1;
	SpecUnitSuiteWork is item: SpecUnitSuiteWork();
	String is binPath: '';
	Boolean is hasOutcome: false;
	SpecUnitSuiteOutcome is outcome: SpecUnitSuiteOutcome();
}
