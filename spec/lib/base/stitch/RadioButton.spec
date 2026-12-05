#! Package base:stitch
#! Reactive [RadioButton] extending `base:scrap:RadioButton` with [BoolEmitter] binding.

Class of RadioButton is RadioButton{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', RadioButton],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a static [RadioButton].
	merge Function is init(
		String is label: '',
		Boolean is selected: false,
		Boolean is enabled: true,
		Function is onSelect: local Function(){},
		String is tooltip: ''
	){
		(label, selected, enabled, onSelect, tooltip);
	}

	## Initializes a [RadioButton] whose `selected` state stays bound to [selected].
	replace Function is init(
		BoolEmitter is selected,
		String is label: '',
		Boolean is enabled: true,
		Function is onSelect: local Function(){},
		String is tooltip: ''
	){
		:label: label;
		:selected: selected:current();
		:enabled: enabled;
		:onSelect: onSelect;
		:tooltip: tooltip;
		:anim:offsetX:stop(snapVal: if({ selected:current() }, { 1.0 }, { 0.0 }));
		selected:collect(onEmit: local Function(Boolean is next){
			:selected: next;
			invalidate();
		});
	}
}
