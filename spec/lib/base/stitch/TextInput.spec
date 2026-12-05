#! Package base:stitch
#! Reactive [TextInput] extending `base:scrap:TextInput` with [TextEmitter] binding.

Class of TextInput is TextInput{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', [TextInput, UndoHistory]],
		['base', 'signal', TextEmitter]
	];

	## Initializes a static [TextInput].
	merge Function is init(
		String is text: '',
		String is placeholder: '',
		String is suffix: '',
		Boolean is clearable: false,
		Boolean is borderless: false,
		Boolean is borderEffect: true,
		Boolean is submitOnBlur: false,
		Boolean is enabled: true,
		Float is minWidthPt: 0.0,
		Float is heightPt: 0.0,
		String is tooltip: '',
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
		Function is onUp: local Function(){},
		Function is onDown: local Function(){}
	){
		(text, placeholder, suffix, clearable, borderless, borderEffect, submitOnBlur, enabled, minWidthPt, heightPt, tooltip, onChange, onSubmit, onUp, onDown);
	}

	## Initializes a [TextInput] whose text stays bound to [text].
	replace Function is init(
		TextEmitter is text,
		String is placeholder: '',
		String is suffix: '',
		Boolean is clearable: false,
		Boolean is borderless: false,
		Boolean is borderEffect: true,
		Boolean is submitOnBlur: false,
		Boolean is enabled: true,
		Float is minWidthPt: 0.0,
		Float is heightPt: 0.0,
		String is tooltip: '',
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
		Function is onUp: local Function(){},
		Function is onDown: local Function(){}
	){
		local String is initial: text:current();
		:text: initial;
		:placeholder: placeholder;
		:suffix: suffix;
		:clearable: clearable;
		:borderless: borderless;
		:borderEffect: borderEffect;
		:submitOnBlur: submitOnBlur;
		:enabled: enabled;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:tooltip: tooltip;
		:cursor: initial:length();
		:selAnchor: :cursor;
		:onChange: onChange;
		:onSubmit: onSubmit;
		:onUp: onUp;
		:onDown: onDown;
		:history: UndoHistory(maxSteps: 40);
		text:collect(onEmit: local Function(String is next){
			:setText(next: next);
			invalidate();
		});
	}
}
