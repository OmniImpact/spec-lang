#! Package base:stitch
#! Reactive [ImageSvg] extending `base:scrap:ImageSvg` with [TextEmitter] SVG binding.

Class of ImageSvg is ImageSvg{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', ImageSvg],
		['base', 'signal', TextEmitter]
	];

	## Binds [svg] to [emitter] and invalidates on updates.
	Function of ImageSvg is bindSvg(TextEmitter is emitter){
		emitter:collect(onEmit: local Function(String is next){
			:svg: next;
			invalidate();
		});
		return :;
	}
}
