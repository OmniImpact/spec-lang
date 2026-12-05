#! Package base:stitch
#! Reactive [ColorSelector] extending `base:scrap:ColorSelector`.

Class of ColorSelector is ColorSelector{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'scrap', ColorSelector],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [ColorSelector] accepting static values or emitters for every property.
	merge Function is init(
		Color is color: Color(r: 100, g: 180, b: 255),
		Color is currentColor: Color(r: 100, g: 180, b: 255),
		Boolean | BoolEmitter is hasCurrent: false,
		Boolean | BoolEmitter is linear: false,
		Boolean | BoolEmitter is compact: false,
		Boolean | BoolEmitter is showAlpha: false,
		Function is onChange: local Function(Color is _c){},
		Function is onCommit: local Function(Color is _c){},
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			color,
			currentColor,
			StitchBind:bool(prop: hasCurrent, onUpdate: local Function(Boolean is v){ :hasCurrent: v; invalidate(); }),
			StitchBind:bool(prop: linear, onUpdate: local Function(Boolean is v){ :linear: v; invalidate(); }),
			StitchBind:bool(prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			StitchBind:bool(prop: showAlpha, onUpdate: local Function(Boolean is v){ :showAlpha: v; invalidate(); }),
			onChange,
			onCommit,
			StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
