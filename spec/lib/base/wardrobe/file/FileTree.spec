#! Package base:wardrobe
#! File-browser tree widget built on [TreeView] with a top pinned-locations dropdown backed by [FilePinnedLocations].

Class of SewNode is FileTree{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	merge [[String]] is using: [
		['base', 'sys', [Dir, Process]],
		['base', 'sew', SewNode],
		['base', 'scrap', 'tree', [TreeNode, TreeView]],
		['base', 'scrap', [ScrollView, SelectDropdown]],
		['base', 'scrap', 'menu', MenuContext],
		['base', 'wardrobe', 'file', FilePinnedLocations]
	];

	String is rootDir: '';
	String is rootLabel: '';
	Boolean is showHidden: false;
	String is dropdownIconSvg: '';
	String is plusIconSvg: '';
	String is minusIconSvg: '';
	FilePinnedLocations is pinned: FilePinnedLocations();
	SelectDropdown is locationDropdown: SelectDropdown();
	TreeView is treeView: TreeView();
	ScrollView is treeScroll: ScrollView(child: TreeView());
	MenuContext is contextMenu: MenuContext();
	Array of String is dirtyPaths: Array();
	Function is onOpenFile: local Function(String is _path){};

	replace Function is init(
		String is rootDir: '',
		MenuContext is contextMenu: MenuContext(),
		Function is onOpenFile: local Function(String is _path){},
		Boolean is showHidden: false,
		String is dropdownIconSvg: '',
		String is plusIconSvg: '',
		String is minusIconSvg: ''
	){
		:contextMenu: contextMenu;
		:onOpenFile: onOpenFile;
		:showHidden: showHidden;
		:dropdownIconSvg: dropdownIconSvg;
		:plusIconSvg: plusIconSvg;
		:minusIconSvg: minusIconSvg;
		:pinned: FilePinnedLocations();
		:pinned:load();
		:treeView: TreeView(
			plusIconSvg: plusIconSvg,
			minusIconSvg: minusIconSvg,
			onToggle: local Function(TreeNode is node){ :handleToggle(node: node); },
			onActivate: local Function(TreeNode is node){
				local Function is cb: onOpenFile;
				cb(node:id);
			}
		);
		:treeScroll: ScrollView(child: treeView);
		:locationDropdown: SelectDropdown(
			minWidthPt: 0.0,
			placeholder: rootLabel,
			onSelect: local Function(Int is idx, String is _val){
				if({ idx >= 0 && idx < pinned:paths:length() }, {
					:setRootDir(dirPath: pinned:paths:get(index: idx));
				});
			}
		);
		local String is startDir: rootDir;
		if({ startDir == '' || !Dir():isDir(path: startDir) }, {
			local String is pwd: Process():getEnv(key: 'PWD', default: '');
			if({ pwd != '' && Dir():isDir(path: pwd) }, {
				startDir: pwd;
			}, {
				local String is home: Process():getEnv(key: 'HOME', default: '');
				startDir: if({ home != '' && Dir():isDir(path: home) }, { home }, { '/' });
			});
		});
		:setRootDir(dirPath: startDir);
	}

	local Function of String is baseName(String is path){
		if({ path == '/' }, { return '/'; });
		local Int is len: path:length();
		if({ len == 0 }, { return '/'; });
		local Int is i: len - 1;
		while({ i >= 0 && path:byteAt(index: i) != 47 }, { i: i - 1; });
		local String is b: path:substring(start: i + 1, end: len);
		return if({ b == '' }, { path }, { b });
	}

	local Function of String is joinPath(String is dir, String is name){
		if({ dir == '' || dir == '.' }, { return name; });
		if({ dir:endsWith(suffix: '/') }, { return dir . name; });
		return dir . '/' . name;
	}

	local Function is sortStrings(Array of String is items){
		local Int is n: items:length();
		local Int is i: 1;
		while({ i < n }, {
			local String is key: items:get(index: i);
			local String is keyLow: key:toLower();
			local Int is j: i - 1;
			while({ j >= 0 && items:get(index: j):toLower() > keyLow }, {
				items:set(index: j + 1, item: items:get(index: j));
				j: j - 1;
			});
			items:set(index: j + 1, item: key);
			i: i + 1;
		});
	}

	local Function of Array of TreeNode is loadDirectoryNodes(String is dirPath){
		local Array of TreeNode is nodes: Array();
		if({ dirPath == '' || !Dir():isDir(path: dirPath) }, { return nodes; });
		local Array of String is raw: Dir():dirList(path: dirPath);
		local Array of String is dirs: Array();
		local Array of String is files: Array();
		local Int is i: 0;
		while({ i < raw:length() }, {
			local String is name: raw:get(index: i);
			if({ name != '.' && name != '..' && (showHidden || !name:startsWith(prefix: '.')) }, {
				local String is full: :joinPath(dir: dirPath, name: name);
				if({ Dir():isDir(path: full) }, {
					dirs:add(item: name);
				}, {
					files:add(item: name);
				});
			});
			i: i + 1;
		});
		:sortStrings(items: dirs);
		:sortStrings(items: files);
		i: 0;
		while({ i < dirs:length() }, {
			local String is dname: dirs:get(index: i);
			nodes:add(item: TreeNode(
				id: :joinPath(dir: dirPath, name: dname),
				label: dname,
				expandable: true,
				expanded: false,
				loaded: false
			));
			i: i + 1;
		});
		i: 0;
		while({ i < files:length() }, {
			local String is fname: files:get(index: i);
			local String is fullPath: :joinPath(dir: dirPath, name: fname);
			local String is dispName: if({ :isDirtyPath(path: fullPath) }, { fname . ' ' . String:fromCodePoint(code: 8226) }, { fname });
			nodes:add(item: TreeNode(
				id: fullPath,
				label: dispName,
				expandable: false
			));
			i: i + 1;
		});
		return nodes;
	}

	local Function of Boolean is isDirtyPath(String is path){
		local Int is i: 0;
		while({ i < dirtyPaths:length() }, {
			if({ dirtyPaths:get(index: i) == path }, { return true; });
			i: i + 1;
		});
		return false;
	}

	local Function is syncNodeDirtyLabels(Array of TreeNode is nodes){
		local Int is i: 0;
		while({ i < nodes:length() }, {
			local TreeNode is n: nodes:get(index: i);
			if({ !n:expandable }, {
				local String is base: :baseName(path: n:id);
				n:label: if({ :isDirtyPath(path: n:id) }, { base . ' ' . String:fromCodePoint(code: 8226) }, { base });
			});
			if({ n:children:length() > 0 }, {
				:syncNodeDirtyLabels(nodes: n:children);
			});
			i: i + 1;
		});
	}

	Function is setDirtyPaths(Array of String is paths){
		:dirtyPaths: paths;
		:syncNodeDirtyLabels(nodes: treeView:roots);
		:invalidate();
	}

	local Function of Boolean is syncNodeList(Array of TreeNode is current, String is dirPath){
		if({ dirPath == '' || !Dir():isDir(path: dirPath) }, { return false; });
		local Array of TreeNode is fresh: :loadDirectoryNodes(dirPath: dirPath);
		local Boolean is same: current:length() == fresh:length();
		local Int is i: 0;
		while({ same && i < current:length() }, {
			local TreeNode is cur: current:get(index: i);
			local TreeNode is nxt: fresh:get(index: i);
			if({ cur:id != nxt:id || cur:expandable != nxt:expandable }, { same: false; });
			i: i + 1;
		});
		local Boolean is changed: !same;
		if({ !same }, {
			i: 0;
			while({ i < fresh:length() }, {
				local TreeNode is nxt: fresh:get(index: i);
				if({ nxt:expandable }, {
					local Int is j: 0;
					while({ j < current:length() }, {
						local TreeNode is old: current:get(index: j);
						if({ old:id == nxt:id }, {
							nxt:expanded: old:expanded;
							nxt:loaded: old:loaded;
							nxt:children: old:children;
							j: current:length();
						});
						j: j + 1;
					});
				});
				i: i + 1;
			});
			current:clear();
			i: 0;
			while({ i < fresh:length() }, {
				current:add(item: fresh:get(index: i));
				i: i + 1;
			});
		});
		i: 0;
		while({ i < current:length() }, {
			local TreeNode is ch: current:get(index: i);
			if({ ch:expandable && ch:expanded && ch:loaded }, {
				if({ :syncNodeList(current: ch:children, dirPath: ch:id) }, {
					changed: true;
				});
			});
			i: i + 1;
		});
		return changed;
	}

	## Refreshes the root directory and any expanded subdirectories against the filesystem.
	Function is refreshOpenNodes(){
		if({ :syncNodeList(current: treeView:roots, dirPath: rootDir) }, {
			treeView:setRoots(roots: treeView:roots);
			:invalidate();
		});
	}

	local Function is handleToggle(TreeNode is node){
		if({ node:expandable && node:expanded && !node:loaded }, {
			node:children: :loadDirectoryNodes(dirPath: node:id);
			node:loaded: true;
		});
	}

	local Function is syncLocationDropdown(){
		pinned:load();
		local Array of String is names: Array();
		local Int is selIdx: -1;
		local Int is i: 0;
		while({ i < pinned:paths:length() }, {
			names:add(item: pinned:names:get(index: i));
			if({ pinned:paths:get(index: i) == rootDir }, { selIdx: i; });
			i: i + 1;
		});
		locationDropdown:placeholder: rootLabel;
		locationDropdown:setOptions(next: names);
		locationDropdown:setSelectedIndex(index: selIdx);
	}

	Function is setRootDir(String is dirPath){
		if({ dirPath == '' || !Dir():isDir(path: dirPath) }, { return; });
		:rootDir: dirPath;
		:rootLabel: :baseName(path: dirPath);
		:syncLocationDropdown();
		treeView:setRoots(roots: :loadDirectoryNodes(dirPath: dirPath));
		invalidate();
	}

	local Function of Int is headerHeightPx(){
		local Int is h: locationDropdown:desiredSize:height;
		if({ h > 0 }, { return h; });
		return activeScale:px(pt: activeTheme:buttonHeightPt);
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		locationDropdown:applyTheme(theme: theme);
		treeScroll:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		locationDropdown:setScale(scale: scale);
		treeScroll:setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		locationDropdown:bindDirty(cb: cb);
		treeScroll:bindDirty(cb: cb);
	}

	replace Function of Size is measure(Constraints is c){
		local Int is w: c:clampW(w: c:maxW);
		local Int is h: c:clampH(h: c:maxH);
		local Size is ddSz: locationDropdown:measure(c: Constraints(minW: w, maxW: w, minH: 0, maxH: h));
		local Int is hh: ddSz:height;
		local Int is th: if({ h > hh }, { h - hh }, { 0 });
		treeScroll:measure(c: Constraints(minW: w, maxW: w, minH: th, maxH: th));
		desiredSize: Size(width: w, height: h);
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		local Int is hh: :headerHeightPx();
		local Int is th: if({ bounds:height > hh }, { bounds:height - hh }, { 0 });
		locationDropdown:arrange(bounds: Rect(x: bounds:x, y: bounds:y, width: bounds:width, height: hh));
		treeScroll:arrange(bounds: Rect(x: bounds:x, y: bounds:y + hh, width: bounds:width, height: th));
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		locationDropdown:paint(ctx: ctx);
		treeScroll:paint(ctx: ctx);
	}

	replace Function is paintOverlay(DrawContext is ctx){
		locationDropdown:paintOverlay(ctx: ctx);
	}

	replace Function of Boolean is closePopupsOutside(Int is x, Int is y){
		return locationDropdown:closePopupsOutside(x: x, y: y);
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is changed: :stepAnim(nowMs: nowMs);
		if({ locationDropdown:tick(nowMs: nowMs) }, { changed: true; });
		if({ treeScroll:tick(nowMs: nowMs) }, { changed: true; });
		return changed;
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is changed: false;
		if({ locationDropdown:onPointerMove(x: x, y: y) }, { changed: true; });
		if({ treeScroll:onPointerMove(x: x, y: y) }, { changed: true; });
		return changed;
	}

	replace Function is clearHover(){
		locationDropdown:clearHover();
		treeScroll:clearHover();
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ locationDropdown:onPointerClickMod(x: x, y: y, mods: mods) }, {
			return true;
		});
		return treeScroll:onPointerClickMod(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onOverlayPointerClickMod(Int is x, Int is y, Int is mods: 0){
		return locationDropdown:onOverlayPointerClickMod(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onOverlayPointerMove(Int is x, Int is y){
		return locationDropdown:onOverlayPointerMove(x: x, y: y);
	}

	replace Function of Boolean is onOverlayPointerDrag(Int is x, Int is y, Int is mods: 0){
		return locationDropdown:onOverlayPointerDrag(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onOverlayPointerUp(Int is x, Int is y){
		return locationDropdown:onOverlayPointerUp(x: x, y: y);
	}

	replace Function of Boolean is onOverlayScroll(Int is deltaY){
		return locationDropdown:onOverlayScroll(deltaY: deltaY);
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		return locationDropdown:onKey(key: key, mods: mods);
	}

	replace Function of Boolean is onPointerDrag(Int is x, Int is y, Int is mods: 0){
		return treeScroll:onPointerDrag(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onPointerUp(Int is x, Int is y){
		return treeScroll:onPointerUp(x: x, y: y);
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		if({ locationDropdown:onScroll(deltaY: deltaY) }, { return true; });
		return treeScroll:onScroll(deltaY: deltaY);
	}

	replace Function of Boolean is onScrollX(Int is deltaX){
		return treeScroll:onScrollX(deltaX: deltaX);
	}
}
