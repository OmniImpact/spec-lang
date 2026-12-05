#! Package spectoolkit:model
#! Per-tab navigation and content state for [TabContainer] in [SpecToolkit].

Class is DocTabState{
	replace [String] is namespace: ['spectoolkit', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['speclint', LintReport],
		['spectoolkit', 'model', [DocTabKind, NavHistory, SearchHit]]
	];

	DocTabKind is kind: DocTabKind:DOC;
	String is title: '';
	NavHistory is history: NavHistory();
	String is currentDocDir: '.';
	String is searchQuery: '';
	Array of SearchHit is searchHits: Array();
	LintReport is lintReport: LintReport();
	TextEmitter is markdown: TextEmitter(initial: '');
	TextEmitter is pendingAnchor: TextEmitter(initial: '');
}
