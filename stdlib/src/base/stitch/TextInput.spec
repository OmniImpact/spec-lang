#! Package base:stitch
#! Reactive [TextInput] extending `base:scrap:TextInput` with [TextEmitter] binding.

Class of TextInput is TextInput{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TextInput],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [TextInput] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is text: '',
		String | TextEmitter is placeholder: '',
		String | TextEmitter is suffix: '',
		Boolean | BoolEmitter is clearable: false,
		Boolean | BoolEmitter is borderless: false,
		Boolean | BoolEmitter is borderEffect: true,
		Boolean | BoolEmitter is submitOnBlur: false,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is minWidthPt: 0.0,
		Float | FloatEmitter is maxWidthPt: 0.0,
		Float | FloatEmitter is heightPt: 0.0,
		String | TextEmitter is tooltip: '',
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
		Function is onUp: local Function(){},
		Function is onDown: local Function(){},
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is focused: false
	){
		(
			StitchBind:text(bag: signals(), prop: text, onUpdate: local Function(String is v){ setText(next: v); invalidate(); }),
			StitchBind:text(bag: signals(), prop: placeholder, onUpdate: local Function(String is v){ :placeholder: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: suffix, onUpdate: local Function(String is v){ :suffix: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: clearable, onUpdate: local Function(Boolean is v){ :clearable: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: borderless, onUpdate: local Function(Boolean is v){ :borderless: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: borderEffect, onUpdate: local Function(Boolean is v){ :borderEffect: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: submitOnBlur, onUpdate: local Function(Boolean is v){ :submitOnBlur: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: enabled, onUpdate: local Function(Boolean is v){ :enabled: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: minWidthPt, onUpdate: local Function(Float is v){ :minWidthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: maxWidthPt, onUpdate: local Function(Float is v){ :maxWidthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onChange,
			onSubmit,
			onUp,
			onDown
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
		setFocused(next: StitchBind:bool(bag: signals(), prop: focused, onUpdate: local Function(Boolean is v){ setFocused(next: v); invalidate(); }));
	}
}
