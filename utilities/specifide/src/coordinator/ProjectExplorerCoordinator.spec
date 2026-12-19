#! Package specifide:coordinator
#! Feature coordinator for lazy `Project Explorer` file-tree state, whole-project filtering, and hidden-file toggle.

## Implements [IProjectExplorerCoordinator] over [IFileTreeProvider].
Class of IProjectExplorerCoordinator is ProjectExplorerCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, TextEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'wardrobe', TreeNode],
		['specifide', 'coordinator', 'interfaces', [IFileTreeProvider, IProjectExplorerCoordinator, InMemoryFileTreeProvider]]
	];

	local IFileTreeProvider is provider: InMemoryFileTreeProvider();
	local String is activeDir: '';
	local Array of TreeNode is rawRoots: Array();
	local Array of TreeNode is displayRoots: Array();
	local IntEmitter is revEm: (initial: 0);
	local BoolEmitter is filterOpenEm: (initial: false);
	local TextEmitter is filterTextEm: (initial: '');
	local BoolEmitter is showHiddenEm: (initial: false);
	local Function(String) is onOpenFileCb: local Function(String is _path){};

	## Initializes [ProjectExplorerCoordinator] with [provider] and [onOpenFile].
	replace Function is init(
		IFileTreeProvider is provider: InMemoryFileTreeProvider(),
		Function(String) is onOpenFile: local Function(String is _path){}
	){
		:provider: provider;
		onOpenFileCb: onOpenFile;
	}

	## Clears callback references during teardown.
	Function is destroy(){
		onOpenFileCb: local Function(String is _path){};
	}

	local Function is bumpRevision(){
		revEm:emit(value: revEm:current() + 1);
	}

	local Function of Map of Boolean is collectExpandedIds(Array of TreeNode is roots){
		local Map of Boolean is ids: Map();
		local [TreeNode] is stack: [];
		local Map of Boolean is visited: Map();
		each roots { (TreeNode is r) stack:push(item: r); }
		while { stack:length() > 0 } {
			local TreeNode is n: stack:pop();
			if { n:expandable && !visited:has(key: n:id) } then {
				visited:set(key: n:id, value: true);
				if { n:expanded } then {
					ids:set(key: n:id, value: true);
					each n:children { (TreeNode is child) stack:push(item: child); }
				}
			}
		}
		return ids;
	}

	local Function is restoreExpandedIds(Array of TreeNode is roots, Map of Boolean is expandedIds){
		local [TreeNode] is stack: [];
		local Map of Boolean is visited: Map();
		each roots { (TreeNode is r) stack:push(item: r); }
		while { stack:length() > 0 } {
			local TreeNode is n: stack:pop();
			if { n:expandable && !visited:has(key: n:id) } then {
				visited:set(key: n:id, value: true);
				if { expandedIds:has(key: n:id) } then {
					ensureLoaded(node: n);
					n:expanded: true;
					each n:children { (TreeNode is child) stack:push(item: child); }
				} else {
					n:expanded: false;
				}
			}
		}
	}

	local Function of TreeNode is filterSubtree(TreeNode is root, String is queryLow, Map of Boolean is visited){
		if { root:id == '' || visited:has(key: root:id) } then {
			return TreeNode();
		}
		local [TreeNode] is stack: [];
		local [Boolean] is expandedFlags: [];
		local [TreeNode] is postOrder: [];
		local Map of Array of TreeNode is childrenByDir: Map();
		stack:push(item: root);
		expandedFlags:push(item: false);
		while { stack:length() > 0 } {
			local TreeNode is cur: stack:pop();
			local Boolean is doneKids: expandedFlags:pop();
			if { doneKids } then {
				postOrder:push(item: cur);
			} else if { !visited:has(key: cur:id) } then {
				visited:set(key: cur:id, value: true);
				if { cur:expandable } then {
					local Array of TreeNode is kids: provider:listChildren(dirPath: cur:id, showHidden: showHiddenEm:current());
					childrenByDir:set(key: cur:id, value: kids);
					stack:push(item: cur);
					expandedFlags:push(item: true);
					downto (kids:length() - 1) 0 { (Int is i)
						local TreeNode is child: kids:get(index: i);
						if { child:id != '' && !visited:has(key: child:id) } then {
							stack:push(item: child);
							expandedFlags:push(item: false);
						}
					}
				} else {
					postOrder:push(item: cur);
				}
			}
		}
		local Map of TreeNode is built: Map();
		times postOrder:length() { (Int is i)
			local TreeNode is node: postOrder:get(index: i);
			local Boolean is nameMatches: node:label:toLower():contains(needle: queryLow);
			if { !node:expandable } then {
				if { nameMatches } then {
					built:set(key: node:id, value: TreeNode(
						id: node:id,
						label: node:label,
						expandable: false,
						expanded: false,
						loaded: true
					));
				}
			} else {
				local Array of TreeNode is kids: childrenByDir:get(key: node:id, default: Array());
				local Array of TreeNode is kept: Array();
				times kids:length() { (Int is ki)
					local TreeNode is child: kids:get(index: ki);
					if { built:has(key: child:id) } then {
						kept:add(item: built:get(key: child:id, default: TreeNode()));
					}
				}
				if { nameMatches || kept:length() > 0 } then {
					built:set(key: node:id, value: TreeNode(
						id: node:id,
						label: node:label,
						expandable: true,
						expanded: true,
						loaded: true,
						children: kept
					));
				}
			}
		}
		return built:get(key: root:id, default: TreeNode());
	}

	local Function is rebuildDisplayRoots(){
		local String is q: filterTextEm:current():trim():toLower();
		if { q == '' || activeDir == '' } then {
			displayRoots: rawRoots;
			return;
		}
		local Array of TreeNode is filtered: Array();
		local Map of Boolean is visited: Map();
		times rawRoots:length() { (Int is i)
			local TreeNode is root: rawRoots:get(index: i);
			local TreeNode is kept: filterSubtree(root: root, queryLow: q, visited: visited);
			if { kept:id != '' } then {
				filtered:add(item: kept);
			} else {
				filtered:add(item: TreeNode(
					id: root:id,
					label: root:label,
					expandable: true,
					expanded: true,
					loaded: true,
					children: Array()
				));
			}
		}
		displayRoots: filtered;
	}

	local Function is reloadActiveDir(Boolean is preserveExpanded){
		if { activeDir == '' } then {
			rawRoots: Array();
			displayRoots: Array();
			bumpRevision();
			return;
		}
		local Map of Boolean is expandedIds: if({ preserveExpanded }, { collectExpandedIds(roots: rawRoots) }, { Map() });
		rawRoots: provider:createRootNodes(dirPath: activeDir, showHidden: showHiddenEm:current());
		if { preserveExpanded && expandedIds:length() > 0 } then {
			restoreExpandedIds(roots: rawRoots, expandedIds: expandedIds);
		}
		rebuildDisplayRoots();
		bumpRevision();
	}

	## Updates the active project directory and reloads root nodes.
	Function is setActiveDir(String is dirPath){
		activeDir: dirPath;
		reloadActiveDir(preserveExpanded: false);
	}

	## Reloads the active project directory tree while preserving expanded folders and filter state.
	Function is refresh(){
		if { activeDir == '' } then { return; }
		reloadActiveDir(preserveExpanded: true);
	}

	replace Function of IntEmitter is revision(){ return revEm; }
	replace Function of BoolEmitter is filterOpen(){ return filterOpenEm; }
	replace Function of TextEmitter is filterText(){ return filterTextEm; }
	replace Function of BoolEmitter is showHidden(){ return showHiddenEm; }
	replace Function of Array of TreeNode is rootNodes(){ return displayRoots; }

	local Function is ensureLoaded(TreeNode is node){
		if { !node:expandable || node:loaded || node:id == '' } then { return; }
		node:children: provider:listChildren(dirPath: node:id, showHidden: showHiddenEm:current());
		node:loaded: true;
	}

	replace Function is onNodeToggled(TreeNode is node){
		if { node:expanded } then {
			ensureLoaded(node: node);
		}
	}

	replace Function is onFileActivated(TreeNode is node){
		if { node:expandable || node:id == '' } then { return; }
		local Function is cb: onOpenFileCb;
		cb(node:id);
	}

	replace Function is toggleFilter(){
		local Boolean is next: !filterOpenEm:current();
		filterOpenEm:emit(value: next);
		if { !next && filterTextEm:current() != '' } then {
			filterTextEm:emit(value: '');
			rebuildDisplayRoots();
			bumpRevision();
		}
	}

	replace Function is setFilterText(String is query){
		if { filterTextEm:current() == query } then { return; }
		filterTextEm:emit(value: query);
		rebuildDisplayRoots();
		bumpRevision();
	}

	replace Function is toggleShowHidden(){
		showHiddenEm:emit(value: !showHiddenEm:current());
		reloadActiveDir(preserveExpanded: true);
	}

	## Explicitly sets hidden-file visibility to [next] and reloads the tree when changed.
	Function is setShowHidden(Boolean is next){
		if { showHiddenEm:current() == next } then { return; }
		showHiddenEm:emit(value: next);
		reloadActiveDir(preserveExpanded: true);
	}

	replace Function is expandAll(){
		local [TreeNode] is stack: [];
		local Map of Boolean is visited: Map();
		each displayRoots { (TreeNode is r) stack:push(item: r); }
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
		each displayRoots { (TreeNode is r) stack:push(item: r); }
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
