#! Package base:stitch
#! Reactive [RadioButton] extending `base:scrap:RadioButton` with [BoolEmitter] binding.

Class of RadioButton is RadioButton{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', RadioButton],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [RadioButton] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is label: '',
		Boolean | BoolEmitter is selected: false,
		Boolean | BoolEmitter is enabled: true,
		Function is onSelect: local Function(){},
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:text(bag: signals(), prop: label, onUpdate: local Function(String is v){ :label: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: selected, onUpdate: local Function(Boolean is v){ setSelected(next: v); invalidate(); }),
			StitchBind:bool(bag: signals(), prop: enabled, onUpdate: local Function(Boolean is v){ :enabled: v; invalidate(); }),
			onSelect,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
