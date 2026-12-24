#! Package base:stitch
#! Reactive [Chart] extending `base:chart:Chart` with `nodeSignals`-tracked emitter bindings.

## Accepts static values or emitters for bounds, overlay toggle, visibility, and tooltip.
Class of Chart is Chart{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', Chart],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'sys', as Conditional()]
	];

	## Initializes a reactive [Chart] with [layers] and tracked emitter-backed configuration.
	merge Function is init(
		Array of IChartLayer is layers: Array(),
		Float | FloatEmitter is minY: 0.0,
		Float | FloatEmitter is maxY: 100.0,
		Float is plotPadLeftPt: 36.0,
		Float is plotPadRightPt: 8.0,
		Float is plotPadTopPt: 8.0,
		Float is plotPadBottomPt: 8.0,
		Float is minWidthPt: 160.0,
		Float is minHeightPt: 90.0,
		Float is widthPt: -1.0,
		Float is heightPt: -1.0,
		Boolean | BoolEmitter is showOverlay: true,
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: '',
		Function is onHover: local Function(Int is _relX, ChartViewport is _vp){}
	){
		local Chart is selfRef: :;
		local Float is initMinY: match(on: minY, when: [
			Float: local Function of Float(Float is v){ return v; },
			FloatEmitter: local Function of Float(FloatEmitter is em){ return em:current(); }
		]);
		local Float is initMaxY: match(on: maxY, when: [
			Float: local Function of Float(Float is v){ return v; },
			FloatEmitter: local Function of Float(FloatEmitter is em){ return em:current(); }
		]);
		local Boolean is initOverlay: match(on: showOverlay, when: [
			Boolean: local Function of Boolean(Boolean is v){ return v; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){ return em:current(); }
		]);
		(
			layers: layers,
			minY: initMinY,
			maxY: initMaxY,
			plotPadLeftPt: plotPadLeftPt,
			plotPadRightPt: plotPadRightPt,
			plotPadTopPt: plotPadTopPt,
			plotPadBottomPt: plotPadBottomPt,
			minWidthPt: minWidthPt,
			minHeightPt: minHeightPt,
			widthPt: widthPt,
			heightPt: heightPt,
			showOverlay: initOverlay,
			onHover: onHover
		);
		match minY when [
			Float: local Function(Float is _v){},
			FloatEmitter: local Function(FloatEmitter is em){
				selfRef:trackSignal(slot: 'chartMinY', emitter: em, collector: em:collect(onEmit: local Function(Float is next){
					selfRef:minY: next;
					selfRef:invalidate();
				}));
			}
		];
		match maxY when [
			Float: local Function(Float is _v){},
			FloatEmitter: local Function(FloatEmitter is em){
				selfRef:trackSignal(slot: 'chartMaxY', emitter: em, collector: em:collect(onEmit: local Function(Float is next){
					selfRef:maxY: next;
					selfRef:invalidate();
				}));
			}
		];
		match showOverlay when [
			Boolean: local Function(Boolean is _v){},
			BoolEmitter: local Function(BoolEmitter is em){
				selfRef:trackSignal(slot: 'chartOverlay', emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					selfRef:showOverlay: next;
					selfRef:invalidate();
				}));
			}
		];
		bindVisible(prop: visible);
		match tooltip when [
			String: local Function(String is v){ :tooltip: v; },
			TextEmitter: local Function(TextEmitter is em){
				:tooltip: em:current();
				selfRef:trackSignal(slot: 'chartTooltip', emitter: em, collector: em:collect(onEmit: local Function(String is next){
					selfRef:tooltip: next;
					selfRef:invalidate();
				}));
			}
		];
	}
}
