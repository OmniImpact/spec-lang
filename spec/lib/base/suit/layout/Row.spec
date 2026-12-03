#! Package base:suit:layout
#! Horizontal flex container arranging children left-to-right.

Class of Flex is Row{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Flex, Axis, Align]]
	];

	## Initializes a new [Row] instance with [children].
	replace Function is init(
		Array of Node is children: Array(),
		Float is gapPt: 0.0,
		Array of Boolean is flexFlags: Array(),
		Align is crossAlign: Align:CENTER
	){
		:axis: Axis:HORIZONTAL;
		:crossAlign: crossAlign;
		:gapPt: gapPt;
		:flexFlags: Array();
		local Int is i: 0;
		while({ i < children:length() }, {
			local Boolean is isExp: i < flexFlags:length() && flexFlags:get(index: i, default: false);
			:addChildFlex(child: children:get(index: i), expand: isExp);
			i: i + 1;
		});
	}
}
