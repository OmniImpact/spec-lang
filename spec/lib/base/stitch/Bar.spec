#! Package base:stitch
#! Reactive [Bar] extending `base:scrap:Bar` with [TextEmitter] bindings.

Class of Bar is Bar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Bar],
		['base', 'signal', TextEmitter]
	];

	## Binds [leftText] to [emitter] and invalidates on updates.
	Function of Bar is bindLeftText(TextEmitter is emitter){
		:leftText: emitter:current();
		emitter:collect(onEmit: local Function(String is next){
			:leftText: next;
			invalidate();
		});
		return :;
	}

	## Binds [centerText] to [emitter] and invalidates on updates.
	Function of Bar is bindCenterText(TextEmitter is emitter){
		:centerText: emitter:current();
		emitter:collect(onEmit: local Function(String is next){
			:centerText: next;
			invalidate();
		});
		return :;
	}

	## Binds [rightText] to [emitter] and invalidates on updates.
	Function of Bar is bindRightText(TextEmitter is emitter){
		:rightText: emitter:current();
		emitter:collect(onEmit: local Function(String is next){
			:rightText: next;
			invalidate();
		});
		return :;
	}
}
