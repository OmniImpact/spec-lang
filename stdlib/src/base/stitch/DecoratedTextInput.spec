#! Package base:stitch
#! Reactive [DecoratedTextInput] extending `base:scrap:DecoratedTextInput` with [TextEmitter] binding.

Class of DecoratedTextInput is DecoratedTextInput{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', DecoratedTextInput],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [DecoratedTextInput] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is text: '',
		String | TextEmitter is placeholder: '',
		String | TextEmitter is leftLabel: '-',
		String | TextEmitter is rightLabel: '+',
		String | TextEmitter is leftIconSvg: '',
		String | TextEmitter is rightIconSvg: '',
		Function is onLeftClick: local Function(){},
		Function is onRightClick: local Function(){},
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
		Float | FloatEmitter is inputMinWidthPt: 52.0,
		String | TextEmitter is suffix: '',
		String | TextEmitter is tooltip: '',
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:text(bag: signals(), prop: text, onUpdate: local Function(String is v){ setText(next: v); invalidate(); }),
			StitchBind:text(bag: signals(), prop: placeholder, onUpdate: local Function(String is v){ input:placeholder: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: leftLabel, onUpdate: local Function(String is v){ :leftLabel: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: rightLabel, onUpdate: local Function(String is v){ :rightLabel: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: leftIconSvg, onUpdate: local Function(String is v){ :leftIconSvg: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: rightIconSvg, onUpdate: local Function(String is v){ :rightIconSvg: v; invalidate(); }),
			onLeftClick,
			onRightClick,
			onChange,
			onSubmit,
			StitchBind:float(bag: signals(), prop: inputMinWidthPt, onUpdate: local Function(Float is v){ :inputMinWidthPt: v; input:minWidthPt: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: suffix, onUpdate: local Function(String is v){ input:suffix: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; input:tooltip: v; invalidate(); })
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
