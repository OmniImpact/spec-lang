#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the TreeView gallery page state and lazy subtree loading.

Class of ITreeCoordinator is TreeCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'wardrobe', TreeNode],
		['suitshowcase', 'coordinator', 'interfaces', ITreeCoordinator]
	];

	Function is onRedraw: local Function(){};

	local TextEmitter is statusEm: (initial: 'Click to select, double-click or press Enter to activate, or click arrows to expand.');
	local Array of TreeNode is treeRoots: Array([
		TreeNode(
			id: 'pkg:suit',
			label: 'base:suit',
			expanded: true,
			loaded: true,
			children: Array([
				TreeNode(id: 'pkg:suit:layout', label: 'layout', expanded: true, loaded: true, children: Array([
					TreeNode(id: 'node', label: 'Node.spec'),
					TreeNode(id: 'col', label: 'Column.spec'),
					TreeNode(id: 'row', label: 'Row.spec')
				])),
				TreeNode(id: 'pkg:suit:widget', label: 'widget', expanded: false, loaded: true, children: Array([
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

	replace Function of TextEmitter is statusText(){ return statusEm; }
	replace Function of Array of TreeNode is roots(){ return treeRoots; }

	replace Function is onSelect(TreeNode is node){
		statusEm:emit(value: "Selected: {{node:label}} ({{node:id}})");
	}

	replace Function is onActivate(TreeNode is node){
		statusEm:emit(value: "Activated: {{node:label}}");
	}

	replace Function is onToggle(TreeNode is node){
		if { node:id == 'lazy' && node:expanded && !node:loaded } then {
			node:loaded: true;
			node:children: Array([
				TreeNode(id: 'lazy:1', label: 'Dynamically Loaded Item A'),
				TreeNode(id: 'lazy:2', label: 'Dynamically Loaded Item B'),
				TreeNode(id: 'lazy:3', label: 'Dynamically Loaded Item C')
			]);
		}
		onRedraw();
	}
}
