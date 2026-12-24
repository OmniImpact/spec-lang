#! Package base:stitch
#! Reactive [ArcGaugeLayer] extending `base:chart:layer:graph:ArcGaugeLayer` with tracked emitter bindings.

## Accepts static values or emitters for visibility, value, center label, and bottom label.
Class of ArcGaugeLayer is ArcGaugeLayer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', ChartColorRule],
		['base', 'chart', 'layer', 'graph', ArcGaugeLayer],
		['base', 'signal', [BoolEmitter, FloatEmitter, SignalBag, TextEmitter]]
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
		local ArcGaugeLayer is selfRef: :;
		local Boolean is initVis: match(on: visible, when: [
			Boolean: local Function of Boolean(Boolean is v){ return v; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){ return em:current(); }
		]);
		local Float is initVal: match(on: value, when: [
			Float: local Function of Float(Float is v){ return v; },
			FloatEmitter: local Function of Float(FloatEmitter is em){ return em:current(); }
		]);
		local String is initLbl: match(on: label, when: [
			String: local Function of String(String is v){ return v; },
			TextEmitter: local Function of String(TextEmitter is em){ return em:current(); }
		]);
		local String is initBottom: match(on: bottomLabel, when: [
			String: local Function of String(String is v){ return v; },
			TextEmitter: local Function of String(TextEmitter is em){ return em:current(); }
		]);
		(
			name: name,
			visible: initVis,
			value: initVal,
			label: initLbl,
			showLabel: showLabel,
			bottomLabel: initBottom,
			colorRule: colorRule,
			strokeWidthPt: strokeWidthPt,
			cornerRadiusPt: cornerRadiusPt
		);
		match visible when [
			Boolean: local Function(Boolean is _v){},
			BoolEmitter: local Function(BoolEmitter is em){
				bag:track(slot: 'visible', emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					selfRef:setVisible(next: next);
				}));
			}
		];
		match value when [
			Float: local Function(Float is _v){},
			FloatEmitter: local Function(FloatEmitter is em){
				bag:track(slot: 'value', emitter: em, collector: em:collect(onEmit: local Function(Float is next){
					selfRef:value: next;
					selfRef:markDirty();
				}));
			}
		];
		match label when [
			String: local Function(String is _v){},
			TextEmitter: local Function(TextEmitter is em){
				bag:track(slot: 'label', emitter: em, collector: em:collect(onEmit: local Function(String is next){
					selfRef:label: next;
					selfRef:markDirty();
				}));
			}
		];
		match bottomLabel when [
			String: local Function(String is _v){},
			TextEmitter: local Function(TextEmitter is em){
				bag:track(slot: 'bottomLabel', emitter: em, collector: em:collect(onEmit: local Function(String is next){
					selfRef:bottomLabel: next;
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
