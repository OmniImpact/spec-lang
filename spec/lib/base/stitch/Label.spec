#! Package base:stitch
#! Reactive [Label] extending `base:scrap:Label` with [TextEmitter] auto-binding.

Class of Label is Label{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', TextStyle],
		['base', 'scrap', Label],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Label] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is text: '',
		Float | FloatEmitter is sizeMultiplier: 1.0,
		Boolean | BoolEmitter is bold: false,
		Boolean | BoolEmitter is muted: false,
		TextStyle | EnumEmitter of TextStyle is style: TextStyle:BODY,
		Boolean | BoolEmitter is useTextStyle: false,
		Boolean | BoolEmitter is wrap: false,
		Float | FloatEmitter is maxWidthPt: 0.0,
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			StitchBind:text(prop: text, onUpdate: local Function(String is v){ :setText(next: v); invalidate(); }),
			StitchBind:float(prop: sizeMultiplier, onUpdate: local Function(Float is v){ :sizeMultiplier: v; invalidate(); }),
			StitchBind:bool(prop: bold, onUpdate: local Function(Boolean is v){ :bold: v; invalidate(); }),
			StitchBind:bool(prop: muted, onUpdate: local Function(Boolean is v){ :muted: v; invalidate(); }),
			StitchBind:textStyle(prop: style, onUpdate: local Function(TextStyle is v){ :style: v; invalidate(); }),
			StitchBind:bool(prop: useTextStyle, onUpdate: local Function(Boolean is v){ :useTextStyle: v; invalidate(); }),
			StitchBind:bool(prop: wrap, onUpdate: local Function(Boolean is v){ :wrap: v; invalidate(); }),
			StitchBind:float(prop: maxWidthPt, onUpdate: local Function(Float is v){ :maxWidthPt: v; invalidate(); })
		);
		:visible: StitchBind:bool(prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		:tooltip: StitchBind:text(prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
	}
}
