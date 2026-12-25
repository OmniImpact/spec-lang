#! Package base:chart
#! Horizontal reference annotation descriptor for [AnnotationLayer].

## Reference line and optional label drawn across the chart plot area.
Class is ChartAnnotation{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', ChartColor]
	];

	Float is value: 0.0;
	String is label: '';
	ChartColor is color: ChartColor:NEUTRAL;
}
