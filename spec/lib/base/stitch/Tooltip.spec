#! Package base:stitch
#! Reactive [Tooltip] extending `base:scrap:Tooltip` with [BoolEmitter] visibility binding.

Class of Tooltip is Tooltip{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Tooltip],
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
