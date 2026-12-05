#! Package base:stitch
#! Reactive [DropdownBase] extending `base:scrap:DropdownBase` with [BoolEmitter] visibility binding.

Class of DropdownBase is DropdownBase{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', DropdownBase],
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
