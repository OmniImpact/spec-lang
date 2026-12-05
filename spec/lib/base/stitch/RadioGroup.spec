#! Package base:stitch
#! Reactive [RadioGroup] extending `base:scrap:RadioGroup` with [IntEmitter] selection binding.

Class of RadioGroup is RadioGroup{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', RadioGroup],
		['base', 'signal', IntEmitter]
	];

	## Binds [selectedIndex] to [emitter] and invalidates on updates.
	Function of RadioGroup is bindSelectedIndex(IntEmitter is emitter){
		setSelectedIndex(index: emitter:current());
		emitter:collect(onEmit: local Function(Int is next){
			setSelectedIndex(index: next);
			invalidate();
		});
		return :;
	}
}
