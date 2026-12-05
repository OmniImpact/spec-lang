#! Package base:stitch
#! Reactive [TabBar] extending `base:scrap:TabBar` with [IntEmitter] and [BoolEmitter] bindings.

Class of TabBar is TabBar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TabBar],
		['base', 'signal', [BoolEmitter, IntEmitter]]
	];

	## Binds [selectedIndex] to [emitter].
	Function is bindSelectedIndex(IntEmitter is emitter){
		:setSelectedIndex(idx: emitter:current());
		emitter:collect(onEmit: local Function(Int is next){
			:setSelectedIndex(idx: next);
			invalidate();
		});
	}

	## Binds [visible] state to [emitter].
	Function is bindVisible(BoolEmitter is emitter){
		visible: emitter:current();
		emitter:collect(onEmit: local Function(Boolean is next){
			visible: next;
			invalidate();
		});
	}
}
