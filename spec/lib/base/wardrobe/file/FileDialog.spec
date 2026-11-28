#! Package base:wardrobe
#! Reusable non-blocking file picker dialog built on `base:sew` and `base:scrap` widgets.
#! Supports Open/Save/Directory modes, Back/Forward/Up navigation history, editable Path and
#! Name inputs, New Folder creation, Save overwrite confirmation, extension filters, sortable
#! file table with button-styled directory rows, single-click select / double-click open,
#! keyboard navigation, and a scrollable Pinned favorites sidebar with drag-to-pin and unpinning.

Class is FileDialog{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'sys', Dir],
		['base', 'sys', as File()],
		['base', 'sys', Process],
		['base', 'sys', Time],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'signal', TextEmitter],
		['base', 'signal', SignalBag],
		['base', 'suit', SuitWindow],
		['base', 'suit', SuitCanvas],
		['base', 'suit', KeyCode],
		['base', 'suit', KeyMod],
		['base', 'sew', SewNode],
		['base', 'sew', FocusNav],
		['base', 'sew', CursorShape],
		['base', 'sew', Constraints],
		['base', 'sew', Rect],
		['base', 'sew', Scale],
		['base', 'sew', Column],
		['base', 'sew', Row],
		['base', 'sew', Padding],
		['base', 'sew', ZStack],
		['base', 'fabric', Theme],
		['base', 'fabric', ThemePreset],
		['base', 'fabric', DrawContext],
		['base', 'scrap', ScrapPanel],
		['base', 'scrap', ScrapButton],
		['base', 'scrap', TextInput],
		['base', 'scrap', Label],
		['base', 'scrap', SelectDropdown],
		['base', 'scrap', Tooltip],
		['base', 'scrap', TextEditBridge],
		['base', 'scrap', 'menu', MenuContext],
		['base', 'wardrobe', 'file', FilePinnedLocations],
		['base', 'wardrobe', 'file', FilePinnedPane],
		['base', 'wardrobe', 'file', FileListPane]
	];

	String is title: 'Open File';
	BoolEmitter is open: BoolEmitter(initial: false);
	BoolEmitter is saveMode: BoolEmitter(initial: false);
	BoolEmitter is directoryMode: BoolEmitter(initial: false);
	TextEmitter is dialogTitle: TextEmitter(initial: '');
	TextEmitter is suggestedName: TextEmitter(initial: '');
	Boolean is allowMultiple: false;
	String is initialDir: '.';
	Array of String is filters: Array();
	String is defaultExt: '';
	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	Scale is scale: Scale(factor: 1.0);
	Float is widthPt: 700.0;
	Float is heightPt: 480.0;
	Function is onSelect: local Function(Array of String is _paths){};
	Function is onCancel: local Function(){};

	SuitWindow is win: SuitWindow();
	SuitCanvas is canvas: SuitCanvas(width: 1, height: 1);
	DrawContext is paintCtx: DrawContext(canvas: SuitCanvas(width: 1, height: 1));
	Boolean is isShown: false;
	Boolean is isDirty: false;
	Boolean is layoutDirty: true;
	Int is lastW: 0;
	Int is lastH: 0;
	Int is lastPtrX: -1;
	Int is lastPtrY: -1;
	Boolean is wasPtrDown: false;
	String is activeTooltip: '';
	SignalBag is signalBag: SignalBag();

	String is curDir: '.';
	String is fileName: '';
	Boolean is showHidden: false;
	Int is activeFilterIdx: 0;
	Array of String is selectedPaths: Array();
	Array of String is historyBack: Array();
	Array of String is historyForward: Array();
	FilePinnedLocations is pinned: FilePinnedLocations();

	String is statusMessage: '';
	Boolean is newFolderOpen: false;
	String is overwritePendingPath: '';

	MenuContext is contextMenu: MenuContext();
	ScrapButton is backBtn: ScrapButton();
	ScrapButton is fwdBtn: ScrapButton();
	ScrapButton is upBtn: ScrapButton();
	TextInput is pathInput: TextInput();
	ScrapButton is newFolderBtn: ScrapButton();
	ScrapButton is hiddenBtn: ScrapButton();
	FilePinnedPane is pinnedPane: FilePinnedPane();
	FileListPane is listPane: FileListPane();
	TextInput is newFolderInput: TextInput();
	TextInput is nameInput: TextInput();
	SelectDropdown is filterDropdown: SelectDropdown();
	ScrapButton is cancelBtn: ScrapButton();
	ScrapButton is confirmBtn: ScrapButton();
	SewNode is rootNode: SewNode();

	replace Function is init(
		String is title: 'Open File',
		BoolEmitter is open: BoolEmitter(initial: false),
		BoolEmitter is saveMode: BoolEmitter(initial: false),
		BoolEmitter is directoryMode: BoolEmitter(initial: false),
		TextEmitter is dialogTitle: TextEmitter(initial: ''),
		TextEmitter is suggestedName: TextEmitter(initial: ''),
		Boolean is allowMultiple: false,
		String is initialDir: '.',
		Array of String is filters: Array(),
		String is defaultExt: '',
		Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT),
		Scale is scale: Scale(factor: 1.0),
		Float is widthPt: 700.0,
		Float is heightPt: 480.0,
		Function is onSelect: local Function(Array of String is _paths){},
		Function is onCancel: local Function(){}
	){
		:title: title;
		:open: open;
		:saveMode: saveMode;
		:directoryMode: directoryMode;
		:dialogTitle: dialogTitle;
		:suggestedName: suggestedName;
		:allowMultiple: allowMultiple;
		:initialDir: :resolveDir(dirPath: initialDir);
		:curDir: :initialDir;
		:filters: filters;
		:defaultExt: defaultExt;
		:theme: theme;
		:scale: scale;
		:widthPt: widthPt;
		:heightPt: heightPt;
		:onSelect: onSelect;
		:onCancel: onCancel;
		:pinned: FilePinnedLocations();
		:pinned:load();
		:selectedPaths: Array();
		:historyBack: Array();
		:historyForward: Array();
		:initWidgets();
	}

	local Function of String is resolveDir(String is dirPath){
		if({ dirPath == '.' || dirPath == '' }, {
			local String is pwd: Process():getEnv(key: 'PWD', default: '');
			if({ pwd != '' && Dir():isDir(path: pwd) }, { return pwd; });
			return '.';
		});
		return dirPath;
	}

	local Function of String is joinPath(String is dir, String is name){
		if({ dir == '' || dir == '.' }, { return name; });
		local Int is len: dir:length();
		if({ dir:byteAt(index: len - 1) == 47 }, { return dir . name; });
		return dir . '/' . name;
	}

	local Function of String is parentDir(String is dir){
		if({ dir == '' || dir == '.' }, { return '..'; });
		if({ dir == '..' }, { return '../..'; });
		if({ dir == '/' }, { return '/'; });
		local Int is len: dir:length();
		if({ len >= 3 && dir:substring(start: len - 3, end: len) == '/..' }, {
			return dir . '/..';
		});
		local Int is i: len - 1;
		while({ i > 0 && dir:byteAt(index: i) == 47 }, { i: i - 1; });
		while({ i > 0 && dir:byteAt(index: i) != 47 }, { i: i - 1; });
		if({ i == 0 }, {
			if({ dir:byteAt(index: 0) == 47 }, { return '/'; });
			return '.';
		});
		return dir:substring(start: 0, end: i);
	}

	local Function of String is dirLabelOf(String is p){
		if({ p == '' || p == '/' }, { return '/'; });
		local Int is len: p:length();
		local Int is i: len - 1;
		while({ i > 0 && p:byteAt(index: i) == 47 }, { i: i - 1; });
		local Int is endIdx: i + 1;
		while({ i >= 0 && p:byteAt(index: i) != 47 }, { i: i - 1; });
		if({ i + 1 < endIdx }, { return p:substring(start: i + 1, end: endIdx); });
		return p;
	}

	local Function is initWidgets(){
		:contextMenu: MenuContext();
		:backBtn: ScrapButton(
			label: '<',
			minWidthPt: 30.0,
			tooltip: 'Back',
			enabled: false,
			onClick: local Function(){ :goBack(); }
		);
		:fwdBtn: ScrapButton(
			label: '>',
			minWidthPt: 30.0,
			tooltip: 'Forward',
			enabled: false,
			onClick: local Function(){ :goForward(); }
		);
		:upBtn: ScrapButton(
			label: 'Up',
			minWidthPt: 42.0,
			tooltip: 'Parent directory',
			onClick: local Function(){ :navigateTo(dirPath: :parentDir(dir: curDir), recordHistory: true); }
		);
		:pathInput: TextInput(
			text: curDir,
			placeholder: 'Directory path...',
			expand: true,
			onSubmit: local Function(String is val){
				if({ val != '' && Dir():isDir(path: val) }, {
					:navigateTo(dirPath: val, recordHistory: true);
				}, {
					:setStatus(msg: 'Directory not found: ' . val);
				});
			}
		);
		:newFolderBtn: ScrapButton(
			label: 'New Folder',
			minWidthPt: 86.0,
			tooltip: 'Create a new folder in the current directory',
			onClick: local Function(){ :openNewFolderPrompt(); }
		);
		:hiddenBtn: ScrapButton(
			label: 'Hidden',
			minWidthPt: 64.0,
			selected: showHidden,
			tooltip: 'Show hidden dotfiles',
			onClick: local Function(){
				:showHidden: !showHidden;
				hiddenBtn:setSelected(next: showHidden);
				:loadDirectory(dirPath: curDir);
			}
		);
		:pinnedPane: FilePinnedPane(
			pinned: pinned,
			contextMenu: contextMenu,
			onSelectPin: local Function(String is p){
				if({ Dir():isDir(path: p) }, {
					:navigateTo(dirPath: p, recordHistory: true);
				}, {
					:setStatus(msg: 'Pinned directory not found: ' . p);
				});
			},
			onPinnedChanged: local Function(){
				:isDirty: true;
			}
		);
		:listPane: FileListPane(
			onSelectionChanged: local Function(String is nextName, Array of String is paths){
				:selectedPaths: paths;
				if({ nextName != '' || !saveMode:current() }, {
					:fileName: nextName;
					nameInput:setText(next: nextName);
				});
				:overwritePendingPath: '';
				:statusMessage: '';
				:syncConfirmButton();
				:isDirty: true;
			},
			onOpenDir: local Function(String is fullPath){
				:navigateTo(dirPath: fullPath, recordHistory: true);
			},
			onActivateFile: local Function(String is _fullPath){
				:finishOpen();
			},
			onGoUp: local Function(){
				:navigateTo(dirPath: :parentDir(dir: curDir), recordHistory: true);
			},
			onSortChanged: local Function(Int is _col, Boolean is _asc){
				:loadDirectory(dirPath: curDir);
			}
		);
		:newFolderInput: TextInput(
			text: '',
			placeholder: 'New folder name...',
			expand: true,
			onSubmit: local Function(String is _val){ :confirmNewFolder(); }
		);
		:nameInput: TextInput(
			text: fileName,
			placeholder: 'File name...',
			expand: true,
			onChange: local Function(String is next){
				:fileName: next;
				if({ !saveMode:current() }, {
					:selectedPaths: Array();
				});
				:overwritePendingPath: '';
				:statusMessage: '';
				:syncConfirmButton();
			},
			onSubmit: local Function(String is _val){
				if({ :canConfirm() }, { :finishOpen(); });
			}
		);
		local Array of String is filterOpts: Array(['All Files']);
		local Int is fi: 0;
		while({ fi < filters:length() }, {
			filterOpts:add(item: filters:get(index: fi));
			fi: fi + 1;
		});
		:filterDropdown: SelectDropdown(
			options: filterOpts,
			selectedIndex: 0,
			minWidthPt: 110.0,
			onSelect: local Function(Int is idx, String is _val){
				:activeFilterIdx: idx;
				:loadDirectory(dirPath: curDir);
			}
		);
		:cancelBtn: ScrapButton(
			label: 'Cancel',
			minWidthPt: 86.0,
			onClick: local Function(){ :finishCancel(); }
		);
		:confirmBtn: ScrapButton(
			label: 'Open',
			minWidthPt: 86.0,
			selected: true,
			onClick: local Function(){ :finishOpen(); }
		);
		:rebuildContent();
	}

	local Function is setStatus(String is msg){
		:statusMessage: msg;
		:rebuildContent();
	}

	local Function is setFocusTarget(SewNode is target){
		local Array of SewNode is focusables: Array();
		rootNode:collectFocusables(out: focusables);
		local Int is i: 0;
		while({ i < focusables:length() }, {
			local SewNode is f: focusables:get(index: i);
			f:setFocused(next: f == target);
			i: i + 1;
		});
	}

	local Function of Int is cursorKindOf(CursorShape is shape){
		if({ shape == CursorShape:POINTER }, { return 1; });
		if({ shape == CursorShape:TEXT }, { return 2; });
		if({ shape == CursorShape:EW_RESIZE }, { return 3; });
		if({ shape == CursorShape:NS_RESIZE }, { return 4; });
		return 0;
	}

	local Function is openNewFolderPrompt(){
		:newFolderOpen: true;
		:overwritePendingPath: '';
		:statusMessage: '';
		newFolderInput:setText(next: '');
		:rebuildContent();
		:setFocusTarget(target: newFolderInput);
	}

	local Function is closeNewFolderPrompt(){
		if({ !newFolderOpen }, { return; });
		:newFolderOpen: false;
		:rebuildContent();
	}

	local Function is confirmNewFolder(){
		local String is folderName: newFolderInput:text;
		if({ folderName == '' || folderName == '.' || folderName == '..' }, {
			:setStatus(msg: 'Enter a valid folder name.');
			return;
		});
		local String is target: :joinPath(dir: curDir, name: folderName);
		if({ Dir():isDir(path: target) }, {
			:newFolderOpen: false;
			:navigateTo(dirPath: target, recordHistory: true);
			return;
		});
		if({ Dir():makeDir(path: target) }, {
			:newFolderOpen: false;
			:navigateTo(dirPath: target, recordHistory: true);
		}, {
			:setStatus(msg: 'Could not create folder: ' . folderName);
		});
	}

	local Function is rebuildContent(){
		local Row is topBar: Row(
			children: Array([
				backBtn as SewNode,
				fwdBtn as SewNode,
				upBtn as SewNode,
				pathInput as SewNode,
				newFolderBtn as SewNode,
				hiddenBtn as SewNode
			]),
			flexFlags: Array([false, false, false, true, false, false]),
			gapPt: 6.0
		);

		local Row is bodySplit: Row(
			children: Array([pinnedPane as SewNode, listPane as SewNode]),
			flexFlags: Array([false, true]),
			gapPt: 0.0
		);

		local Array of SewNode is colItems: Array([
			Padding(padPt: 8.0, child: topBar) as SewNode,
			bodySplit as SewNode
		]);
		local Array of Boolean is colFlex: Array([false, true]);

		if({ newFolderOpen }, {
			local Row is nfRow: Row(
				children: Array([
					Label(text: 'New Folder:') as SewNode,
					newFolderInput as SewNode,
					ScrapButton(
						label: 'Create',
						selected: true,
						minWidthPt: 74.0,
						onClick: local Function(){ :confirmNewFolder(); }
					) as SewNode,
					ScrapButton(
						label: 'Cancel',
						minWidthPt: 70.0,
						onClick: local Function(){ :closeNewFolderPrompt(); }
					) as SewNode
				]),
				flexFlags: Array([false, true, false, false]),
				gapPt: 8.0
			);
			colItems:add(item: Padding(left: scale:px(pt: 10.0), right: scale:px(pt: 10.0), top: scale:px(pt: 4.0), bottom: scale:px(pt: 4.0), child: nfRow) as SewNode);
			colFlex:add(item: false);
		});

		if({ overwritePendingPath != '' }, {
			local Row is owRow: Row(
				children: Array([
					Label(text: 'File already exists. Overwrite "' . :dirLabelOf(p: overwritePendingPath) . '"?') as SewNode,
					SewNode(),
					ScrapButton(
						label: 'Overwrite',
						selected: true,
						minWidthPt: 88.0,
						onClick: local Function(){
							local String is confirmed: overwritePendingPath;
							:overwritePendingPath: '';
							:completeWithPaths(paths: Array([confirmed]));
						}
					) as SewNode,
					ScrapButton(
						label: 'Cancel',
						minWidthPt: 70.0,
						onClick: local Function(){
							:overwritePendingPath: '';
							:rebuildContent();
						}
					) as SewNode
				]),
				flexFlags: Array([false, true, false, false]),
				gapPt: 8.0
			);
			colItems:add(item: Padding(left: scale:px(pt: 10.0), right: scale:px(pt: 10.0), top: scale:px(pt: 4.0), bottom: scale:px(pt: 4.0), child: owRow) as SewNode);
			colFlex:add(item: false);
		});

		if({ statusMessage != '' }, {
			colItems:add(item: Padding(
				left: scale:px(pt: 10.0),
				right: scale:px(pt: 10.0),
				top: scale:px(pt: 4.0),
				bottom: scale:px(pt: 2.0),
				child: Label(text: statusMessage, muted: true)
			) as SewNode);
			colFlex:add(item: false);
		});

		local Array of SewNode is nameRowItems: Array([
			Label(text: 'Name:') as SewNode,
			nameInput as SewNode
		]);
		local Array of Boolean is nameRowFlex: Array([false, true]);
		if({ filters:length() > 0 && !directoryMode:current() }, {
			nameRowItems:add(item: filterDropdown as SewNode);
			nameRowFlex:add(item: false);
		});
		local Row is nameRow: Row(children: nameRowItems, flexFlags: nameRowFlex, gapPt: 8.0);

		local String is selHint: if({ selectedPaths:length() > 1 }, {
			(selectedPaths:length() as String) . ' files selected'
		}, { '' });
		local Row is btnRow: Row(
			children: Array([
				Label(text: selHint, muted: true) as SewNode,
				SewNode(),
				cancelBtn as SewNode,
				confirmBtn as SewNode
			]),
			flexFlags: Array([false, true, false, false]),
			gapPt: 8.0
		);

		local Column is footerCol: Column(
			children: Array([nameRow as SewNode, btnRow as SewNode]),
			flexFlags: Array([false, false]),
			gapPt: 8.0
		);
		colItems:add(item: Padding(padPt: 10.0, child: footerCol) as SewNode);
		colFlex:add(item: false);

		local Column is mainCol: Column(children: colItems, flexFlags: colFlex, gapPt: 0.0);
		:rootNode: ZStack(children: Array([
			ScrapPanel() as SewNode,
			mainCol as SewNode,
			contextMenu as SewNode
		]));
		rootNode:applyTheme(theme: theme);
		rootNode:setScale(scale: scale);
		rootNode:bindDirty(cb: local Function(){ :isDirty: true; });
		:syncNavButtons();
		:syncConfirmButton();
		:layoutDirty: true;
		:isDirty: true;
	}

	local Function is syncNavButtons(){
		backBtn:setEnabled(next: historyBack:length() > 0);
		fwdBtn:setEnabled(next: historyForward:length() > 0);
	}

	local Function is syncConfirmButton(){
		local String is okLabel: if({ directoryMode:current() }, { 'Select' }, { if({ saveMode:current() }, { 'Save' }, { 'Open' }) });
		confirmBtn:setLabel(next: okLabel);
		confirmBtn:setEnabled(next: :canConfirm());
	}

	local Function of Boolean is canConfirm(){
		if({ directoryMode:current() }, { return true; });
		if({ saveMode:current() }, { return fileName != ''; });
		return fileName != '' || selectedPaths:length() > 0;
	}

	local Function of Boolean is matchesFilter(String is name){
		if({ filters:length() == 0 || activeFilterIdx <= 0 }, { return true; });
		local Int is fIdx: activeFilterIdx - 1;
		if({ fIdx < 0 || fIdx >= filters:length() }, { return true; });
		local String is pat: filters:get(index: fIdx):toLower();
		if({ pat == '*' || pat == '*.*' || pat == 'all files' }, { return true; });
		local String is ext: if({ pat:startsWith(prefix: '*') }, { pat:substring(start: 1, end: pat:length()) }, { pat });
		return name:toLower():endsWith(suffix: ext);
	}

	local Function of Boolean is entryLess(
		String is aName, Int is aSize,
		String is bName, Int is bSize,
		Int is col, Boolean is asc
	){
		local Int is cmp: 0;
		if({ col == 2 }, {
			cmp: if({ aSize < bSize }, { -1 }, { if({ aSize > bSize }, { 1 }, { 0 }) });
		}, {
			local String is aKey: aName:toLower();
			local String is bKey: bName:toLower();
			if({ col == 1 }, {
				aKey: :extLower(name: aName);
				bKey: :extLower(name: bName);
			});
			cmp: if({ aKey < bKey }, { -1 }, { if({ aKey > bKey }, { 1 }, { 0 }) });
		});
		if({ cmp == 0 }, {
			local String is al: aName:toLower();
			local String is bl: bName:toLower();
			cmp: if({ al < bl }, { -1 }, { if({ al > bl }, { 1 }, { 0 }) });
		});
		return if({ asc }, { cmp < 0 }, { cmp > 0 });
	}

	local Function of String is extLower(String is name){
		local Int is i: name:length() - 1;
		while({ i > 0 }, {
			if({ name:byteAt(index: i) == 46 }, {
				return name:substring(start: i + 1, end: name:length()):toLower();
			});
			i: i - 1;
		});
		return '';
	}

	local Function is sortParallel(Array of String is names, Array of Int is sizes, Int is col, Boolean is asc){
		local Int is n: names:length();
		local Int is i: 1;
		while({ i < n }, {
			local String is kName: names:get(index: i);
			local Int is kSize: sizes:get(index: i);
			local Int is j: i - 1;
			while({ j >= 0 && :entryLess(aName: kName, aSize: kSize, bName: names:get(index: j), bSize: sizes:get(index: j), col: col, asc: asc) }, {
				names:set(index: j + 1, item: names:get(index: j));
				sizes:set(index: j + 1, item: sizes:get(index: j));
				j: j - 1;
			});
			names:set(index: j + 1, item: kName);
			sizes:set(index: j + 1, item: kSize);
			i: i + 1;
		});
	}

	local Function is navigateTo(String is dirPath, Boolean is recordHistory){
		if({ dirPath == '' || !Dir():isDir(path: dirPath) }, {
			:setStatus(msg: 'Directory not found: ' . dirPath);
			return;
		});
		if({ recordHistory && dirPath != curDir }, {
			historyBack:add(item: curDir);
			:historyForward: Array();
		});
		:loadDirectory(dirPath: dirPath);
	}

	local Function is goBack(){
		if({ historyBack:length() == 0 }, { return; });
		local Int is last: historyBack:length() - 1;
		local String is prev: historyBack:get(index: last);
		historyBack:removeAt(index: last);
		historyForward:add(item: curDir);
		:loadDirectory(dirPath: prev);
	}

	local Function is goForward(){
		if({ historyForward:length() == 0 }, { return; });
		local Int is last: historyForward:length() - 1;
		local String is next: historyForward:get(index: last);
		historyForward:removeAt(index: last);
		historyBack:add(item: curDir);
		:loadDirectory(dirPath: next);
	}

	local Function is loadDirectory(String is dirPath){
		local Dir is d: Dir();
		local Array of String is raw: d:dirList(path: dirPath);
		local Array of String is dirs: Array();
		local Array of Int is dirSizes: Array();
		local Array of String is files: Array();
		local Array of Int is fileSizes: Array();

		local Int is i: 0;
		while({ i < raw:length() }, {
			local String is name: raw:get(index: i);
			local Boolean is isDot: name:length() > 0 && name:byteAt(index: 0) == 46;
			local Boolean is visible: showHidden || !isDot;
			if({ name != '.' && name != '..' && visible }, {
				local String is full: :joinPath(dir: dirPath, name: name);
				if({ d:isDir(path: full) }, {
					dirs:add(item: name);
					dirSizes:add(item: -1);
				}, {
					if({ :matchesFilter(name: name) }, {
						files:add(item: name);
						fileSizes:add(item: d:fileSize(path: full));
					});
				});
			});
			i: i + 1;
		});

		:sortParallel(names: dirs, sizes: dirSizes, col: listPane:sortColumn, asc: listPane:sortAscending);
		:sortParallel(names: files, sizes: fileSizes, col: listPane:sortColumn, asc: listPane:sortAscending);

		local Array of String is outNames: Array();
		local Array of Boolean is outIsDir: Array();
		local Array of Int is outSizes: Array();
		i: 0;
		while({ i < dirs:length() }, {
			outNames:add(item: dirs:get(index: i));
			outIsDir:add(item: true);
			outSizes:add(item: -1);
			i: i + 1;
		});
		i: 0;
		while({ i < files:length() }, {
			outNames:add(item: files:get(index: i));
			outIsDir:add(item: false);
			outSizes:add(item: fileSizes:get(index: i));
			i: i + 1;
		});

		:curDir: dirPath;
		pathInput:setText(next: dirPath);
		pinnedPane:setCurDir(path: dirPath);
		if({ directoryMode:current() }, {
			:fileName: :dirLabelOf(p: dirPath);
			nameInput:setText(next: fileName);
		});
		if({ !allowMultiple }, {
			:selectedPaths: Array();
		});
		:overwritePendingPath: '';
		:statusMessage: '';
		listPane:setMode(directoryMode: directoryMode:current(), saveMode: saveMode:current(), allowMultiple: allowMultiple);
		listPane:setEntries(curDir: dirPath, names: outNames, isDirs: outIsDir, sizes: outSizes);
		:syncNavButtons();
		:syncConfirmButton();
		:isDirty: true;
	}

	Function is applyTheme(Theme is theme){
		:theme: theme;
		rootNode:applyTheme(theme: theme);
		:layoutDirty: true;
		:isDirty: true;
	}

	Function is setScale(Scale is scale){
		:scale: scale;
		rootNode:setScale(scale: scale);
		:layoutDirty: true;
		:isDirty: true;
	}

	local Function is paintDialog(){
		local Int is w: win:width();
		local Int is h: win:height();
		if({ w <= 0 || h <= 0 }, { return; });
		if({ w != lastW || h != lastH }, {
			canvas:resize(width: w, height: h);
			:layoutDirty: true;
		});
		paintCtx:rebind(canvas: canvas);
		local DrawContext is ctx: paintCtx;

		if({ layoutDirty }, {
			rootNode:applyTheme(theme: theme);
			rootNode:setScale(scale: scale);
			rootNode:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
			rootNode:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));
			:layoutDirty: false;
		});
		rootNode:paint(ctx: ctx);
		rootNode:paintOverlay(ctx: ctx);

		if({ listPane:isDraggingFolder && listPane:dragFolderName != '' }, {
			local Int is fpx: scale:px(pt: theme:scaledTextPt(defaultPt: 14.0));
			local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
			local Int is dx: win:pointerX() + 10;
			local Int is dy: win:pointerY() + 10;
			local Int is dw: ctx:measureTextWidth(text: listPane:dragFolderName, pixelHeight: fpx) + scale:px(pt: 16.0);
			local Int is dh: scale:px(pt: 24.0);
			ctx:fillRoundRect(x: dx, y: dy, w: dw, h: dh, radius: 4, color: theme:menuBg);
			ctx:strokeRoundRect(x: dx, y: dy, w: dw, h: dh, radius: 4, color: theme:textAccent);
			ctx:drawText(x: dx + scale:px(pt: 8.0), y: dy + (dh - th) / 2, text: listPane:dragFolderName, color: theme:textPrimary, pixelHeight: fpx);
		});

		if({ activeTooltip != '' && lastPtrX >= 0 && lastPtrY >= 0 }, {
			Tooltip:shared:paint(ctx: ctx, theme: theme, scale: scale, text: activeTooltip, ptrX: lastPtrX, ptrY: lastPtrY, winW: w, winH: h);
		});

		win:present(canvas: canvas);
		:lastW: w;
		:lastH: h;
		:isDirty: false;
	}

	local Function is bindTextBridge(){
		TextEditBridge:shared:bindHost(
			onWrite: local Function(String is txt){ win:setClipboard(text: txt); },
			onRead: local Function of String(){ return win:getClipboard(); },
			onOpenMenu: local Function(Int is mx, Int is my, Array of MenuItemConfig is items){
				contextMenu:open(x: mx, y: my, items: items);
				:isDirty: true;
			},
			isMenuOpen: local Function of Boolean(){ return contextMenu:isOpen; }
		);
	}

	local Function is openWindow(){
		if({ isShown }, { return; });
		local String is effTitle: if({ dialogTitle:current() != '' }, { dialogTitle:current() }, { title });
		:fileName: if({ saveMode:current() }, { suggestedName:current() }, { '' });
		:historyBack: Array();
		:historyForward: Array();
		:newFolderOpen: false;
		:overwritePendingPath: '';
		:statusMessage: '';
		nameInput:setText(next: fileName);
		:win: SuitWindow(
			title: effTitle,
			width: scale:px(pt: widthPt),
			height: scale:px(pt: heightPt),
			decorated: true,
			useVulkan: false
		);
		if({ !win:open() }, {
			open:emit(value: false);
			local Function is ccb: onCancel;
			ccb();
			return;
		});
		win:setMinSize(minW: scale:px(pt: 500.0), minH: scale:px(pt: 340.0));
		:canvas: SuitCanvas(width: win:width(), height: win:height());
		:isShown: true;
		:lastPtrX: -1;
		:lastPtrY: -1;
		:wasPtrDown: false;
		:activeTooltip: '';
		:bindTextBridge();
		:rebuildContent();
		:loadDirectory(dirPath: initialDir);
		if({ saveMode:current() }, {
			:setFocusTarget(target: nameInput);
		}, {
			:setFocusTarget(target: listPane);
		});
		:paintDialog();
	}

	Function is closeWindow(){
		if({ !isShown }, { return; });
		:isShown: false;
		contextMenu:close();
		canvas:dispose();
		win:close();
	}

	local Function is finishCancel(){
		:closeWindow();
		open:emit(value: false);
		local Function is ccb: onCancel;
		ccb();
	}

	local Function is completeWithPaths(Array of String is paths){
		:closeWindow();
		open:emit(value: false);
		local Function is scb: onSelect;
		scb(paths);
	}

	local Function is finishOpen(){
		if({ directoryMode:current() }, {
			local String is chosenDir: curDir;
			local Int is srow: listPane:selectedRow;
			if({ srow >= 0 && srow < listPane:entryIsDir:length() && listPane:entryIsDir:get(index: srow) }, {
				chosenDir: :joinPath(dir: curDir, name: listPane:entryNames:get(index: srow));
			});
			:completeWithPaths(paths: Array([chosenDir]));
			return;
		});

		if({ saveMode:current() }, {
			if({ fileName == '' }, { return; });
			local String is saveName: fileName;
			if({ defaultExt != '' && !saveName:contains(needle: '.') }, {
				local String is dotExt: if({ defaultExt:startsWith(prefix: '.') }, { defaultExt }, { '.' . defaultExt });
				saveName: saveName . dotExt;
			});
			local String is target: if({ saveName:byteAt(index: 0) == 47 }, { saveName }, { :joinPath(dir: curDir, name: saveName) });
			if({ fileExists(path: target) && overwritePendingPath != target }, {
				:overwritePendingPath: target;
				:rebuildContent();
				return;
			});
			:completeWithPaths(paths: Array([target]));
			return;
		});

		local Array of String is chosen: selectedPaths;
		if({ chosen:length() == 0 }, {
			if({ fileName == '' }, { return; });
			local String is resolved: if({ fileName:byteAt(index: 0) == 47 }, { fileName }, { :joinPath(dir: curDir, name: fileName) });
			if({ Dir():isDir(path: resolved) }, {
				:navigateTo(dirPath: resolved, recordHistory: true);
				return;
			});
			if({ !fileExists(path: resolved) }, {
				:setStatus(msg: 'File does not exist: ' . fileName);
				return;
			});
			chosen: Array([resolved]);
		});
		:completeWithPaths(paths: chosen);
	}

	## Polled once per frame by `ToolkitContainer:run`. Returns `true` when activity or redraw occurred.
	Function of Boolean is poll(){
		local Boolean is wantOpen: open:current();
		if({ wantOpen && !isShown }, {
			:openWindow();
			return true;
		});
		if({ !wantOpen && isShown }, {
			:closeWindow();
			return true;
		});
		if({ !isShown }, { return false; });

		if({ !win:pollTimeout(timeoutMs: 0) }, {
			:finishCancel();
			return true;
		});

		local Boolean is active: isDirty;
		if({ win:width() != lastW || win:height() != lastH }, {
			:layoutDirty: true;
			:isDirty: true;
			active: true;
		});
		if({ isDirty }, {
			:paintDialog();
		});

		local Int is curMods: win:mods();
		local Int is key: win:nextKey();
		while({ key != 0 }, {
			active: true;
			if({ key == KeyCode:ESC }, {
				if({ contextMenu:isOpen }, {
					contextMenu:close();
					:isDirty: true;
				}, {
				if({ newFolderOpen }, {
					:closeNewFolderPrompt();
				}, {
				if({ overwritePendingPath != '' }, {
					:overwritePendingPath: '';
					:rebuildContent();
				}, {
					:finishCancel();
					return true;
				}); }); });
			}, {
			if({ key == KeyCode:TAB }, {
				local Array of SewNode is focusables: Array();
				rootNode:collectFocusables(out: focusables);
				if({ FocusNav:shared:stepTab(focusables: focusables, reverse: KeyMod:hasShift(mods: curMods)) }, {
					:isDirty: true;
				});
			}, {
				:bindTextBridge();
				if({ rootNode:onKey(key: key, mods: curMods) }, {
					:isDirty: true;
				});
			}); });
			key: win:nextKey();
		});

		local Int is cp: win:nextChar();
		while({ cp != 0 }, {
			active: true;
			if({ cp >= 32 }, {
				if({ rootNode:onText(ch: String:fromCodePoint(code: cp), mods: curMods) }, {
					:isDirty: true;
				});
			});
			cp: win:nextChar();
		});

		local Int is sy: win:pollScrollY();
		if({ sy != 0 }, {
			active: true;
			if({ rootNode:onScroll(deltaY: sy) }, {
				:isDirty: true;
			});
		});

		local Boolean is ptrDown: win:pointerDown();
		local Int is px: win:pointerX();
		local Int is py: win:pointerY();
		if({ ptrDown && !wasPtrDown }, {
			active: true;
			if({ rootNode:onPointerDrag(x: px, y: py, mods: curMods) }, {
				:isDirty: true;
			});
		});
		if({ px != lastPtrX || py != lastPtrY }, {
			:lastPtrX: px;
			:lastPtrY: py;
			active: true;
			if({ ptrDown }, {
				if({ rootNode:onOverlayPointerDrag(x: px, y: py, mods: curMods) }, {
					:isDirty: true;
				}, {
				if({ rootNode:onPointerDrag(x: px, y: py, mods: curMods) }, {
					:isDirty: true;
				}); });
				if({ listPane:isDraggingFolder }, {
					pinnedPane:setDragOver(over: pinnedPane:hasPoint(x: px, y: py));
					:isDirty: true;
				});
			});
			if({ rootNode:onOverlayPointerMove(x: px, y: py) }, {
				:isDirty: true;
			}, {
			if({ rootNode:onPointerMove(x: px, y: py) }, {
				:isDirty: true;
			}); });
			win:setCursor(kind: :cursorKindOf(shape: rootNode:cursorAt(x: px, y: py)));
			local String is nextTip: rootNode:tooltipAt(x: px, y: py);
			if({ nextTip != activeTooltip }, {
				:activeTooltip: nextTip;
				:isDirty: true;
			});
		});
		if({ !ptrDown && wasPtrDown }, {
			active: true;
			if({ listPane:isDraggingFolder && pinnedPane:hasPoint(x: px, y: py) }, {
				if({ pinned:add(name: listPane:dragFolderName, path: listPane:dragFolderPath) }, {
					pinned:save();
				});
			});
			pinnedPane:setDragOver(over: false);
			if({ rootNode:onOverlayPointerUp(x: px, y: py) }, {
				:isDirty: true;
			}, {
			if({ rootNode:onPointerUp(x: px, y: py) }, {
				:isDirty: true;
			}); });
		});
		:wasPtrDown: ptrDown;

		if({ win:pollRightClick() }, {
			active: true;
			local Int is rcx: win:rightClickX();
			local Int is rcy: win:rightClickY();
			:bindTextBridge();
			if({ pinnedPane:hasPoint(x: rcx, y: rcy) }, {
				if({ pinnedPane:openContextMenuAt(x: rcx, y: rcy) }, {
					:isDirty: true;
				});
			});
		});

		if({ win:pollClick() }, {
			active: true;
			local Int is cx: win:clickX();
			local Int is cy: win:clickY();
			if({ rootNode:closePopupsOutside(x: cx, y: cy) }, {
				:isDirty: true;
			});
			if({ rootNode:onOverlayPointerClickMod(x: cx, y: cy, mods: curMods) }, {
				:isDirty: true;
			}, {
			if({ rootNode:onPointerClickMod(x: cx, y: cy, mods: curMods) }, {
				:isDirty: true;
			}); });
			local Array of SewNode is focusables: Array();
			rootNode:collectFocusables(out: focusables);
			if({ FocusNav:shared:syncClick(focusables: focusables, x: cx, y: cy) }, {
				:isDirty: true;
			});
		});

		if({ win:width() != lastW || win:height() != lastH }, {
			:layoutDirty: true;
			:isDirty: true;
			active: true;
		});

		if({ isDirty }, {
			:paintDialog();
			active: true;
		});
		return active;
	}

	Function is dispose(){
		signalBag:clear();
		:closeWindow();
	}
}
