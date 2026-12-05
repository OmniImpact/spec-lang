#! Package base:stitch
#! Reactive [DecoratedTextInput] extending `base:scrap:DecoratedTextInput` with [TextEmitter] binding.

Class of DecoratedTextInput is DecoratedTextInput{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', [DecoratedTextInput, TextInput]],
		['base', 'signal', TextEmitter]
	];

	## Initializes a static [DecoratedTextInput].
	merge Function is init(
		String is text: '',
		String is placeholder: '',
		String is leftLabel: '-',
		String is rightLabel: '+',
		String is leftIconSvg: '',
		String is rightIconSvg: '',
		Function is onLeftClick: local Function(){},
		Function is onRightClick: local Function(){},
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
		Float is inputMinWidthPt: 52.0,
		String is suffix: '',
		String is tooltip: ''
	){
		(text, placeholder, leftLabel, rightLabel, leftIconSvg, rightIconSvg, onLeftClick, onRightClick, onChange, onSubmit, inputMinWidthPt, suffix, tooltip);
	}

	## Initializes a [DecoratedTextInput] whose text stays bound to [text].
	replace Function is init(
		TextEmitter is text,
		String is placeholder: '',
		String is leftLabel: '-',
		String is rightLabel: '+',
		String is leftIconSvg: '',
		String is rightIconSvg: '',
		Function is onLeftClick: local Function(){},
		Function is onRightClick: local Function(){},
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
		Float is inputMinWidthPt: 52.0,
		String is suffix: '',
		String is tooltip: ''
	){
		:tooltip: tooltip;
		:leftLabel: leftLabel;
		:rightLabel: rightLabel;
		:leftIconSvg: leftIconSvg;
		:rightIconSvg: rightIconSvg;
		:onLeftClick: onLeftClick;
		:onRightClick: onRightClick;
		:inputMinWidthPt: inputMinWidthPt;
		:input: TextInput(
			text: text:current(),
			placeholder: placeholder,
			suffix: suffix,
			borderless: true,
			minWidthPt: inputMinWidthPt,
			tooltip: tooltip,
			onChange: onChange,
			onSubmit: onSubmit,
			onUp: onRightClick,
			onDown: onLeftClick
		);
		:addChild(child: :input);
		text:collect(onEmit: local Function(String is next){
			:setText(next: next);
			invalidate();
		});
	}
}
