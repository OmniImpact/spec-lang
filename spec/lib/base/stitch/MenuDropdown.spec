#! Package base:stitch
#! Reactive [MenuDropdown] extending `base:scrap:MenuDropdown` with [IntEmitter] selection binding.

Class of MenuDropdown is MenuDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', MenuDropdown],
		['base', 'signal', BoolEmitter]
	];

	## Binds [visible] to [emitter] and invalidates on updates.
	Function of MenuDropdown is bindVisible(BoolEmitter is emitter){
		emitter:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
		return :;
	}
}
