#! Package base:stitch
#! Reactive [Chart] extending `base:chart:Chart` with `StitchBind`-tracked emitter bindings.

## Accepts static values or emitters for bounds, overlay toggle, visibility, and tooltip.
Class of Chart is Chart{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'chart', Chart],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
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
		Boolean is animate: true,
		Int is animFpsDivisor: 5,
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: '',
		Function is onHover: local Function(Int is _relX, ChartViewport is _vp){}
	){
		(
			layers: layers,
			minY: StitchBind:float(bag: signals(), prop: minY, onUpdate: local Function(Float is v){ :minY: v; invalidate(); }),
			maxY: StitchBind:float(bag: signals(), prop: maxY, onUpdate: local Function(Float is v){ :maxY: v; invalidate(); }),
			plotPadLeftPt: plotPadLeftPt,
			plotPadRightPt: plotPadRightPt,
			plotPadTopPt: plotPadTopPt,
			plotPadBottomPt: plotPadBottomPt,
			minWidthPt: minWidthPt,
			minHeightPt: minHeightPt,
			widthPt: widthPt,
			heightPt: heightPt,
			showOverlay: StitchBind:bool(bag: signals(), prop: showOverlay, onUpdate: local Function(Boolean is v){ :showOverlay: v; invalidate(); }),
			animate: animate,
			animFpsDivisor: animFpsDivisor,
			onHover: onHover
		);
		bindCommon(visible: visible, tooltip: tooltip);
	}
}
