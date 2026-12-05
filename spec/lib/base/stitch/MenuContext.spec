#! Package base:stitch
#! Reactive [MenuContext] extending `base:scrap:MenuContext` with [BoolEmitter] visibility binding.

Class of MenuContext is MenuContext{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', MenuContext],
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
