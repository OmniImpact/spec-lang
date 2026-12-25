#! Package base:stitch
#! Reactive [BarLayer] extending `base:chart:layer:graph:BarLayer` with `StitchBind` bindings.

## Accepts static values or emitters for visibility and bar values.
Class of BarLayer is BarLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColor, ChartColorRule]],
		['base', 'chart', 'layer', 'graph', BarLayer],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag]],
		['base', 'stitch', StitchBind],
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
		(
			name: name,
			visible: StitchBind:bool(bag: bag, prop: visible, onUpdate: local Function(Boolean is v){ setVisible(next: v); }),
			values: StitchBind:floatList(bag: bag, prop: values, onUpdate: local Function(Array of Float is v){ :values: v; markDirty(); }),
			colors: colors,
			colorRule: colorRule,
			fillAlpha: fillAlpha,
			gapPx: gapPx,
			showBackground: showBackground,
			showBorder: showBorder,
			showBarLabels: showBarLabels,
			barLabels: barLabels
		);
	}

	## Disconnects tracked signal subscriptions when the layer is disposed.
	replace Function is onLayerDispose(){
		bag:clear();
	}
}
