#! Package base:stitch
#! Reactive [TimeDropdown] extending `base:scrap:TimeDropdown` with [BoolEmitter] visibility binding.

Class of TimeDropdown is TimeDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TimeDropdown],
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
