#! Package base:stitch
#! Reactive [Icon] extending `base:scrap:Icon` with [TextEmitter] SVG binding.

Class of Icon is Icon{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', Material],
		['base', 'scrap', Icon],
		['base', 'scrap', Icon as ScrapIcon],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Icon] accepting static values, [SvgAsset], or emitters for every property.
	merge Function is init(
		String | SvgAsset | TextEmitter is svg: '',
		Float | FloatEmitter is sizePt: 0.0,
		Material is tintMaterial: ScrapIcon:DEFAULT_TINT,
		Boolean | BoolEmitter is muted: false,
		Int | IntEmitter is color: 0,
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:svg(bag: signals(), prop: svg, onUpdate: local Function(String is v){ setSvg(next: v); invalidate(); }),
			StitchBind:float(bag: signals(), prop: sizePt, onUpdate: local Function(Float is v){ :sizePt: v; invalidate(); }),
			tintMaterial,
			StitchBind:bool(bag: signals(), prop: muted, onUpdate: local Function(Boolean is v){ :muted: v; invalidate(); }),
			StitchBind:int(bag: signals(), prop: color, onUpdate: local Function(Int is v){ :color: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
