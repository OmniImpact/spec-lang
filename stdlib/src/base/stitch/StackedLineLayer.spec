#! Package base:stitch
#! Reactive [StackedLineLayer] extending `base:chart:layer:graph:StackedLineLayer` with `StitchBind` bindings.

## Accepts static values or emitters for visibility and stacked chart series.
Class of StackedLineLayer is StackedLineLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColorRule, ChartSeries]],
		['base', 'chart', 'layer', 'graph', [LineOverlapMode, StackedLineLayer]],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag]],
		['base', 'stitch', StitchBind],
		['base', 'struct', Array]
	];

	local SignalBag is bag: ();

	## Initializes a reactive [StackedLineLayer] with optional emitter-backed [visible] and [series].
	merge Function is init(
		String is name: 'stacked-line',
		Boolean | BoolEmitter is visible: true,
		Array of ChartSeries | ListEmitter of ChartSeries is series: Array() as Array of ChartSeries,
		ChartColorRule is colorRule: (),
		Boolean is useSeriesColor: false,
		Int is fillAlpha: 77,
		Int is maxSamples: 0,
		String is unitSuffix: '%',
		LineOverlapMode is overlapMode: LineOverlapMode:OVERWRITE
	){
		(
			name: name,
			visible: StitchBind:bool(bag: bag, prop: visible, onUpdate: local Function(Boolean is v){ setVisible(next: v); }),
			series: StitchBind:chartSeriesList(bag: bag, prop: series, onUpdate: local Function(Array of ChartSeries is v){ :series: v; onDataUpdated(); }),
			colorRule: colorRule,
			useSeriesColor: useSeriesColor,
			fillAlpha: fillAlpha,
			maxSamples: maxSamples,
			unitSuffix: unitSuffix,
			overlapMode: overlapMode
		);
	}

	## Disconnects tracked signal subscriptions when the layer is disposed.
	replace Function is onLayerDispose(){
		bag:clear();
	}
}
