#! Package base:suit:layout
#! Vertical resizable split-grid container.

Class of GridFlex is GridFlexV{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [GridFlex, GridFlexPanel, Axis]]
	];

	## Initializes a new [GridFlexV] instance with [panels].
	replace Function is init(
		Array of GridFlexPanel is panels: Array(),
		Float is spacingPt: 4.0,
		Boolean is movable: true
	){
		:axis: Axis:VERTICAL;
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
