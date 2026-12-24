#! Package base:stitch
#! Reactive [Slider] extending `base:scrap:Slider` with [FloatEmitter] binding.

Class of Slider is Slider{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Slider],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Slider] accepting static values or emitters for every property.
	merge Function is init(
		Float | FloatEmitter is minVal: 0.0,
		Float | FloatEmitter is maxVal: 100.0,
		Float | FloatEmitter is value: 50.0,
		Float | FloatEmitter is step: 0.0,
		Float | FloatEmitter is widthPt: 0.0,
		Function is onChange: local Function(Float is next){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			StitchBind:float(bag: signals(), prop: minVal, onUpdate: local Function(Float is v){ :minVal: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: maxVal, onUpdate: local Function(Float is v){ :maxVal: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: value, onUpdate: local Function(Float is v){ setValue(next: v); invalidate(); }),
			StitchBind:float(bag: signals(), prop: step, onUpdate: local Function(Float is v){ :step: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: widthPt, onUpdate: local Function(Float is v){ :widthPt: v; markLayoutDirty(); invalidate(); }),
			onChange
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
