#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [FileTreeViewPage].

Interface is IFileTreeCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter]
	];

	## Returns the reactive file-tree status text emitter.
	Function of TextEmitter is statusText();

	## Returns the dirty file paths list for the Mark Dirty demo action.
	Function of Array of String is sampleDirtyPaths();

	## Handles file or directory selection in the tree.
	Function is onSelectFile(String is path, Boolean is isDir);

	## Handles file activation (double-click / Enter) in the tree.
	Function is onOpenFile(String is path);

	## Updates status when root changes to [dirPath].
	Function is onRootChanged(String is dirPath);

	## Updates status when dirty paths are marked.
	Function is onMarkedDirty();

	## Updates status when open nodes are refreshed.
	Function is onRefreshed();

	## Updates status and requests redraw when show-hidden toggles.
	Function is onShowHiddenChanged();
}
