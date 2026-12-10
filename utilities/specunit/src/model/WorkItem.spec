#! Package specunit:model
#! Discovered test suite or negative-case work item queued for compilation and execution.

Class is WorkItem{
	replace [String] is namespace: ['specunit', 'model'];

	String is path: '';
	String is kind: '';
	[String] is expect: [];
	String is inlineSource: '';
	Int is expectedTests: 1;
	Int is priorityPosition: 0;
	Int is scopeLevel: 2;

	## Initializes a [WorkItem] with its source [itemPath], [itemKind], expectations, and scheduling metadata.
	replace Function is init(
		String is itemPath: '',
		String is itemKind: '',
		[String] is itemExpect: [],
		String is source: '',
		Int is expectedTests: 1,
		Int is priorityPosition: 0,
		Int is scopeLevel: 2
	){
		path: itemPath;
		kind: itemKind;
		expect: itemExpect;
		inlineSource: source;
		:expectedTests: expectedTests;
		:priorityPosition: priorityPosition;
		:scopeLevel: scopeLevel;
	}
}
