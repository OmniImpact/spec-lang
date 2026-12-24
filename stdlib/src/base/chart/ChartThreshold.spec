#! Package base:chart
#! Value-threshold color tint rule entry for [ChartColorRule].

## Associates a minimum numeric [value] with a semantic [ChartColor] tint and [blend] ratio.
Class is ChartThreshold{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', ChartColor]
	];

	Float is value: 0.0;
	ChartColor is color: ChartColor:ALERT;
	Float is blend: 0.65;

	## Initializes a [ChartThreshold] triggered when a value is `>=` [value].
	replace Function is init(
		Float is value: 0.0,
		ChartColor is color: ChartColor:ALERT,
		Float is blend: 0.65
	){
		:value: value;
		:color: color;
		:blend: blend;
	}
}
