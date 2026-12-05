#! Package base:stitch
#! Reactive [Badge] extending `base:scrap:Badge` with [TextEmitter] binding.

Class of Badge is Badge{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'scrap', Badge],
		['base', 'signal', TextEmitter]
	];

	## Initializes a static [Badge].
	merge Function is init(
		String is text: '',
		Color is accentColor: Color(r: 0, g: 0, b: 0, a: 0),
		String is tint: '',
		Boolean is accent: false,
		Boolean is closable: false,
		String is tooltip: '',
		Function is onClose: local Function(){}
	){
		(text, accentColor, tint, accent, closable, tooltip, onClose);
	}

	## Initializes a [Badge] whose text stays bound to [text].
	replace Function is init(
		TextEmitter is text,
		Color is accentColor: Color(r: 0, g: 0, b: 0, a: 0),
		String is tint: '',
		Boolean is accent: false,
		Boolean is closable: false,
		String is tooltip: '',
		Function is onClose: local Function(){}
	){
		:text: text:current();
		:accentColor: accentColor;
		:tint: tint;
		:accent: accent;
		:closable: closable;
		:tooltip: tooltip;
		:onClose: onClose;
		pointerTransparent: !closable;
		text:collect(onEmit: local Function(String is next){
			:text: next;
			invalidate();
		});
	}
}
