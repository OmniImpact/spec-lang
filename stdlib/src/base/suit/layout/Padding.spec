#! Package base:suit:layout
#! Convenience wrapper applying point padding around a single child [Node].

Class of Node is Padding{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', Node]
	];

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [Padding] instance with [child].
	replace Function is init(
		Node is child: (),
		Float is all: -1.0,
		Float is top: 0.0,
		Float is right: 0.0,
		Float is bottom: 0.0,
		Float is left: 0.0,
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is marginPt: 0.0
	){
		setPaddingPt(all: all, top: top, right: right, bottom: bottom, left: left);
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		bindMarginPt(prop: marginPt);
		addChild(child: child);
	}
}
