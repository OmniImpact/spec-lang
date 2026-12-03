#! Package base:suit:layout
#! Vertical wrapping flow container.

Class of Flow is FlowV{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Flow, Axis]]
	];

	## Initializes a new [FlowV] instance with [children].
	replace Function is init(Array of Node is children: Array(), Float is mainGapPt: 6.0, Float is crossGapPt: 6.0){
		:axis: Axis:VERTICAL;
		:mainGapPt: mainGapPt;
		:crossGapPt: crossGapPt;
		local Int is i: 0;
		while({ i < children:length() }, {
			:addChild(child: children:get(index: i));
			i: i + 1;
		});
	}
}
