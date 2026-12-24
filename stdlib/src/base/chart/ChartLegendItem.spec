#! Package base:chart
#! Single legend entry pairing a short label with a semantic [ChartColor].

## Legend swatch entry rendered by [ChartLegend].
Class is ChartLegendItem{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', ChartColor]
	];

	String is label: '';
	ChartColor is color: ChartColor:MUTED;
}
