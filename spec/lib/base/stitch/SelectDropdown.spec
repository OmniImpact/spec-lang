#! Package base:stitch
#! Reactive [SelectDropdown] extending `base:scrap:SelectDropdown` with [IntEmitter] binding.

Class of SelectDropdown is SelectDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', SelectDropdown],
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [SelectDropdown] accepting static values or emitters for every property.
	merge Function is init(
		Array of String is options: Array(),
		Int | IntEmitter is selectedIndex: 0,
		Boolean | BoolEmitter is compact: false,
		Function is onSelect: local Function(Int is idx){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			options,
			StitchBind:int(prop: selectedIndex, onUpdate: local Function(Int is v){ :selectedIndex: v; invalidate(); }),
			StitchBind:bool(prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			onSelect
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
