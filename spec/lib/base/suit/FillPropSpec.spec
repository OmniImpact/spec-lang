#! Package base:suit
#! Schema descriptor for a single configurable property on a [Fill], including its valid range.

Class is FillPropSpec{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', FillPropKind]
	];

	String is key: '';
	String is label: '';
	FillPropKind is kind: FillPropKind:FLOAT;
	Float is minVal: 0.0;
	Float is maxVal: 1.0;
	Float is step: 0.01;
	Boolean is advanced: false;
	Array of String is options: Array();

	## Initializes a new [FillPropSpec] instance with [key], [label], [kind], [minVal], ....
	replace Function is init(
		String is key: '',
		String is label: '',
		FillPropKind is kind: FillPropKind:FLOAT,
		Float is minVal: 0.0,
		Float is maxVal: 1.0,
		Float is step: 0.01,
		Boolean is advanced: false,
		Array of String is options: Array()
	){
		:key: key;
		:label: label;
		:kind: kind;
		:minVal: minVal;
		:maxVal: maxVal;
		:step: step;
		:advanced: advanced;
		:options: options;
	}
}
