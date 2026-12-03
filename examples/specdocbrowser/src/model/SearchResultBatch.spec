#! Package specdocbrowser:model
#! Background search result payload sent from worker [Task] to UI thread via [Channel].

Class is SearchResultBatch{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	Boolean is hasQuery: false;
	Array of String is labels: Array();
	Array of String is targetIds: Array();

	replace Function is init(
		Boolean is hasQuery: false,
		Array of String is labels: Array(),
		Array of String is targetIds: Array()
	){
		:hasQuery: hasQuery;
		:labels: labels;
		:targetIds: targetIds;
	}
}
