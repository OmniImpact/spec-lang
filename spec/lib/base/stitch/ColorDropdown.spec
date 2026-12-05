#! Package base:stitch
#! Reactive [ColorDropdown] extending `base:scrap:ColorDropdown`.

Class of ColorDropdown is ColorDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'scrap', ColorDropdown],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [ColorDropdown] accepting static values or emitters for every property.
	merge Function is init(
		Color is color: Color(r: 95, g: 118, b: 141, a: 255),
		Function is onChange: local Function(Color is next){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(color, onChange);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
