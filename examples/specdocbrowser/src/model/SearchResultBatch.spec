#! Package specdocbrowser:model
#! Background search result payload sent from worker [Task] to UI thread via [Channel].

Class is SearchResultBatch{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specdocbrowser', 'model', SearchHit]
	];

	Boolean is hasQuery: false;
	String is query: '';
	Array of SearchHit is hits: Array();

	replace Function is init(
		Boolean is hasQuery: false,
		String is query: '',
		Array of SearchHit is hits: Array()
	){
		:hasQuery: hasQuery;
		:query: query;
		:hits: hits;
	}
}
