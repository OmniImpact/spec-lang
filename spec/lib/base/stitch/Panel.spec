#! Package base:stitch
#! Reactive [Panel] extending `base:scrap:Panel` with [BoolEmitter] visibility binding.

Class of Panel is Panel{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Panel],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a static [Panel] with [child].
	replace Function is init(
		Node is child: Node(),
		Float is widthPt: 0.0,
		Float is heightPt: 0.0,
		Float is paddingPt: 8.0
	){
		:widthPt: widthPt;
		:heightPt: heightPt;
		setPaddingPt(all: paddingPt);
		addChild(child: child);
	}

	## Initializes a [Panel] whose visibility stays bound to [visible].
	replace Function is init(
		BoolEmitter is visible,
		Node is child: Node(),
		Float is widthPt: 0.0,
		Float is heightPt: 0.0,
		Float is paddingPt: 8.0
	){
		:widthPt: widthPt;
		:heightPt: heightPt;
		setPaddingPt(all: paddingPt);
		addChild(child: child);
		:visible: visible:current();
		visible:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
	}
}
