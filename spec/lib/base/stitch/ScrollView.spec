#! Package base:stitch
#! Reactive [ScrollView] extending `base:scrap:ScrollView` with [BoolEmitter] visibility binding.

Class of ScrollView is ScrollView{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ScrollView],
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
