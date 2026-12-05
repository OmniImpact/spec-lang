#! Package base:stitch
#! Reactive [TimeSelector] extending `base:scrap:TimeSelector` with [BoolEmitter] visibility binding.

Class of TimeSelector is TimeSelector{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TimeSelector],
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
