#! Package base:stitch
#! Reactive [Triangle] extending `base:scrap:Triangle` with [BoolEmitter] visibility binding.

Class of Triangle is Triangle{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Triangle],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Triangle] accepting static values or emitters for every property.
	merge Function is init(
		Int | IntEmitter is direction: 1,
		Float | FloatEmitter is sizePt: 0.0,
		Int | IntEmitter is color: 0,
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:int(bag: signals(), prop: direction, onUpdate: local Function(Int is v){ :direction: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: sizePt, onUpdate: local Function(Float is v){ :sizePt: v; invalidate(); }),
			StitchBind:int(bag: signals(), prop: color, onUpdate: local Function(Int is v){ :color: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
