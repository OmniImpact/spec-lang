#! Package base:stitch
#! Reactive [SectionH] extending `base:scrap:SectionH` with [TextEmitter] and [IntEmitter] bindings.

Class of SectionH is SectionH{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'scrap', SectionH],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [SectionH] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is title: '',
		Array of Node is children: Array(),
		Array of Boolean is flexFlags: Array(),
		Float | FloatEmitter is gapPt: 0.0,
		Boolean | BoolEmitter is segmented: false,
		Boolean | BoolEmitter is draggable: false,
		Array of String is options: Array(),
		Int | IntEmitter is selectedIndex: -1,
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){},
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:text(bag: signals(), prop: title, onUpdate: local Function(String is v){ :title: v; invalidate(); }),
			children,
			flexFlags,
			StitchBind:float(bag: signals(), prop: gapPt, onUpdate: local Function(Float is v){ :gapPt: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: segmented, onUpdate: local Function(Boolean is v){ :segmented: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: draggable, onUpdate: local Function(Boolean is v){ :draggable: v; invalidate(); }),
			options,
			StitchBind:int(bag: signals(), prop: selectedIndex, onUpdate: local Function(Int is v){ setSelectedIndex(index: v); invalidate(); }),
			onSelect,
			onReorder
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
