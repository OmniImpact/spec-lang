#! Package base:stitch
#! Reactive [GridLayer] extending `base:chart:layer:GridLayer` with `StitchBind` bindings.

## Accepts static values or emitters for visibility, X-axis labels, and unit suffix.
Class of GridLayer is GridLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', 'layer', GridLayer],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag, TextEmitter]],
		['base', 'stitch', StitchBind],
		['base', 'struct', Array]
	];

	local SignalBag is bag: ();

	## Initializes a reactive [GridLayer] with optional emitter-backed [visible], [xLabels], and [unitSuffix].
	merge Function is init(
		String is name: 'grid',
		Boolean | BoolEmitter is visible: true,
		Int is rows: 4,
		Int is cols: 6,
		Boolean is showBackground: true,
		Boolean is showBorder: true,
		Boolean is showYLabels: true,
		Array of String | ListEmitter of String is xLabels: Array() as Array of String,
		String | TextEmitter is unitSuffix: '%',
		Int is lineAlpha: 44
	){
		(
			name: name,
			visible: StitchBind:bool(bag: bag, prop: visible, onUpdate: local Function(Boolean is v){ setVisible(next: v); }),
			rows: rows,
			cols: cols,
			showBackground: showBackground,
			showBorder: showBorder,
			showYLabels: showYLabels,
			xLabels: StitchBind:stringArrayList(bag: bag, prop: xLabels, onUpdate: local Function(Array of String is v){ :xLabels: v; markDirty(); }),
			unitSuffix: StitchBind:text(bag: bag, prop: unitSuffix, onUpdate: local Function(String is v){ :unitSuffix: v; markDirty(); }),
			lineAlpha: lineAlpha
		);
	}

	## Disconnects tracked signal subscriptions when the layer is disposed.
	replace Function is onLayerDispose(){
		bag:clear();
	}
}
