#! Package base:stitch
#! Reactive [MenuBar] extending `base:scrap:MenuBar` with [BoolEmitter] visibility binding.

Class of MenuBar is MenuBar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', MenuBar],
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
