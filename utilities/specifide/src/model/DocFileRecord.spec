#! Package specifide:model
#! Indexed metadata for a single Markdown guide or `.spec` source file.

## Holds title, package, SpecDoc header, raw text, and parsed symbols for one file.
Class is DocFileRecord{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', DocSymbolEntry]
	];

	String is path: '';
	String is relPath: '';
	String is title: '';
	String is packageName: '';
	String is headerDoc: '';
	Boolean is isMarkdown: false;
	Int is modifiedNs: 0;
	Int is size: 0;
	String is rawContent: '';
	String is searchLower: '';
	Array of DocSymbolEntry is symbols: Array();
}
