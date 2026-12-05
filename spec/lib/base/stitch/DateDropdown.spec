#! Package base:stitch
#! Reactive [DateDropdown] extending `base:scrap:DateDropdown` with [BoolEmitter] visibility binding.

Class of DateDropdown is DateDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', DateDropdown],
		['base', 'signal', BoolEmitter]
	];

	## Binds [visible] state to [emitter].
	Function is bindVisible(BoolEmitter is emitter){
		visible: emitter:current();
		emitter:collect(onEmit: local Function(Boolean is next){
			visible: next;
			invalidate();
		});
	}
}
