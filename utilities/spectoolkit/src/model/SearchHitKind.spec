#! Package spectoolkit:model
#! Kind classification for [SearchHit] entries (packages, classes, methods, fields, headings, docs).

Enum is SearchHitKind{
	replace [String] is namespace: ['spectoolkit', 'model'];

	PACKAGE,
	CLASS,
	METHOD,
	FIELD,
	HEADING,
	DOC
}
