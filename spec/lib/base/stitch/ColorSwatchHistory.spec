#! Package base:stitch
#! Reactive [ColorSwatchHistory] extending `base:scrap:ColorSwatchHistory`.

Class of ColorSwatchHistory is ColorSwatchHistory{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ColorSwatchHistory],
		['base', 'signal', BoolEmitter]
	];

	## Binds [visible] to [emitter] and invalidates on updates.
	Function of ColorSwatchHistory is bindVisible(BoolEmitter is emitter){
		emitter:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
		return :;
	}
}
