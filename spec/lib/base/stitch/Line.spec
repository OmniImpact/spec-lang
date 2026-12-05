#! Package base:stitch
#! Reactive [Line] extending `base:scrap:Line` with [BoolEmitter] visibility binding.

Class of Line is Line{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', StrokeStyle],
		['base', 'scrap', Line],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Line] accepting static values or emitters for every property.
	merge Function is init(
		Int | IntEmitter is orientation: 0,
		Float | FloatEmitter is lengthPt: 0.0,
		Float | FloatEmitter is thicknessPt: 0.0,
		Int | IntEmitter is color: 0,
		Int | IntEmitter is secondaryColor: 0,
		StrokeStyle | EnumEmitter of StrokeStyle is style: StrokeStyle:SINGLE,
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:int(prop: orientation, onUpdate: local Function(Int is v){ :orientation: v; invalidate(); }),
			StitchBind:float(prop: lengthPt, onUpdate: local Function(Float is v){ :lengthPt: v; invalidate(); }),
			StitchBind:float(prop: thicknessPt, onUpdate: local Function(Float is v){ :thicknessPt: v; invalidate(); }),
			StitchBind:int(prop: color, onUpdate: local Function(Int is v){ :color: v; invalidate(); }),
			StitchBind:int(prop: secondaryColor, onUpdate: local Function(Int is v){ :secondaryColor: v; invalidate(); }),
			StitchBind:strokeStyle(prop: style, onUpdate: local Function(StrokeStyle is v){ :style: v; invalidate(); })
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
