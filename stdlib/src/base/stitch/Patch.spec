#! Package base:stitch
#! Reactive [Patch] wrapper extending `base:scrap:Patch` with emitter bindings.

## Accepts static values or emitters for sizing, visibility, tinting, opacity, tooltip, and revision.
Class of Patch is Patch{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'scrap', Patch],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Patch] widget.
	merge Function is init(
		Float | FloatEmitter is widthPt: -1.0,
		Float | FloatEmitter is heightPt: -1.0,
		Float is minWidthPt: 0.0,
		Float is minHeightPt: 0.0,
		Float is aspectRatio: 0.0,
		Int | IntEmitter is opacity: 255,
		Boolean | BoolEmitter is useTint: false,
		Int | IntEmitter is tintColor: 0,
		Boolean is fadeIn: false,
		Int | IntEmitter is revision: 0,
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Boolean is pointerTransparent: false,
		String | TextEmitter is tooltip: '',
		Function is onDraw: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _sf){},
		Function is onDrawLoading: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _sf){},
		Boolean is hasLoadingDraw: false
	){
		(
			widthPt: StitchBind:float(bag: signals(), prop: widthPt, onUpdate: local Function(Float is v){ :widthPt: v; markLayoutDirty(); invalidate(); }),
			heightPt: StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; markLayoutDirty(); invalidate(); }),
			minWidthPt: minWidthPt,
			minHeightPt: minHeightPt,
			aspectRatio: aspectRatio,
			opacity: StitchBind:int(bag: signals(), prop: opacity, onUpdate: local Function(Int is v){ :opacity: v; invalidate(); }),
			useTint: StitchBind:bool(bag: signals(), prop: useTint, onUpdate: local Function(Boolean is v){ :useTint: v; invalidate(); }),
			tintColor: StitchBind:int(bag: signals(), prop: tintColor, onUpdate: local Function(Int is v){ :tintColor: v; invalidate(); }),
			fadeIn: fadeIn,
			revision: StitchBind:int(bag: signals(), prop: revision, onUpdate: local Function(Int is v){ :revision: v; invalidate(); }),
			pointerTransparent: pointerTransparent,
			tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onDraw: onDraw,
			onDrawLoading: onDrawLoading,
			hasLoadingDraw: hasLoadingDraw
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ setVisible(next: v); markLayoutDirty(); invalidate(); });
		:enabled: StitchBind:bool(bag: signals(), prop: enabled, onUpdate: local Function(Boolean is v){ setEnabled(next: v); invalidate(); });
	}
}
