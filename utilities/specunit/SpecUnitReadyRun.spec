#! Package specunit
#! Compiled binary or early-finished outcome produced by [SpecUnitBatchRunner:compileStep].

Class is SpecUnitReadyRun{
	replace [String] is namespace: ['specunit'];

	replace [[String]] is using: [
		['specunit', [SpecUnitSuiteOutcome, SpecUnitSuiteWork]]
	];

	Int is idx: -1;
	SpecUnitSuiteWork is item: SpecUnitSuiteWork();
	String is binPath: '';
	Boolean is hasOutcome: false;
	SpecUnitSuiteOutcome is outcome: SpecUnitSuiteOutcome();
}
