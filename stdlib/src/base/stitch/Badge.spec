#! Package base:stitch
#! Reactive [Badge] extending `base:scrap:Badge` with [TextEmitter] binding.

Class of Badge is Badge{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'scrap', Badge],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Badge] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is text: '',
		Color is accentColor: (r: 0, g: 0, b: 0, a: 0),
		String | TextEmitter is tint: '',
		Boolean | BoolEmitter is accent: false,
		Boolean | BoolEmitter is closable: false,
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true,
		Function is onClose: local Function(){}
	){
		(
			StitchBind:text(bag: signals(), prop: text, onUpdate: local Function(String is v){ :text: v; invalidate(); }),
			accentColor,
			StitchBind:text(bag: signals(), prop: tint, onUpdate: local Function(String is v){ :tint: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: accent, onUpdate: local Function(Boolean is v){ :accent: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: closable, onUpdate: local Function(Boolean is v){ :closable: v; pointerTransparent: !v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onClose
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
