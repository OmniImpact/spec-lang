#! Package base:stitch
#! Reactive [Switch] extending `base:scrap:Switch` with [BoolEmitter] binding.

Class of Switch is Switch{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Switch],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Switch] accepting static values or emitters for every property.
	merge Function is init(
		Boolean | BoolEmitter is checked: false,
		Function is onChange: local Function(Boolean is next){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			StitchBind:bool(bag: signals(), prop: checked, onUpdate: local Function(Boolean is v){ :checked: v; invalidate(); }),
			onChange
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
