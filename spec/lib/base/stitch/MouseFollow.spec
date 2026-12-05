#! Package base:stitch
#! Reactive [MouseFollow] extending `base:scrap:MouseFollow` with [BoolEmitter] visibility binding.

Class of MouseFollow is MouseFollow{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', MouseFollow],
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
