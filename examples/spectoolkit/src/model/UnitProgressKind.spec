#! Package spectoolkit:model
#! Lifecycle phase of a streaming [UnitProgressEvent].

Enum is UnitProgressKind{
	replace [String] is namespace: ['spectoolkit', 'model'];

	NONE,
	COMPILING,
	RUNNING,
	COMPLETED,
	FINISHED
}
