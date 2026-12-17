#! Package suitshowcase:view
#! TreeView showcase page: expandable/collapsible hierarchy with lazy-loaded nodes and keyboard navigation.

Class of SuitView is TreeViewPage{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', TreeView],
		['suitshowcase', 'coordinator', 'interfaces', ITreeCoordinator]
	];

	held Function of Node is build(ITreeCoordinator is coord){
		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'TreeView', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Hierarchical tree widget with guide lines, [+]/[-] boxes, dotted leaf lines, lazy loading, keyboard nav, and compact ScrollView scrollbars.', muted: true),
						TreeView(
							roots: coord:roots(),
							minWidthPt: 340.0,
							heightPt: 250.0,
							onSelect: coord:onSelect,
							onActivate: coord:onActivate,
							onToggle: coord:onToggle
						),
						Label(text: coord:statusText(), muted: true)
					])
				)
			)
		)
	}
}
