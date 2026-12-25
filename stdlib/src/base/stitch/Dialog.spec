#! Package base:stitch
#! Reactive [Dialog] extending `base:scrap:Dialog` with [TextEmitter] title binding.

Class of Dialog is Dialog{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Dialog],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [Dialog] accepting a static or [TextEmitter]-backed [title].
	merge Function is init(
		String | TextEmitter is title: 'Dialog',
		BoolEmitter is open: (initial: false),
		Float is widthPt: 480.0,
		Float is heightPt: 180.0,
		Float is minWidthPt: 320.0,
		Float is minHeightPt: 140.0,
		Node is content: (),
		Boolean is hasContent: true,
		Function is onTick: local Function(Int is _nowMs){}
	){
		local String is initTitle: StitchBind:text(bag: signals(), prop: title, onUpdate: local Function(String is v){ :title: v; requestRedraw(); });
		(
			title: initTitle,
			open: open,
			widthPt: widthPt,
			heightPt: heightPt,
			minWidthPt: minWidthPt,
			minHeightPt: minHeightPt,
			content: content,
			hasContent: hasContent,
			onTick: onTick
		);
	}
}
