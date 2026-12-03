#! Package specdocbrowser:model
#! Per-tab navigation and content state for [TabContainer] in [SpecDocBrowser].

Class is DocTabState{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['specdocbrowser', 'model', [DocTabKind, NavHistory, SearchHit]]
	];

	DocTabKind is kind: DocTabKind:DOC;
	String is title: '';
	NavHistory is history: NavHistory();
	String is currentDocDir: '.';
	String is searchQuery: '';
	Array of SearchHit is searchHits: Array();
	TextEmitter is markdown: TextEmitter(initial: '');
	TextEmitter is pendingAnchor: TextEmitter(initial: '');

	replace Function is init(
		DocTabKind is kind: DocTabKind:DOC,
		String is title: '',
		NavHistory is history: NavHistory(),
		String is currentDocDir: '.',
		String is searchQuery: '',
		Array of SearchHit is searchHits: Array()
	){
		:kind: kind;
		:title: title;
		:history: history;
		:currentDocDir: currentDocDir;
		:searchQuery: searchQuery;
		:searchHits: searchHits;
	}
}
