#! Package specifide:coordinator:interfaces
#! Outbound port providing lazy directory listings for the Project Explorer file tree.

## Outbound port for creating a project root [TreeNode] and lazily listing child entries.
Interface is IFileTreeProvider{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode]
	];

	## Returns a root [TreeNode] for [dirPath] with immediate children populated (or empty array if invalid).
	Function of Array of TreeNode is createRootNodes(String is dirPath, Boolean is showHidden: false);

	## Lists immediate child [TreeNode]s (directories first, then files) inside [dirPath].
	Function of Array of TreeNode is listChildren(String is dirPath, Boolean is showHidden: false);
}

## In-memory [IFileTreeProvider] implementation for headless tests.
Class of IFileTreeProvider is InMemoryFileTreeProvider{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['specifide', 'coordinator', 'interfaces', IFileTreeProvider]
	];

	Map of Array of TreeNode is childrenByDir: Map();

	## Seeds child [nodes] returned for [dirPath].
	Function is setChildren(String is dirPath, Array of TreeNode is nodes){
		childrenByDir:set(key: dirPath, value: nodes);
	}

	replace Function of Array of TreeNode is createRootNodes(String is dirPath, Boolean is showHidden: false){
		if { dirPath:trim() == '' } then { return Array(); }
		local TreeNode is root: (
			id: dirPath,
			label: dirPath,
			expandable: true,
			expanded: true,
			loaded: true,
			children: listChildren(dirPath: dirPath, showHidden: showHidden)
		);
		return Array([root]);
	}

	replace Function of Array of TreeNode is listChildren(String is dirPath, Boolean is showHidden: false){
		local Array of TreeNode is raw: childrenByDir:get(key: dirPath, default: Array());
		if { showHidden } then { return raw; }
		local Array of TreeNode is filtered: Array();
		times raw:length() { (Int is i)
			local TreeNode is n: raw:get(index: i);
			if { !n:label:startsWith(prefix: '.') } then {
				filtered:add(item: n);
			}
		}
		return filtered;
	}
}
