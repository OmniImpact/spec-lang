#! Package specifide:coordinator
#! Feature coordinator for lazy `Project Explorer` file-tree state and cycle-safe traversal.

## Implements [IProjectExplorerCoordinator] over [IFileTreeProvider].
Class of IProjectExplorerCoordinator is ProjectExplorerCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', IntEmitter],
		['base', 'struct', [Array, Map]],
		['base', 'wardrobe', TreeNode],
		['specifide', 'coordinator', 'interfaces', [IFileTreeProvider, IProjectExplorerCoordinator, InMemoryFileTreeProvider]]
	];

	local IFileTreeProvider is provider: InMemoryFileTreeProvider();
	local Array of TreeNode is currentRoots: Array();
	local IntEmitter is revEm: (initial: 0);

	## Initializes [ProjectExplorerCoordinator] with [provider].
	replace Function is init(IFileTreeProvider is provider: InMemoryFileTreeProvider()){
		:provider: provider;
	}

	local Function is bumpRevision(){
		revEm:emit(value: revEm:current() + 1);
	}

	## Updates the active project directory and reloads root nodes.
	Function is setActiveDir(String is dirPath){
		if { dirPath == '' } then {
			currentRoots: Array();
		} else {
			currentRoots: provider:createRootNodes(dirPath: dirPath);
		}
		bumpRevision();
	}

	replace Function of IntEmitter is revision(){ return revEm; }
	replace Function of Array of TreeNode is rootNodes(){ return currentRoots; }

	local Function is ensureLoaded(TreeNode is node){
		if { !node:expandable || node:loaded || node:id == '' } then { return; }
		node:children: provider:listChildren(dirPath: node:id);
		node:loaded: true;
	}

	replace Function is onNodeToggled(TreeNode is node){
		if { node:expanded } then {
			ensureLoaded(node: node);
		}
	}

	replace Function is expandAll(){
		local [TreeNode] is stack: [];
		local Map of Boolean is visited: Map();
		each currentRoots { (TreeNode is r) stack:push(item: r); }
		while { stack:length() > 0 } {
			local TreeNode is n: stack:pop();
			if { n:expandable && !visited:has(key: n:id) } then {
				visited:set(key: n:id, value: true);
				ensureLoaded(node: n);
				n:expanded: true;
				each n:children { (TreeNode is child) stack:push(item: child); }
			}
		}
		bumpRevision();
	}

	replace Function is collapseAll(){
		local [TreeNode] is stack: [];
		local Map of Boolean is visited: Map();
		each currentRoots { (TreeNode is r) stack:push(item: r); }
		while { stack:length() > 0 } {
			local TreeNode is n: stack:pop();
			if { n:expandable && !visited:has(key: n:id) } then {
				visited:set(key: n:id, value: true);
				n:expanded: false;
				each n:children { (TreeNode is child) stack:push(item: child); }
			}
		}
		bumpRevision();
	}
}
