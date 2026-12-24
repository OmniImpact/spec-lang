#! Package base:stitch
#! Reactive [Panel] extending `base:scrap:Panel` with [BoolEmitter] visibility binding.

Class of Panel is Panel{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Panel],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Panel] accepting static values or emitters for every property.
	merge Function is init(
		Node is child: (),
		Float | FloatEmitter is widthPt: 0.0,
		Float | FloatEmitter is heightPt: 0.0,
		Float | FloatEmitter is paddingPt: 8.0,
		Float | FloatEmitter is marginPt: 0.0,
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		String | TextEmitter is tooltip: ''
	){
		(
			child,
			StitchBind:float(bag: signals(), prop: widthPt, onUpdate: local Function(Float is v){ :widthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: paddingPt, onUpdate: local Function(Float is v){ setPaddingPt(all: v); invalidate(); })
		);
		bindMarginPt(prop: marginPt);
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
