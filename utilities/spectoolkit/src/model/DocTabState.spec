#! Package spectoolkit:model
#! Per-tab navigation and content state for [TabContainer] in [SpecToolkit].

Class is DocTabState{
	replace [String] is namespace: ['spectoolkit', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'tooling', 'lint', LintReport],
		['base', 'tooling', 'unit', SpecUnitSuiteWork],
		['spectoolkit', 'model', [DocTabKind, NavHistory, SearchHit]]
	];

	DocTabKind is kind: DocTabKind:DOC;
	String is title: '';
	NavHistory is history: ();
	String is currentDocDir: '.';
	String is searchQuery: '';
	Array of SearchHit is searchHits: Array();
	LintReport is lintReport: ();
	String is projectRoot: '';
	Array of SpecUnitSuiteWork is unitSuites: Array();
	TextEmitter is markdown: (initial: '');
	TextEmitter is pendingAnchor: (initial: '');
}
