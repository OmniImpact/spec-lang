#! Package base:stitch
#! Reactive [ColorSwatchDropdown] extending `base:scrap:ColorSwatchDropdown`.

Class of ColorSwatchDropdown is ColorSwatchDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ColorSwatchDropdown],
		['base', 'signal', BoolEmitter]
	];

	## Binds [visible] to [emitter] and invalidates on updates.
	Function of ColorSwatchDropdown is bindVisible(BoolEmitter is emitter){
		emitter:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
		return :;
	}
}
