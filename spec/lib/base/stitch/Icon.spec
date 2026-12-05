#! Package base:stitch
#! Reactive [Icon] extending `base:scrap:Icon` with [TextEmitter] SVG binding.

Class of Icon is Icon{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Icon],
		['base', 'signal', TextEmitter]
	];

	## Binds [svg] to [emitter] and invalidates on updates.
	Function of Icon is bindSvg(TextEmitter is emitter){
		emitter:collect(onEmit: local Function(String is next){
			:svg: next;
			invalidate();
		});
		return :;
	}
}
