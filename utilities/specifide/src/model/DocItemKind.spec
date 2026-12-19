#! Package specifide:model
#! Kind discriminator for indexed documentation entries.

## Enumerates entry kinds indexed by [DocIndexer].
Enum is DocItemKind{
	replace [String] is namespace: ['specifide', 'model'];

	GUIDE,
	PACKAGE,
	CLASS,
	METHOD,
	FIELD
}
