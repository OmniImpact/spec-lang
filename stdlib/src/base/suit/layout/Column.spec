#! Package base:suit:layout
#! Vertical flex container stacking children top-to-bottom.

Class of Flex is Column{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', 'layout', [Node, Flex, Axis, Align]]
	];

	## Initializes a new [Column] instance with [children].
	replace Function is init(
		Array of Node is children: Array(),
		Float is gapPt: 0.0,
		Array of Boolean is flexFlags: Array(),
		Align is crossAlign: Align:STRETCH,
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is marginPt: 0.0
	){
		axis: Axis:VERTICAL;
		:crossAlign: crossAlign;
		:gapPt: gapPt;
		:flexFlags: Array();
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		bindMarginPt(prop: marginPt);
		local Int is i: 0;
		while { i < children:length() } {
			local Boolean is isExp: i < flexFlags:length() && flexFlags:get(index: i, default: false);
			addChildFlex(child: children:get(index: i), expand: isExp);
			i: i + 1;
		}
	}
}
