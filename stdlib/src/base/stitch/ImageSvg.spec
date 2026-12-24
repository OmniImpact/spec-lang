#! Package base:stitch
#! Reactive [ImageSvg] extending `base:scrap:ImageSvg` with [TextEmitter] SVG binding.

Class of ImageSvg is ImageSvg{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', Material],
		['base', 'scrap', ImageSvg],
		['base', 'scrap', ImageSvg as ScrapImageSvg],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [ImageSvg] accepting static values, [SvgAsset], or emitters for every property.
	merge Function is init(
		String | SvgAsset | TextEmitter is svg: '',
		Float | FloatEmitter is widthPt: 0.0,
		Float | FloatEmitter is heightPt: 0.0,
		Material is tintMaterial: ScrapImageSvg:DEFAULT_TINT,
		Boolean | BoolEmitter is useTint: false,
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:svg(bag: signals(), prop: svg, onUpdate: local Function(String is v){ setSvg(next: v); invalidate(); }),
			StitchBind:float(bag: signals(), prop: widthPt, onUpdate: local Function(Float is v){ :widthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; invalidate(); }),
			tintMaterial,
			StitchBind:bool(bag: signals(), prop: useTint, onUpdate: local Function(Boolean is v){ :useTint: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
