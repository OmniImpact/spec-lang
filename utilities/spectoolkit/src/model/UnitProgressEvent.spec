#! Package spectoolkit:model
#! Streaming SpecUnit execution progress event (`Compiling`, `Running`, `Completed`, `Finished`).

Class is UnitProgressEvent{
	replace [String] is namespace: ['spectoolkit', 'model'];

	merge [[String]] is using: [
		['base', 'tooling', 'unit', SpecUnitSuiteOutcome],
		['spectoolkit', 'model', UnitProgressKind]
	];

	UnitProgressKind is kind: UnitProgressKind:NONE;
	Int is suiteIdx: -1;
	Int is done: 0;
	Int is total: 0;
	Int is passed: 0;
	Int is failed: 0;
	SpecUnitSuiteOutcome is outcome: SpecUnitSuiteOutcome();
}
