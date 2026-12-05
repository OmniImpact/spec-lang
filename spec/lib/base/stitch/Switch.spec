#! Package base:stitch
#! Reactive [Switch] extending `base:scrap:Switch` with [BoolEmitter] binding.

Class of Switch is Switch{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Switch],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a static [Switch].
	merge Function is init(
		Boolean is checked: false,
		Function is onChange: local Function(Boolean is next){}
	){
		(checked, onChange);
	}

	## Initializes a [Switch] whose `checked` state stays bound to [checked].
	replace Function is init(
		BoolEmitter is checked,
		Function is onChange: local Function(Boolean is next){}
	){
		:checked: checked:current();
		:onChange: onChange;
		:anim:offsetX:stop(snapVal: if({ checked:current() }, { 1.0 }, { 0.0 }));
		checked:collect(onEmit: local Function(Boolean is next){
			:checked: next;
			invalidate();
		});
	}
}
