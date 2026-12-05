#! Package base:stitch
#! Reactive [ColorSelector] extending `base:scrap:ColorSelector`.

Class of ColorSelector is ColorSelector{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ColorSelector],
		['base', 'signal', BoolEmitter]
	];

	## Binds [visible] to [emitter] and invalidates on updates.
	Function of ColorSelector is bindVisible(BoolEmitter is emitter){
		emitter:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
		return :;
	}
}
