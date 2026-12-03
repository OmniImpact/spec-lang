#! Package base:scrap
#! Vertical sectional container (supports `segmented: true` shared-edge buttons).

Class of Section is SectionV{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Axis]],
		['base', 'scrap', Section]
	];

	## Initializes a new [SectionV] instance with [title], [children].
	replace Function is init(
		String is title: '',
		Array of Node is children: Array(),
		Array of Boolean is flexFlags: Array(),
		Float is gapPt: 0.0,
		Boolean is segmented: false,
		Boolean is draggable: false,
		Array of String is options: Array(),
		Int is selectedIndex: -1,
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){}
	){
		:initSection(
			axis: Axis:VERTICAL,
			title: title,
			children: children,
			flexFlags: flexFlags,
			gapPt: gapPt,
			segmented: segmented,
			draggable: draggable,
			options: options,
			selectedIndex: selectedIndex,
			onSelect: onSelect,
			onReorder: onReorder
		);
	}
}
