#! Package base:stitch
#! Reactive [TextArea] extending `base:scrap:TextArea` with [TextEmitter] binding.

Class of TextArea is TextArea{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', [TextArea, UndoHistory]],
		['base', 'signal', TextEmitter]
	];

	## Initializes a static [TextArea].
	merge Function is init(
		String is text: '',
		String is placeholder: '',
		Int is minLines: 4,
		Float is minWidthPt: 220.0,
		Float is heightPt: 84.0,
		Boolean is borderless: false,
		Boolean is borderEffect: true,
		String is tooltip: '',
		Function is onChange: local Function(String is next){}
	){
		(text, placeholder, minLines, minWidthPt, heightPt, borderless, borderEffect, tooltip, onChange);
	}

	## Initializes a [TextArea] whose text stays bound to [text].
	replace Function is init(
		TextEmitter is text,
		String is placeholder: '',
		Int is minLines: 4,
		Float is minWidthPt: 220.0,
		Float is heightPt: 84.0,
		Boolean is borderless: false,
		Boolean is borderEffect: true,
		String is tooltip: '',
		Function is onChange: local Function(String is next){}
	){
		local String is initial: text:current();
		:text: initial;
		:placeholder: placeholder;
		:minLines: minLines;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:borderless: borderless;
		:borderEffect: borderEffect;
		:tooltip: tooltip;
		:cursor: initial:length();
		:selAnchor: :cursor;
		:onChange: onChange;
		:history: UndoHistory(maxSteps: 100);
		text:collect(onEmit: local Function(String is next){
			:setText(next: next);
			invalidate();
		});
	}
}
