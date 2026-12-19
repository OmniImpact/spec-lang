#! Package specifide:model
#! A parsed class, interface, enum, or function declaration inside a `.spec` file.

## Symbol metadata extracted by [DocIndexer] from a `.spec` source file.
Class is DocSymbolEntry{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['specifide', 'model', DocItemKind]
	];

	DocItemKind is kind: DocItemKind:CLASS;
	String is name: '';
	String is signature: '';
	String is doc: '';
	Int is line: 1;
	String is filePath: '';
}
