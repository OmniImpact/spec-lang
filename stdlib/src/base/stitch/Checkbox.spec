#! Package base:stitch
#! Reactive [Checkbox] extending `base:scrap:Checkbox` with [BoolEmitter] binding.

Class of Checkbox is Checkbox{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Checkbox],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Checkbox] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is label: '',
		Boolean | BoolEmitter is checked: false,
		Boolean | BoolEmitter is enabled: true,
		Function is onChange: local Function(Boolean is next){},
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:text(bag: signals(), prop: label, onUpdate: local Function(String is v){ :label: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: checked, onUpdate: local Function(Boolean is v){ setChecked(next: v); invalidate(); }),
			StitchBind:bool(bag: signals(), prop: enabled, onUpdate: local Function(Boolean is v){ :enabled: v; invalidate(); }),
			onChange,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
