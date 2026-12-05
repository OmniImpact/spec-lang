#! Package base:stitch
#! Reactive [ColorDropdown] extending `base:scrap:ColorDropdown`.

Class of ColorDropdown is ColorDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ColorDropdown],
		['base', 'signal', BoolEmitter]
	];

	## Binds [visible] to [emitter] and invalidates on updates.
	Function of ColorDropdown is bindVisible(BoolEmitter is emitter){
		emitter:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
		return :;
	}
}
