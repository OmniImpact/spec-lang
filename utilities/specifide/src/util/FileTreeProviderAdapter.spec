#! Package specifide:util
#! Filesystem-backed [IFileTreeProvider] with lazy per-directory listing.

## Lazily builds directory/file [TreeNode]s (directories first, sorted case-insensitively, skipping `.git`).
Class of IFileTreeProvider is FileTreeProviderAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Dir()],
		['base', 'wardrobe', TreeNode],
		['specifide', 'coordinator', 'interfaces', IFileTreeProvider],
		['specifide', 'util', IdePaths]
	];

	local Function of Array of String is sortStrings(Array of String is items){
		local Int is i: 1;
		while { i < items:length() } {
			local String is cur: items:get(index: i);
			local String is curLow: cur:toLower();
			local Int is j: i - 1;
			while { j >= 0 && items:get(index: j):toLower() > curLow } {
				items:set(index: j + 1, item: items:get(index: j));
				j: j - 1;
			}
			items:set(index: j + 1, item: cur);
			i: i + 1;
		}
		return items;
	}

	replace Function of Array of TreeNode is createRootNodes(String is dirPath, Boolean is showHidden: false){
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			return Array();
		}
		local TreeNode is root: (
			id: dirPath,
			label: IdePaths:baseName(path: dirPath),
			expandable: true,
			expanded: true,
			loaded: true,
			children: listChildren(dirPath: dirPath, showHidden: showHidden)
		);
		return Array([root]);
	}

	replace Function of Array of TreeNode is listChildren(String is dirPath, Boolean is showHidden: false){
		local Array of TreeNode is out: Array();
		if { dirPath:trim() == '' || !Dir:isDir(path: dirPath) } then {
			return out;
		}
		local Array of String is entries: Dir:dirList(path: dirPath);
		local Array of String is dirs: Array();
		local Array of String is files: Array();
		times entries:length() { (Int is ei)
			local String is name: entries:get(index: ei);
			local Boolean is skip: name == '' || name == '.git' || (!showHidden && name:startsWith(prefix: '.'));
			if { !skip } then {
				local String is full: IdePaths:joinPath(dirPath: dirPath, entry: name);
				if { Dir:isDir(path: full) } then {
					dirs:add(item: name);
				} else {
					files:add(item: name);
				}
			}
		}
		dirs: sortStrings(items: dirs);
		files: sortStrings(items: files);

		times dirs:length() { (Int is di)
			local String is dName: dirs:get(index: di);
			local String is dFull: IdePaths:joinPath(dirPath: dirPath, entry: dName);
			out:add(item: TreeNode(
				id: dFull,
				label: dName,
				expandable: true,
				expanded: false,
				loaded: false
			));
		}
		times files:length() { (Int is fi)
			local String is fName: files:get(index: fi);
			local String is fFull: IdePaths:joinPath(dirPath: dirPath, entry: fName);
			out:add(item: TreeNode(
				id: fFull,
				label: fName,
				expandable: false,
				expanded: false,
				loaded: true
			));
		}
		return out;
	}
}
