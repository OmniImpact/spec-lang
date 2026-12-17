#! Package specifide:util
#! Builds [TreeNode] hierarchies from relative file/folder path lists for wizard [TreeView]s.

## Stateless mapper converting relative path lists into [TreeNode] trees.
Class is WizardTreeMapper{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'wardrobe', TreeNode]
	];

	held Function of TreeNode is findOrCreateChild(Array of TreeNode is list, String is id, String is label, Boolean is expandable){
		times list:length() { (Int is i)
			local TreeNode is existing: list:get(index: i);
			if { existing:label == label } then {
				if { expandable } then { existing:expandable: true; }
				return existing;
			}
		}
		local TreeNode is created: (
			id: id,
			label: label,
			expandable: expandable,
			expanded: true,
			loaded: true
		);
		list:add(item: created);
		return created;
	}

	held Function is insertPath(Array of TreeNode is roots, String is relPath){
		local Boolean is isDirSuffix: relPath:endsWith(suffix: '/');
		local String is clean: if({ isDirSuffix && relPath:length() > 1 }, { relPath:substring(start: 0, end: relPath:length() - 1) }, { relPath });
		if { clean == '' } then { return; }

		local Array of String is parts: Array();
		local Int is start: 0;
		times clean:length() { (Int is i)
			if { clean:substring(start: i, end: i + 1) == '/' } then {
				if { i > start } then {
					parts:add(item: clean:substring(start: start, end: i));
				}
				start: i + 1;
			}
		}
		if { start < clean:length() } then {
			parts:add(item: clean:substring(start: start, end: clean:length()));
		}
		if { parts:length() == 0 } then { return; }

		local Array of TreeNode is curList: roots;
		local String is accId: '';
		times parts:length() { (Int is idx)
			local String is seg: parts:get(index: idx);
			accId: if({ accId == '' }, { seg }, { "{{accId}}/{{seg}}" });
			local Boolean is isFolder: (idx + 1 < parts:length()) || isDirSuffix;
			local TreeNode is node: WizardTreeMapper:findOrCreateChild(list: curList, id: accId, label: seg, expandable: isFolder);
			curList: node:children;
		}
	}

	## Converts relative [paths] into a [TreeNode] hierarchy rooted at [rootLabel].
	held Function of Array of TreeNode is buildTree(String is rootLabel, Array of String is paths, String is emptyLabel: '(Empty directory)'){
		local Array of TreeNode is children: Array();
		times paths:length() { (Int is i)
			WizardTreeMapper:insertPath(roots: children, relPath: paths:get(index: i));
		}
		if { children:length() == 0 } then {
			children:add(item: TreeNode(id: '__empty__', label: emptyLabel));
		}
		return Array([
			TreeNode(
				id: '__root__',
				label: rootLabel,
				expandable: true,
				expanded: true,
				loaded: true,
				children: children
			)
		]);
	}
}
