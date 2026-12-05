#! Package base:stitch
#! Reactive [RadioGroup] extending `base:scrap:RadioGroup` with [IntEmitter] selection binding.

Class of RadioGroup is RadioGroup{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Axis],
		['base', 'scrap', RadioGroup],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [RadioGroup] accepting static values or emitters for every property.
	merge Function is init(
		Array of String is options: Array(),
		Int | IntEmitter is selectedIndex: 0,
		Axis | EnumEmitter of Axis is axis: Axis:VERTICAL,
		Float | FloatEmitter is gapPt: 0.0,
		Function is onSelect: local Function(Int is idx){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			options,
			StitchBind:int(prop: selectedIndex, onUpdate: local Function(Int is v){ setSelectedIndex(index: v); invalidate(); }),
			StitchBind:axis(prop: axis, onUpdate: local Function(Axis is v){ :axis: v; invalidate(); }),
			StitchBind:float(prop: gapPt, onUpdate: local Function(Float is v){ :gapPt: v; invalidate(); }),
			onSelect
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
