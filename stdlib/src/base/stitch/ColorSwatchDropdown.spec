#! Package base:stitch
#! Reactive [ColorSwatchDropdown] extending `base:scrap:ColorSwatchDropdown`.

Class of ColorSwatchDropdown is ColorSwatchDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', Color],
		['base', 'scrap', ColorSwatchDropdown],
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [ColorSwatchDropdown] accepting static values or emitters for every property.
	merge Function is init(
		Color | IntEmitter is color: Color(r: 100, g: 180, b: 255),
		Boolean | BoolEmitter is showPicker: true,
		Boolean | BoolEmitter is showHistory: true,
		Boolean | BoolEmitter is linearPicker: false,
		Boolean | BoolEmitter is compactPicker: false,
		Boolean | BoolEmitter is showAlpha: false,
		Array of Color is historyColors: Array(),
		Function is onChange: local Function(Color is _c){},
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:color(bag: signals(), prop: color, onUpdate: local Function(Color is c){ setColor(next: c); invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showPicker, onUpdate: local Function(Boolean is v){ :showPicker: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showHistory, onUpdate: local Function(Boolean is v){ :showHistory: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: linearPicker, onUpdate: local Function(Boolean is v){ :linearPicker: v; picker:linear: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: compactPicker, onUpdate: local Function(Boolean is v){ :compactPicker: v; picker:compact: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: showAlpha, onUpdate: local Function(Boolean is v){ :showAlpha: v; picker:showAlpha: v; invalidate(); }),
			historyColors,
			onChange,
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
