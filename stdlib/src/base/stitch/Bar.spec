#! Package base:stitch
#! Reactive [Bar] extending `base:scrap:Bar` with [TextEmitter] bindings.

Class of Bar is Bar{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Bar],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Bar] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is leftText: '',
		String | TextEmitter is centerText: '',
		String | TextEmitter is rightText: '',
		Array of Node is leftWidgets: Array(),
		Array of Node is centerWidgets: Array(),
		Array of Node is rightWidgets: Array(),
		Boolean | BoolEmitter is drawTopBorder: false,
		Boolean | BoolEmitter is drawBottomBorder: true,
		Boolean | BoolEmitter is compact: true,
		Boolean | BoolEmitter is rightInteractive: false,
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: '',
		Function is onRightClick: local Function(Int is _x, Int is _y){}
	){
		(
			StitchBind:text(bag: signals(), prop: leftText, onUpdate: local Function(String is v){ :leftText: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: centerText, onUpdate: local Function(String is v){ :centerText: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: rightText, onUpdate: local Function(String is v){ :rightText: v; invalidate(); }),
			leftWidgets,
			centerWidgets,
			rightWidgets,
			StitchBind:bool(bag: signals(), prop: drawTopBorder, onUpdate: local Function(Boolean is v){ :drawTopBorder: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: drawBottomBorder, onUpdate: local Function(Boolean is v){ :drawBottomBorder: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: rightInteractive, onUpdate: local Function(Boolean is v){ :rightInteractive: v; invalidate(); }),
			onRightClick
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
