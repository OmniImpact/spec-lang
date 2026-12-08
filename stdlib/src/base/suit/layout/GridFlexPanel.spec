#! Package base:suit:layout
#! Panel descriptor for [GridFlex], [GridFlexH], and [GridFlexV] with size, flex, and min/max bounds.

Class is GridFlexPanel{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'suit', 'layout', Node]
	];

	Node is child: ();
	Float is sizePt: 0.0;
	Float is minSizePt: 40.0;
	Float is maxSizePt: 0.0;
	Boolean is flex: true;
	Boolean is visible: true;
	BoolEmitter is visibleEmitter: (initial: true);
	Boolean is hasVisibleEmitter: false;

	## Initializes a new [GridFlexPanel] instance with [child].
	replace Function is init(
		Node is child: (),
		Float is sizePt: 0.0,
		Float is minSizePt: 40.0,
		Float is maxSizePt: 0.0,
		Boolean is flex: true,
		Boolean | BoolEmitter is visible: true
	){
		:child: child;
		:sizePt: sizePt;
		:minSizePt: minSizePt;
		:maxSizePt: maxSizePt;
		:flex: flex;
		:visible: match(on: visible, when: [
			Boolean: local Function of Boolean(Boolean is b){ return b; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){
				visibleEmitter: em;
				hasVisibleEmitter: true;
				return em:current();
			}
		]);
	}
}
