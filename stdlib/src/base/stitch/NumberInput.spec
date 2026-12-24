#! Package base:stitch
#! Reactive [NumberInput] extending `base:scrap:NumberInput` with [FloatEmitter] binding.

Class of NumberInput is NumberInput{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', NumberInput],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [NumberInput] accepting static values or emitters for every property.
	merge Function is init(
		Float | FloatEmitter is value: 0.0,
		Float | FloatEmitter is minVal: 0.0,
		Float | FloatEmitter is maxVal: 100.0,
		Float | FloatEmitter is step: 1.0,
		Int | IntEmitter is decimals: 0,
		String | TextEmitter is suffix: '',
		Float | FloatEmitter is minWidthPt: 110.0,
		Float | FloatEmitter is heightPt: 0.0,
		String | TextEmitter is tooltip: '',
		Function is onChange: local Function(Float is next){},
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:float(bag: signals(), prop: value, onUpdate: local Function(Float is v){ :value: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: minVal, onUpdate: local Function(Float is v){ :minVal: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: maxVal, onUpdate: local Function(Float is v){ :maxVal: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: step, onUpdate: local Function(Float is v){ :step: if({ v > 0.0 }, { v }, { 1.0 }); invalidate(); }),
			StitchBind:int(bag: signals(), prop: decimals, onUpdate: local Function(Int is v){ :decimals: if({ v < 0 }, { 0 }, { v }); invalidate(); }),
			StitchBind:text(bag: signals(), prop: suffix, onUpdate: local Function(String is v){ :suffix: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: minWidthPt, onUpdate: local Function(Float is v){ :minWidthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onChange
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
