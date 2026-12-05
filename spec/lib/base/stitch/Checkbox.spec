#! Package base:stitch
#! Reactive [Checkbox] extending `base:scrap:Checkbox` with [BoolEmitter] binding.

Class of Checkbox is Checkbox{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Checkbox],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a static [Checkbox].
	merge Function is init(
		String is label: '',
		Boolean is checked: false,
		Boolean is enabled: true,
		Function is onChange: local Function(Boolean is next){},
		String is tooltip: ''
	){
		(label, checked, enabled, onChange, tooltip);
	}

	## Initializes a [Checkbox] whose `checked` state stays bound to [checked].
	replace Function is init(
		BoolEmitter is checked,
		String is label: '',
		Boolean is enabled: true,
		Function is onChange: local Function(Boolean is next){},
		String is tooltip: ''
	){
		:label: label;
		:checked: checked:current();
		:enabled: enabled;
		:onChange: onChange;
		:tooltip: tooltip;
		:anim:offsetX:stop(snapVal: if({ checked:current() }, { 1.0 }, { 0.0 }));
		checked:collect(onEmit: local Function(Boolean is next){
			:checked: next;
			invalidate();
		});
	}
}
