#! Package base:stitch
#! Reactive [LinearDateSelector] extending `base:scrap:LinearDateSelector` with [BoolEmitter] visibility binding.

Class of LinearDateSelector is LinearDateSelector{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', LinearDateSelector],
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
