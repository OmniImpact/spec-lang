#! Package base:chart
#! Immutable data series descriptor for [base:chart] layers.

## Named numeric series styled with a typed [ChartColor].
Class is ChartSeries{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', ChartColor],
		['base', 'struct', Array]
	];

	String is name: '';
	Array of Float is values: Array();
	ChartColor is color: ChartColor:PASSIVE;
	Int is fillAlpha: 44;
	Float is strokeWidthPt: 1.8;
}
