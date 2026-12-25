#! Package base:stitch
#! Reactive [ArcGaugeLayer] extending `base:chart:layer:graph:ArcGaugeLayer` with `StitchBind` bindings.

## Accepts static values or emitters for visibility, value, center label, and bottom label.
Class of ArcGaugeLayer is ArcGaugeLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', ChartColorRule],
		['base', 'chart', 'layer', 'graph', ArcGaugeLayer],
		['base', 'signal', [BoolEmitter, FloatEmitter, SignalBag, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	local SignalBag is bag: ();

	## Initializes a reactive [ArcGaugeLayer] with optional emitter-backed [visible], [value], [label], and [bottomLabel].
	merge Function is init(
		String is name: 'arc-gauge',
		Boolean | BoolEmitter is visible: true,
		Float | FloatEmitter is value: 0.0,
		String | TextEmitter is label: '',
		Boolean is showLabel: true,
		String | TextEmitter is bottomLabel: '',
		ChartColorRule is colorRule: (),
		Float is strokeWidthPt: 9.0,
		Float is cornerRadiusPt: 2.0
	){
		(
			name: name,
			visible: StitchBind:bool(bag: bag, prop: visible, onUpdate: local Function(Boolean is v){ setVisible(next: v); }),
			value: StitchBind:float(bag: bag, prop: value, onUpdate: local Function(Float is v){ :value: v; markDirty(); }),
			label: StitchBind:text(bag: bag, prop: label, onUpdate: local Function(String is v){ :label: v; markDirty(); }),
			showLabel: showLabel,
			bottomLabel: StitchBind:text(bag: bag, prop: bottomLabel, onUpdate: local Function(String is v){ :bottomLabel: v; markDirty(); }),
			colorRule: colorRule,
			strokeWidthPt: strokeWidthPt,
			cornerRadiusPt: cornerRadiusPt
		);
	}

	## Disconnects tracked signal subscriptions when the layer is disposed.
	replace Function is onLayerDispose(){
		bag:clear();
	}
}
