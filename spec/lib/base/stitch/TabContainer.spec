#! Package base:stitch
#! Reactive [TabContainer] extending `base:scrap:TabContainer` with [IntEmitter] and [BoolEmitter] bindings.

Class of TabContainer is TabContainer{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TabContainer],
		['base', 'signal', [BoolEmitter, IntEmitter]]
	];

	## Binds [selectedIndex] to [emitter].
	Function is bindSelectedIndex(IntEmitter is emitter){
		:selectTab(idx: emitter:current());
		emitter:collect(onEmit: local Function(Int is next){
			:selectTab(idx: next);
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
