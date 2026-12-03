#! Package specdocbrowser:model
#! Structured search result hit containing display metadata, context snippets, and navigation target.

Class is SearchHit{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['specdocbrowser', 'model', SearchHitKind],
		['specdocbrowser', 'util', BrowserIcons]
	];

	String is title: '';
	SearchHitKind is kind: SearchHitKind:DOC;
	String is iconSvg: '';
	String is subtitle: '';
	String is snippet: '';
	String is fullSnippet: '';
	String is targetId: '';

	replace Function is init(
		String is title: '',
		SearchHitKind is kind: SearchHitKind:DOC,
		String is subtitle: '',
		String is snippet: '',
		String is fullSnippet: '',
		String is targetId: ''
	){
		:title: title;
		:kind: kind;
		:iconSvg: BrowserIcons:shared:iconForKind(kind: kind);
		:subtitle: subtitle;
		:snippet: snippet;
		:fullSnippet: if({ fullSnippet != '' }, { fullSnippet }, { snippet });
		:targetId: targetId;
	}
}
