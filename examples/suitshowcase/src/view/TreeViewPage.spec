#! Package suitshowcase:view
#! TreeView showcase page: expandable/collapsible hierarchy with lazy-loaded nodes and keyboard navigation.

Class is TreeViewPage{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Column, Padding]],
		['base', 'scrap', [Label, ScrollView]],
		['base', 'wardrobe', [TreeNode, TreeView]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local Label is statusLbl: Label(text: 'Click to select, double-click or press Enter to activate, or click arrows to expand.', muted: true);

		local Array of TreeNode is roots: Array([
			TreeNode(
				id: 'pkg:suit2',
				label: 'base:suit',
				expanded: true,
				loaded: true,
				children: Array([
					TreeNode(id: 'pkg:suit2:layout', label: 'layout', expanded: true, loaded: true, children: Array([
						TreeNode(id: 'node', label: 'Node.spec'),
						TreeNode(id: 'col', label: 'Column.spec'),
						TreeNode(id: 'row', label: 'Row.spec')
					])),
					TreeNode(id: 'pkg:suit2:widget', label: 'widget', expanded: false, loaded: true, children: Array([
						TreeNode(id: 'btn', label: 'Button.spec'),
						TreeNode(id: 'lbl', label: 'Label.spec'),
						TreeNode(id: 'sv', label: 'ScrollView.spec'),
						TreeNode(id: 'ds', label: 'DateSelector.spec'),
						TreeNode(id: 'ts', label: 'TimeSelector.spec')
					]))
				])
			),
			TreeNode(
				id: 'pkg:wardrobe',
				label: 'base:wardrobe',
				expanded: true,
				loaded: true,
				children: Array([
					TreeNode(id: 'toast', label: 'Toast.spec'),
					TreeNode(id: 'pop', label: 'Popover.spec'),
					TreeNode(id: 'lv', label: 'ListView.spec'),
					TreeNode(id: 'tv', label: 'TableView.spec'),
					TreeNode(id: 'trv', label: 'TreeView.spec'),
					TreeNode(id: 'lazy', label: 'Lazy Loaded Subtree (expand me)', expandable: true, expanded: false, loaded: false)
				])
			)
		]);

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
							roots: roots,
							minWidthPt: 340.0,
							heightPt: 250.0,
							onSelect: local Function(TreeNode is n){
								statusLbl:setText(next: 'Selected: ' . n:label . ' (' . n:id . ')');
								vm:requestRedraw();
							},
							onActivate: local Function(TreeNode is n){
								statusLbl:setText(next: 'Activated: ' . n:label);
								vm:requestRedraw();
							},
							onToggle: local Function(TreeNode is n){
								Conditional:if({ n:id == 'lazy' && n:expanded && !n:loaded }, {
									n:loaded: true;
									n:children: Array([
										TreeNode(id: 'lazy:1', label: 'Dynamically Loaded Item A'),
										TreeNode(id: 'lazy:2', label: 'Dynamically Loaded Item B'),
										TreeNode(id: 'lazy:3', label: 'Dynamically Loaded Item C')
									]);
								});
								vm:requestRedraw();
							}
						),
						statusLbl
					])
				)
			)
		)
	}
}
