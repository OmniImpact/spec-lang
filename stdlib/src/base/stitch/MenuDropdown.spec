#! Package base:stitch
#! Reactive [MenuDropdown] extending `base:scrap:MenuDropdown` with [IntEmitter] selection binding.

Class of MenuDropdown is MenuDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', MenuDropdown],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [MenuDropdown] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is title: 'Menu',
		Array of String is items: Array(),
		Function is onSelect: local Function(Int is idx){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			StitchBind:text(bag: signals(), prop: title, onUpdate: local Function(String is v){ :title: v; invalidate(); }),
			items,
			onSelect
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
