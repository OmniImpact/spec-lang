#! Package base:stitch
#! Reactive [DropTarget] extending `base:scrap:DropTarget` with [BoolEmitter] visibility binding.

Class of DropTarget is DropTarget{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', DropTarget],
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
