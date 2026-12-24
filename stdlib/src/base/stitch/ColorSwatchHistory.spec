#! Package base:stitch
#! Reactive [ColorSwatchHistory] extending `base:scrap:ColorSwatchHistory`.

Class of ColorSwatchHistory is ColorSwatchHistory{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', Color],
		['base', 'scrap', ColorSwatchHistory],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [ColorSwatchHistory] accepting static values or emitters for every property.
	merge Function is init(
		Array of Color is colors: Array(),
		Int | IntEmitter is maxColors: 10,
		Float | FloatEmitter is swatchSizePt: 18.0,
		Boolean | BoolEmitter is compact: false,
		Boolean | BoolEmitter is showEmptySlots: false,
		Function is onSelect: local Function(Color is _c){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			colors,
			StitchBind:int(bag: signals(), prop: maxColors, onUpdate: local Function(Int is v){ :maxColors: if({ v > 0 }, { v }, { 10 }); invalidate(); }),
			StitchBind:float(bag: signals(), prop: swatchSizePt, onUpdate: local Function(Float is v){ :swatchSizePt: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showEmptySlots, onUpdate: local Function(Boolean is v){ :showEmptySlots: v; invalidate(); }),
			onSelect
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
