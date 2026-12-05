#! Package base:stitch
#! Reactive [Triangle] extending `base:scrap:Triangle` with [BoolEmitter] visibility binding.

Class of Triangle is Triangle{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', Triangle],
		['base', 'signal', BoolEmitter]
	];

	## Initializes a static [Triangle].
	merge Function is init(
		Int is direction: 1,
		Float is sizePt: 0.0,
		Int is color: 0
	){
		(direction, sizePt, color);
	}

	## Initializes a [Triangle] whose visibility stays bound to [visible].
	replace Function is init(
		BoolEmitter is visible,
		Int is direction: 1,
		Float is sizePt: 0.0,
		Int is color: 0
	){
		:direction: direction;
		:sizePt: sizePt;
		:color: color;
		pointerTransparent: true;
		:visible: visible:current();
		visible:collect(onEmit: local Function(Boolean is next){
			:visible: next;
			invalidate();
		});
	}
}
