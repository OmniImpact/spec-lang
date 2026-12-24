#! Package base:stitch
#! Reactive [StackedLineLayer] extending `base:chart:layer:graph:StackedLineLayer` with tracked emitter bindings.

## Accepts static values or emitters for visibility and stacked chart series.
Class of StackedLineLayer is StackedLineLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColorRule, ChartSeries]],
		['base', 'chart', 'layer', 'graph', [LineOverlapMode, StackedLineLayer]],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag]],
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
		local StackedLineLayer is selfRef: :;
		local Boolean is initVis: match(on: visible, when: [
			Boolean: local Function of Boolean(Boolean is v){ return v; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){ return em:current(); }
		]);
		local Array of ChartSeries is initSeries: match(on: series, when: [
			Array: local Function of Array of ChartSeries(Array of ChartSeries is v){ return v; },
			ListEmitter: local Function of Array of ChartSeries(ListEmitter of ChartSeries is em){ return Array(em:current()); }
		]);
		(
			name: name,
			visible: initVis,
			series: initSeries,
			colorRule: colorRule,
			useSeriesColor: useSeriesColor,
			fillAlpha: fillAlpha,
			maxSamples: maxSamples,
			unitSuffix: unitSuffix,
			overlapMode: overlapMode
		);
		match visible when [
			Boolean: local Function(Boolean is _v){},
			BoolEmitter: local Function(BoolEmitter is em){
				bag:track(slot: 'visible', emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					selfRef:setVisible(next: next);
				}));
			}
		];
		match series when [
			Array: local Function(Array of ChartSeries is _v){},
			ListEmitter: local Function(ListEmitter of ChartSeries is em){
				bag:track(slot: 'series', emitter: em, collector: em:collect(onEmit: local Function([ChartSeries] is next){
					selfRef:series: Array(next);
					selfRef:markDirty();
				}));
			}
		];
	}

	## Disconnects tracked signal subscriptions when the layer is disposed.
	replace Function is onLayerDispose(){
		bag:clear();
	}
}
