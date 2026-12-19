#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface for the lazy `Project Explorer` file tree.

## Feature coordinator interface for the `Project Explorer` tool window.
Interface is IProjectExplorerCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode]
	];

	## Increments whenever the tree's root list or expansion state requires a full refresh.
	Function of IntEmitter is revision();

	## Returns whether the inline filter box is visible.
	Function of BoolEmitter is filterOpen();

	## Returns the current filter query string.
	Function of TextEmitter is filterText();

	## Returns whether hidden dot-entries (excluding `.git`) are shown.
	Function of BoolEmitter is showHidden();

	## Returns the current root [TreeNode]s for the active project (filtered when active).
	Function of Array of TreeNode is rootNodes();

	## Lazily loads immediate children for [node] when toggled open.
	Function is onNodeToggled(TreeNode is node);

	## Opens the file represented by [node] (ignores directories).
	Function is onFileActivated(TreeNode is node);

	## Toggles visibility of the filter input box (clears query when hiding).
	Function is toggleFilter();

	## Updates the filter query and rebuilds filtered roots across the whole project.
	Function is setFilterText(String is query);

	## Toggles display of hidden dot-files and reloads while preserving expanded nodes.
	Function is toggleShowHidden();

	## Lazily loads and expands all directories in the active project tree (cycle-safe).
	Function is expandAll();

	## Collapses all directories in the active project tree.
	Function is collapseAll();
}
