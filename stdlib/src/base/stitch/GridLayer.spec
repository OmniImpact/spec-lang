#! Package base:stitch
#! Reactive [GridLayer] extending `base:chart:layer:GridLayer` with tracked emitter bindings.

## Accepts static values or emitters for visibility, X-axis labels, and unit suffix.
Class of GridLayer is GridLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', 'layer', GridLayer],
		['base', 'signal', [BoolEmitter, ListEmitter, SignalBag, TextEmitter]],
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
		local GridLayer is selfRef: :;
		local Boolean is initVis: match(on: visible, when: [
			Boolean: local Function of Boolean(Boolean is v){ return v; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){ return em:current(); }
		]);
		local Array of String is initX: match(on: xLabels, when: [
			Array: local Function of Array of String(Array of String is v){ return v; },
			ListEmitter: local Function of Array of String(ListEmitter of String is em){ return Array(em:current()); }
		]);
		local String is initUnit: match(on: unitSuffix, when: [
			String: local Function of String(String is v){ return v; },
			TextEmitter: local Function of String(TextEmitter is em){ return em:current(); }
		]);
		(
			name: name,
			visible: initVis,
			rows: rows,
			cols: cols,
			showBackground: showBackground,
			showBorder: showBorder,
			showYLabels: showYLabels,
			xLabels: initX,
			unitSuffix: initUnit,
			lineAlpha: lineAlpha
		);
		match visible when [
			Boolean: local Function(Boolean is _v){},
			BoolEmitter: local Function(BoolEmitter is em){
				bag:track(slot: 'visible', emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					selfRef:setVisible(next: next);
				}));
			}
		];
		match xLabels when [
			Array: local Function(Array of String is _v){},
			ListEmitter: local Function(ListEmitter of String is em){
				bag:track(slot: 'xLabels', emitter: em, collector: em:collect(onEmit: local Function([String] is next){
					selfRef:xLabels: Array(next);
					selfRef:markDirty();
				}));
			}
		];
		match unitSuffix when [
			String: local Function(String is _v){},
			TextEmitter: local Function(TextEmitter is em){
				bag:track(slot: 'unitSuffix', emitter: em, collector: em:collect(onEmit: local Function(String is next){
					selfRef:unitSuffix: next;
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
