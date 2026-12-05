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
		Color is accentColor: Color(r: 0, g: 0, b: 0, a: 0),
		String | TextEmitter is tint: '',
		Boolean | BoolEmitter is accent: false,
		Boolean | BoolEmitter is closable: false,
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true,
		Function is onClose: local Function(){}
	){
		(
			StitchBind:text(prop: text, onUpdate: local Function(String is v){ :text: v; invalidate(); }),
			accentColor,
			StitchBind:text(prop: tint, onUpdate: local Function(String is v){ :tint: v; invalidate(); }),
			StitchBind:bool(prop: accent, onUpdate: local Function(Boolean is v){ :accent: v; invalidate(); }),
			StitchBind:bool(prop: closable, onUpdate: local Function(Boolean is v){ :closable: v; pointerTransparent: !v; invalidate(); }),
			StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onClose
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
