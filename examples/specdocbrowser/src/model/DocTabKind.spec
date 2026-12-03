#! Package specdocbrowser:model
#! Kind classification for [DocTabState] pages (`DOC` or `SEARCH`).

Enum is DocTabKind{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	DOC,
	SEARCH
}
