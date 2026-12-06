#! Package spectoolkit:model
#! Kind classification for [DocTabState] pages (`DOC` or `SEARCH`).

Enum is DocTabKind{
	replace [String] is namespace: ['spectoolkit', 'model'];

	DOC,
	SEARCH,
	LINT,
	TEST_RUNNER
}
