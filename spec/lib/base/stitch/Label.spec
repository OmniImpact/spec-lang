#! Package base:stitch
#! Reactive [Label] extending `base:scrap:Label` with [TextEmitter] auto-binding.

Class of Label is Label{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Label],
		['base', 'fabric', TextStyle],
		['base', 'signal', TextEmitter]
	];

	## Initializes a [Label] with static [text].
	replace Function is init(
		String is text: '',
		Float is sizeMultiplier: 1.0,
		Boolean is bold: false,
		Boolean is muted: false,
		TextStyle is style: TextStyle:BODY,
		Boolean is useTextStyle: false,
		Boolean is wrap: false,
		Float is maxWidthPt: 0.0
	){
		:text: text;
		:sizeMultiplier: sizeMultiplier;
		:bold: bold;
		:muted: muted;
		:style: style;
		:useTextStyle: useTextStyle;
		:wrap: wrap;
		:maxWidthPt: maxWidthPt;
		:pointerTransparent: true;
	}

	## Initializes a [Label] whose text stays bound to [text].
	replace Function is init(
		TextEmitter is text,
		Float is sizeMultiplier: 1.0,
		Boolean is bold: false,
		Boolean is muted: false,
		TextStyle is style: TextStyle:BODY,
		Boolean is useTextStyle: false,
		Boolean is wrap: false,
		Float is maxWidthPt: 0.0
	){
		:text: text:current();
		:sizeMultiplier: sizeMultiplier;
		:bold: bold;
		:muted: muted;
		:style: style;
		:useTextStyle: useTextStyle;
		:wrap: wrap;
		:maxWidthPt: maxWidthPt;
		:pointerTransparent: true;
		text:collect(onEmit: local Function(String is next){
			:text: next;
			:invalidate();
		});
	}
}
