#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [TreeViewPage].

Interface is ITreeCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'wardrobe', TreeNode]
	];

	## Returns the reactive tree status text emitter.
	Function of TextEmitter is statusText();

	## Returns the root [TreeNode]s for the showcase tree.
	Function of Array of TreeNode is roots();

	## Handles tree node selection.
	Function is onSelect(TreeNode is node);

	## Handles tree node activation.
	Function is onActivate(TreeNode is node);

	## Handles tree node expand/collapse, lazily populating the demo subtree.
	Function is onToggle(TreeNode is node);
}
