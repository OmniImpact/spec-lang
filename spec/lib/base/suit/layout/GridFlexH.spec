#! Package base:suit:layout
#! Horizontal resizable split-grid container.

Class of GridFlex is GridFlexH{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [GridFlex, GridFlexPanel, Axis]]
	];

	## Initializes a new [GridFlexH] instance with [panels].
	replace Function is init(
		Array of GridFlexPanel is panels: Array(),
		Float is spacingPt: 4.0,
		Boolean is movable: true
	){
		:axis: Axis:HORIZONTAL;
		:spacingPt: spacingPt;
		:movable: movable;
		:panels: Array();
		local Int is i: 0;
		while({ i < panels:length() }, {
			:addPanel(panel: panels:get(index: i));
			i: i + 1;
		});
	}
}
