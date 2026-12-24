#! Package base:stitch
#! Reactive [TextArea] extending `base:scrap:TextArea` with [TextEmitter] binding.

Class of TextArea is TextArea{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', TextArea],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [TextArea] accepting static values or emitters for every property.
	merge Function is init(
		String | TextEmitter is text: '',
		String | TextEmitter is placeholder: '',
		Int | IntEmitter is minLines: 4,
		Float | FloatEmitter is minWidthPt: 220.0,
		Float | FloatEmitter is heightPt: 84.0,
		Boolean | BoolEmitter is borderless: false,
		Boolean | BoolEmitter is borderEffect: true,
		String | TextEmitter is tooltip: '',
		Function is onChange: local Function(String is next){},
		Boolean | BoolEmitter is visible: true
	){
		(
			StitchBind:text(bag: signals(), prop: text, onUpdate: local Function(String is v){ setText(next: v); invalidate(); }),
			StitchBind:text(bag: signals(), prop: placeholder, onUpdate: local Function(String is v){ :placeholder: v; invalidate(); }),
			StitchBind:int(bag: signals(), prop: minLines, onUpdate: local Function(Int is v){ :minLines: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: minWidthPt, onUpdate: local Function(Float is v){ :minWidthPt: v; invalidate(); }),
			StitchBind:float(bag: signals(), prop: heightPt, onUpdate: local Function(Float is v){ :heightPt: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: borderless, onUpdate: local Function(Boolean is v){ :borderless: v; invalidate(); }),
			StitchBind:bool(bag: signals(), prop: borderEffect, onUpdate: local Function(Boolean is v){ :borderEffect: v; invalidate(); }),
			StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); }),
			onChange
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ :visible: v; invalidate(); });
	}
}
