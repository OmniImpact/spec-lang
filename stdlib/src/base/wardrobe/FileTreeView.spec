#! Package base:wardrobe
#! File-browser tree widget ported from `base:wardrobe:file:FileTree` onto [suit],
#! combining a top pinned-locations [SelectDropdown] ([FilePinnedLocations]),
#! lazy directory loading, dirty-file markers (`•`), and [refreshOpenNodes].

Class of Node is FileTreeView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'sys', as Dir()],
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', SelectDropdown],
		['base', 'wardrobe', [TreeNode, TreeView]],
		['base', 'wardrobe', 'file', FilePinnedLocations]
	];

	String is rootDir: '';
	String is rootLabel: '';
	Boolean is showHidden: false;
	String is dropdownIconSvg: '';
	String is plusIconSvg: '';
	String is minusIconSvg: '';
	Float is minWidthPt: 200.0;
	Float is heightPt: 240.0;
	FilePinnedLocations is pinned: ();
	SelectDropdown is locationDropdown: ();
	local Array of String is dropdownPaths: Array();
	TreeView is treeView: ();
	Array of String is dirtyPaths: Array();
	Function is onOpenFile: local Function(String is _path){};
	Function is onSelectFile: local Function(String is _path, Boolean is _isDir){};

	## Initializes a new [FileTreeView] instance with [rootDir], [onOpenFile].
	replace Function is init(
		String is rootDir: '',
		Function is onOpenFile: local Function(String is _path){},
		Function is onSelectFile: local Function(String is _path, Boolean is _isDir){},
		Boolean is showHidden: false,
		Float is minWidthPt: 200.0,
		Float is heightPt: 240.0,
		String is dropdownIconSvg: '',
		String is plusIconSvg: '',
		String is minusIconSvg: '',
		String is tooltip: ''
	){
		:onOpenFile: onOpenFile;
		:onSelectFile: onSelectFile;
		:showHidden: showHidden;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:dropdownIconSvg: dropdownIconSvg;
		:plusIconSvg: plusIconSvg;
		:minusIconSvg: minusIconSvg;
		:tooltip: tooltip;

		pinned: FilePinnedLocations();
		pinned:load();

		treeView: TreeView(
			plusIconSvg: plusIconSvg,
			minusIconSvg: minusIconSvg,
			minWidthPt: minWidthPt,
			heightPt: heightPt,
			showBackground: false,
			onSelect: local Function(TreeNode is node){
				local Function is scb: :onSelectFile;
				scb(node:id, node:expandable);
			},
			onToggle: local Function(TreeNode is node){
				handleToggle(node: node);
			},
			onActivate: local Function(TreeNode is node){
				local Function is cb: :onOpenFile;
				cb(node:id);
			}
		);
		locationDropdown: SelectDropdown(
			onSelect: local Function(Int is idx){
				if { idx >= 0 && idx < dropdownPaths:length() } then {
					setRootDir(dirPath: dropdownPaths:get(index: idx));
				}
			}
		);
		addChild(child: locationDropdown);
		addChild(child: treeView);

		local String is startDir: rootDir;
		if { startDir == '' || !Dir:isDir(path: startDir) } then {
			local String is pwd: Process:getEnv(key: 'PWD', default: '');
			if { pwd != '' && Dir:isDir(path: pwd) } then {
				startDir: pwd;
			} else {
				local String is home: Process:getEnv(key: 'HOME', default: '');
				startDir: if({ home != '' && Dir:isDir(path: home) }, { home }, { '/' });
			}
		}
		setRootDir(dirPath: startDir);
	}

	local Function of String is baseName(String is path){
		if { path == '/' } then { return '/'; }
		local Int is len: path:length();
		if { len == 0 } then { return '/'; }
		local Int is i: len - 1;
		while { i >= 0 && path:byteAt(index: i) != 47 } { i: i - 1; }
		local String is b: path:substring(start: i + 1, end: len);
		return if({ b == '' }, { path }, { b });
	}

	local Function of String is joinPath(String is dir, String is name){
		if { dir == '' || dir == '.' } then { return name; }
		if { dir:endsWith(suffix: '/') } then { return dir . name; }
		return dir . '/' . name;
	}

	local Function of Int is compareStrings(String is a, String is b){
		local String is la: a:toLower();
		local String is lb: b:toLower();
		local Int is na: la:runeCount();
		local Int is nb: lb:runeCount();
		local Int is minN: if({ na < nb }, { na }, { nb });
		local Int is i: 0;
		while { i < minN } {
			local Int is ca: la:codePointAtRune(runeIndex: i);
			local Int is cb: lb:codePointAtRune(runeIndex: i);
			if { ca < cb } then { return -1; }
			if { ca > cb } then { return 1; }
			i: i + 1;
		}
		if { na < nb } then { return -1; }
		if { na > nb } then { return 1; }
		return 0;
	}

	local Function is sortStrings(Array of String is items){
		local Int is n: items:length();
		local Int is i: 1;
		while { i < n } {
			local String is key: items:get(index: i);
			local Int is j: i - 1;
			while { j >= 0 && compareStrings(a: items:get(index: j), b: key) > 0 } {
				items:set(index: j + 1, item: items:get(index: j));
				j: j - 1;
			}
			items:set(index: j + 1, item: key);
			i: i + 1;
		}
	}

	local Function of Boolean is isDirtyPath(String is path){
		local Int is i: 0;
		while { i < dirtyPaths:length() } {
			if { dirtyPaths:get(index: i) == path } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function of Array of TreeNode is loadDirectoryNodes(String is dirPath){
		local Array of TreeNode is nodes: Array();
		if { dirPath == '' || !Dir:isDir(path: dirPath) } then { return nodes; }
		local Array of String is raw: Dir:dirList(path: dirPath);
		local Array of String is dirs: Array();
		local Array of String is files: Array();
		local Int is i: 0;
		while { i < raw:length() } {
			local String is name: raw:get(index: i);
			if { name != '.' && name != '..' && (showHidden || !name:startsWith(prefix: '.')) } then {
				local String is full: joinPath(dir: dirPath, name: name);
				if { Dir:isDir(path: full) } then {
					dirs:add(item: name);
				} else {
					files:add(item: name);
				}
			}
			i: i + 1;
		}
		sortStrings(items: dirs);
		sortStrings(items: files);
		i: 0;
		while { i < dirs:length() } {
			local String is dname: dirs:get(index: i);
			nodes:add(item: TreeNode(
				id: :joinPath(dir: dirPath, name: dname),
				label: dname,
				expandable: true,
				expanded: false,
				loaded: false
			));
			i: i + 1;
		}
		i: 0;
		while { i < files:length() } {
			local String is fname: files:get(index: i);
			local String is fullPath: joinPath(dir: dirPath, name: fname);
			local String is dispName: if({ isDirtyPath(path: fullPath) }, { String:fromCodePoint(code: 8226) . ' ' . fname }, { fname });
			nodes:add(item: TreeNode(
				id: fullPath,
				label: dispName,
				expandable: false
			));
			i: i + 1;
		}
		return nodes;
	}

	local Function is syncNodeDirtyLabels(Array of TreeNode is nodes){
		local Int is i: 0;
		while { i < nodes:length() } {
			local TreeNode is n: nodes:get(index: i);
			if { !n:expandable } then {
				local String is base: baseName(path: n:id);
				n:label: if({ isDirtyPath(path: n:id) }, { String:fromCodePoint(code: 8226) . ' ' . base }, { base });
			}
			if { n:children:length() > 0 } then {
				syncNodeDirtyLabels(nodes: n:children);
			}
			i: i + 1;
		}
	}

	## Marks [paths] as modified with a bullet (`•`) suffix.
	Function is setDirtyPaths(Array of String is paths){
		dirtyPaths: paths;
		syncNodeDirtyLabels(nodes: treeView:roots);
		treeView:rebuildFlat();
	}

	local Function of Boolean is syncNodeList(Array of TreeNode is current, String is dirPath){
		if { dirPath == '' || !Dir:isDir(path: dirPath) } then { return false; }
		local Array of TreeNode is fresh: loadDirectoryNodes(dirPath: dirPath);
		local Boolean is same: current:length() == fresh:length();
		local Int is i: 0;
		while { same && i < current:length() } {
			local TreeNode is cur: current:get(index: i);
			local TreeNode is nxt: fresh:get(index: i);
			if { cur:id != nxt:id || cur:expandable != nxt:expandable } then { same: false; }
			i: i + 1;
		}
		local Boolean is changed: !same;
		if { !same } then {
			i: 0;
			while { i < fresh:length() } {
				local TreeNode is nxt: fresh:get(index: i);
				if { nxt:expandable } then {
					local Int is j: 0;
					while { j < current:length() } {
						local TreeNode is old: current:get(index: j);
						if { old:id == nxt:id } then {
							nxt:expanded: old:expanded;
							nxt:loaded: old:loaded;
							nxt:children: old:children;
							j: current:length();
						}
						j: j + 1;
					}
				}
				i: i + 1;
			}
			current:clear();
			i: 0;
			while { i < fresh:length() } {
				current:add(item: fresh:get(index: i));
				i: i + 1;
			}
		}
		i: 0;
		while { i < current:length() } {
			local TreeNode is ch: current:get(index: i);
			if { ch:expandable && ch:expanded && ch:loaded } then {
				if { syncNodeList(current: ch:children, dirPath: ch:id) } then {
					changed: true;
				}
			}
			i: i + 1;
		}
		return changed;
	}

	## Refreshes the root directory and any expanded subdirectories against the filesystem.
	Function is refreshOpenNodes(){
		if { syncNodeList(current: treeView:roots, dirPath: rootDir) } then {
			treeView:setRoots(roots: treeView:roots);
		}
	}

	local Function is handleToggle(TreeNode is node){
		if { node:expandable && node:expanded && !node:loaded } then {
			node:children: loadDirectoryNodes(dirPath: node:id);
			node:loaded: true;
		}
	}

	local Function is syncLocationDropdown(){
		pinned:load();
		local Array of String is names: Array();
		local Array of String is paths: Array();
		local Int is selIdx: -1;
		local Int is i: 0;
		while { i < pinned:paths:length() } {
			local String is pp: pinned:paths:get(index: i);
			names:add(item: pinned:names:get(index: i));
			paths:add(item: pp);
			if { pp == rootDir } then { selIdx: i; }
			i: i + 1;
		}
		if { selIdx < 0 } then {
			local Array of String is pNames: Array([rootLabel]);
			local Array of String is pPaths: Array([rootDir]);
			i: 0;
			while { i < names:length() } {
				pNames:add(item: names:get(index: i));
				pPaths:add(item: paths:get(index: i));
				i: i + 1;
			}
			names: pNames;
			paths: pPaths;
			selIdx: 0;
		}
		dropdownPaths: paths;
		locationDropdown:options: names;
		locationDropdown:selectedIndex: selIdx;
		locationDropdown:updatePopupHeight();
	}

	## Sets [rootDir], updates the pinned-locations dropdown, and reloads the root listing.
	Function is setRootDir(String is dirPath){
		if { dirPath == '' || !Dir:isDir(path: dirPath) } then { return; }
		rootDir: dirPath;
		rootLabel: baseName(path: dirPath);
		syncLocationDropdown();
		treeView:setRoots(roots: loadDirectoryNodes(dirPath: dirPath));
		layoutDirty: true;
	}

	## Selects the closest pinned location matching [filePath] (defaulting to Home) and expands to it.
	Function is matchDocumentPath(String is filePath){
		pinned:load();
		local String is bestPath: '';
		local Int is bestLen: -1;
		if { filePath != '' } then {
			local Int is i: 0;
			while { i < pinned:paths:length() } {
				local String is pp: pinned:paths:get(index: i);
				local Boolean is matches: false;
				if { filePath == pp } then {
					matches: true;
				} else if { pp == '/' } then {
					matches: filePath:startsWith(prefix: '/');
				} else {
					local String is pref: if({ pp:endsWith(suffix: '/') }, { pp }, { "{{pp}}/" });
					matches: filePath:startsWith(prefix: pref);
				}
				if { matches && pp:length() > bestLen } then {
					bestLen: pp:length();
					bestPath: pp;
				}
				i: i + 1;
			}
		}
		if { bestPath == '' } then {
			local Int is hi: 0;
			while { hi < pinned:names:length() && bestPath == '' } {
				if { pinned:names:get(index: hi) == 'Home' } then {
					bestPath: pinned:paths:get(index: hi);
				}
				hi: hi + 1;
			}
		}
		if { bestPath == '' } then {
			local String is home: Process:getEnv(key: 'HOME', default: '');
			bestPath: if({ home != '' && Dir:isDir(path: home) }, { home }, { '/' });
		}
		if { bestPath != rootDir } then {
			setRootDir(dirPath: bestPath);
		}
		if { filePath != '' } then {
			expandAndSelectPath(filePath: filePath);
		}
	}

	local Function is expandAndSelectPath(String is filePath){
		local Array of TreeNode is curList: treeView:roots;
		local Boolean is keepGoing: true;
		while { keepGoing } {
			keepGoing: false;
			local Int is i: 0;
			while { i < curList:length() } {
				local TreeNode is n: curList:get(index: i);
				if { n:id == filePath } then {
					treeView:rebuildFlat();
					treeView:selectById(id: filePath);
					return;
				}
				local String is pref: if({ n:id:endsWith(suffix: '/') }, { n:id }, { "{{n:id}}/" });
				if { n:expandable && filePath:startsWith(prefix: pref) } then {
					if { !n:loaded } then {
						n:children: loadDirectoryNodes(dirPath: n:id);
						n:loaded: true;
					}
					n:expanded: true;
					curList: n:children;
					keepGoing: true;
					i: curList:length();
				} else {
					i: i + 1;
				}
			}
		}
	}

	## Toggles visibility of dot-files/folders and reloads the tree.
	Function is setShowHidden(Boolean is next){
		showHidden: next;
		treeView:setRoots(roots: loadDirectoryNodes(dirPath: rootDir));
		layoutDirty: true;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is minW: px(pt: minWidthPt * uiSf);
		local Int is w: if({ c:isBoundedW() && c:maxW > minW }, { c:maxW }, { c:clampW(w: minW) });
		local Size is ddSz: locationDropdown:measure(c: Constraints(minW: w, maxW: w, minH: 0, maxH: c:maxH));
		local Int is prefH: px(pt: heightPt * uiSf);
		local Int is th: if({ prefH > ddSz:height }, { prefH - ddSz:height }, { 80 });
		treeView:measure(c: Constraints(minW: w, maxW: w, minH: th, maxH: th));
		return Size(width: c:clampW(w: w), height: c:clampH(h: prefH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Size is ddSz: locationDropdown:measure(c: Constraints(minW: bounds:width, maxW: bounds:width, minH: 0, maxH: bounds:height));
		local Int is hh: ddSz:height;
		local Int is th: if({ bounds:height > hh }, { bounds:height - hh }, { 0 });
		locationDropdown:arrange(bounds: Rect(x: bounds:x, y: bounds:y, width: bounds:width, height: hh));
		treeView:arrange(bounds: Rect(x: bounds:x, y: bounds:y + hh, width: bounds:width, height: th));
	}
}
