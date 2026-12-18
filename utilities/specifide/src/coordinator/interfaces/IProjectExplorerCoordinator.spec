#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for the lazy `Project Explorer` file tree.

## Feature coordinator interface for the `Project Explorer` tool window.
Interface is IProjectExplorerCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', IntEmitter],
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode]
	];

	## Increments whenever the tree's root list or expansion state requires a full refresh.
	Function of IntEmitter is revision();

	## Returns the current root [TreeNode]s for the active project.
	Function of Array of TreeNode is rootNodes();

	## Lazily loads immediate children for [node] when toggled open.
	Function is onNodeToggled(TreeNode is node);

	## Lazily loads and expands all directories in the active project tree (cycle-safe).
	Function is expandAll();

	## Collapses all directories in the active project tree.
	Function is collapseAll();
}
