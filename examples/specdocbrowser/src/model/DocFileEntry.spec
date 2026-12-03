#! Package specdocbrowser:model
#! Indexed metadata, symbols, links, and `DOCS.md` anchors for a single file.

Class is DocFileEntry{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['specdocbrowser', 'model', DocSymbol]
	];

	String is path: '';
	String is kind: 'spec';
	Int is modifiedNs: 0;
	Int is size: 0;
	String is packageName: '';
	String is title: '';
	String is summary: '';
	String is searchTextLower: '';
	Array of String is headings: Array();
	Array of DocSymbol is symbols: Array();
	Map of String to String is beforeAnchors: [:];
	Map of String to String is afterAnchors: [:];
	Array of String is links: Array();

	replace Function is init(
		String is path: '',
		String is kind: 'spec',
		Int is modifiedNs: 0,
		Int is size: 0,
		String is packageName: '',
		String is title: '',
		String is summary: '',
		String is searchTextLower: '',
		Array of String is headings: Array(),
		Array of DocSymbol is symbols: Array(),
		Map of String to String is beforeAnchors: [:],
		Map of String to String is afterAnchors: [:],
		Array of String is links: Array()
	){
		:path: path;
		:kind: kind;
		:modifiedNs: modifiedNs;
		:size: size;
		:packageName: packageName;
		:title: title;
		:summary: summary;
		:searchTextLower: searchTextLower;
		:headings: headings;
		:symbols: symbols;
		:beforeAnchors: beforeAnchors;
		:afterAnchors: afterAnchors;
		:links: links;
	}
}
