#! Package specifide:model
#! A single ranked search hit displayed in the `Docs` tool panel.

## Search result row produced by [DocIndexer:search].
Class is DocSearchHit{
	replace [String] is namespace: ['specifide', 'model'];

	String is kindLabel: '';
	String is title: '';
	String is subtitle: '';
	String is targetId: '';
}
