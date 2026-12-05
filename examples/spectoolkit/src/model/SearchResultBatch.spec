#! Package spectoolkit:model
#! Background search result payload sent from worker [Task] to UI thread via [Channel].

Class is SearchResultBatch{
	replace [String] is namespace: ['spectoolkit', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['spectoolkit', 'model', SearchHit]
	];

	Boolean is hasQuery: false;
	String is query: '';
	Array of SearchHit is hits: Array();
}
