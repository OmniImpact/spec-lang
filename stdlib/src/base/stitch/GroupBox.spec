#! Package base:stitch
#! Reactive [GroupBox] extending `base:scrap:GroupBox` with [TextEmitter] and [BoolEmitter] bindings.

Class of GroupBox is GroupBox{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', GroupBox],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind],
		['base', 'suit', 'layout', Node]
	];

	## Initializes a reactive [GroupBox] accepting static values or emitters.
	merge Function is init(
		String | TextEmitter is title: '',
		Node is child: (),
		Float | FloatEmitter is paddingPt: 8.0,
		Float | FloatEmitter is marginPt: 0.0,
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		String | TextEmitter is tooltip: '',
		Node is titleTrailing: ()
	){
		(
			title: StitchBind:text(bag: signals(), prop: title, onUpdate: local Function(String is v){ :title: v; markLayoutDirty(); invalidate(); }),
			child: child,
			paddingPt: StitchBind:float(bag: signals(), prop: paddingPt, onUpdate: local Function(Float is v){ :paddingPt: v; markLayoutDirty(); invalidate(); }),
			titleTrailing: titleTrailing
		);
		bindMarginPt(prop: marginPt);
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
