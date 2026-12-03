#! Package base:suit:layout
#! Convenience wrapper applying point padding around a single child [Node].

Class of Node is Padding{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node]
	];

	## Initializes a new [Padding] instance with [child].
	replace Function is init(
		Node is child: Node(),
		Float is all: -1.0,
		Float is top: 0.0,
		Float is right: 0.0,
		Float is bottom: 0.0,
		Float is left: 0.0
	){
		:setPaddingPt(all: all, top: top, right: right, bottom: bottom, left: left);
		:addChild(child: child);
	}
}
