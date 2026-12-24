#! Package base:stitch
#! Reactive [BarLayer] extending `base:chart:layer:graph:BarLayer` with tracked emitter bindings.

## Accepts static values or emitters for visibility and bar values.
Class of BarLayer is BarLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColor, ChartColorRule]],
		['base', 'chart', 'layer', 'graph', BarLayer],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag]],
		['base', 'struct', Array]
	];

	local SignalBag is bag: ();

	## Initializes a reactive [BarLayer] with optional emitter-backed [visible] and [values].
	merge Function is init(
		String is name: 'bars',
		Boolean | BoolEmitter is visible: true,
		Array of Float | ListEmitter of Float is values: Array() as Array of Float,
		Array of ChartColor is colors: Array(),
		ChartColorRule is colorRule: (),
		Int is fillAlpha: 215,
		Float is gapPx: 3.0,
		Boolean is showBackground: true,
		Boolean is showBorder: true,
		Boolean is showBarLabels: false,
		Array of String is barLabels: Array()
	){
		local BarLayer is selfRef: :;
		local Boolean is initVis: match(on: visible, when: [
			Boolean: local Function of Boolean(Boolean is v){ return v; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){ return em:current(); }
		]);
		local Array of Float is initVals: match(on: values, when: [
			Array: local Function of Array of Float(Array of Float is v){ return v; },
			ListEmitter: local Function of Array of Float(ListEmitter of Float is em){ return Array(em:current()); }
		]);
		(
			name: name,
			visible: initVis,
			values: initVals,
			colors: colors,
			colorRule: colorRule,
			fillAlpha: fillAlpha,
			gapPx: gapPx,
			showBackground: showBackground,
			showBorder: showBorder,
			showBarLabels: showBarLabels,
			barLabels: barLabels
		);
		match visible when [
			Boolean: local Function(Boolean is _v){},
			BoolEmitter: local Function(BoolEmitter is em){
				bag:track(slot: 'visible', emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					selfRef:setVisible(next: next);
				}));
			}
		];
		match values when [
			Array: local Function(Array of Float is _v){},
			ListEmitter: local Function(ListEmitter of Float is em){
				bag:track(slot: 'values', emitter: em, collector: em:collect(onEmit: local Function([Float] is next){
					selfRef:values: Array(next);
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
