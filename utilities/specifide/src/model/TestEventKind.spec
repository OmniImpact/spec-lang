#! Package specifide:model
#! Kind discriminator for background SpecUnit progress events emitted by [TestProgressListener].

## Event kinds pushed by [TestProgressListener] and drained atomically by [TestCoordinator].
Enum is TestEventKind{
	replace [String] is namespace: ['specifide', 'model'];

	COMPILING,
	COMPILE_PROGRESS,
	RUNNING,
	COMPLETED,
	FINISHED
}
