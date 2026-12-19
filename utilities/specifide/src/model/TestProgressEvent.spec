#! Package specifide:model
#! Atomic event payload carrying SpecUnit progress updates across worker and UI threads.

## Single event object drained atomically from [TestProgressListener] by [TestCoordinator].
Class is TestProgressEvent{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'tooling', 'unit', SpecUnitSuiteOutcome],
		['specifide', 'model', TestEventKind]
	];

	TestEventKind is kind: TestEventKind:COMPILING;
	Int is idx: -1;
	Float is fraction: 0.0;
	Int is runGen: 0;
	SpecUnitSuiteOutcome is outcome: ();

	## Initializes a [TestProgressEvent].
	replace Function is init(
		TestEventKind is kind: TestEventKind:COMPILING,
		Int is idx: -1,
		Float is fraction: 0.0,
		Int is runGen: 0,
		SpecUnitSuiteOutcome is outcome: ()
	){
		:kind: kind;
		:idx: idx;
		:fraction: fraction;
		:runGen: runGen;
		:outcome: outcome;
	}
}
