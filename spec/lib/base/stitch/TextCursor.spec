#! Package base:stitch
#! Reactive [TextCursor] extending `base:scrap:TextCursor` with [BoolEmitter] visibility binding.

Class of TextCursor is TextCursor{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TextCursor],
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
