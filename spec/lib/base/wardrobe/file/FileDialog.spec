#! Package base:wardrobe
#! Reusable non-blocking file picker dialog built on `base:sew` and `base:scrap` widgets.
#! Supports Open/Save/Directory modes, Unicode Back/Forward/Up navigation history,
#! autocompleting Path (with Unicode reset icon) and Name inputs, equal-width New Folder/Hidden
#! toolbar buttons, a Pinned favorites sidebar (buttons, drag-to-pin, right-click Pin/Remove),
#! an enhanced `TableView` datagrid with `ScrapButton` folder cells, single-click select /
#! double-click open, optional file-type filters, and Save overwrite confirmation.

Class is FileDialog{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	merge [[String]] is using: [
		['base', 'sys', [Dir, as File(), Process, Time]],
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter, SignalBag]],
		['base', 'suit', [SuitWindow, SuitCanvas, KeyCode, KeyMod]],
		['base', 'sew', [SewNode, FocusNav, CursorShape, Constraints, Rect, Scale, Pt, Column, Row, Padding, ZStack, HAlign]],
		['base', 'sew', 'grid', [GridFlexH, GridFlexPanel]],
		['base', 'fabric', [Theme, ThemePreset, DrawContext]],
		['base', 'scrap', [ScrapPanel, ScrapButton, TextInput, Label, SelectDropdown, TableView, Tooltip, TextEditBridge, Dialog, DialogButton]],
		['base', 'scrap', 'text', TextScrap],
		['base', 'scrap', 'menu', [MenuItemConfig, MenuContext]],
		['base', 'wardrobe', 'file', [FilePinnedLocations, FilePinnedPane]]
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
	Float is widthPt: 580.0;
	Float is heightPt: 380.0;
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
	Array of String is entryNames: Array();
	Array of Boolean is entryIsDir: Array();
	Array of Int is entrySizes: Array();
	Array of String is selectedPaths: Array();
	Int is sortColumn: 0;
	Boolean is sortAscending: true;
	Boolean is userSorted: false;
	Array of String is historyBack: Array();
	Array of String is historyForward: Array();
	FilePinnedLocations is pinned: FilePinnedLocations();

	String is statusMessage: '';
	Boolean is newFolderOpen: false;
	String is overwritePendingPath: '';
	Dialog is overwriteDialog: Dialog();
	BoolEmitter is overwriteDialogOpen: BoolEmitter(initial: false);

	Int is dragRowCandidate: -1;
	Int is dragStartX: 0;
	Int is dragStartY: 0;
	Boolean is isDraggingFolder: false;
	String is dragFolderName: '';
	String is dragFolderPath: '';
	Time is dirClickClock: Time();
	Int is lastDirClickRow: -1;
	Int is lastDirClickMs: 0;

	MenuContext is contextMenu: MenuContext();
	ScrapButton is backBtn: ScrapButton();
	ScrapButton is fwdBtn: ScrapButton();
	ScrapButton is upBtn: ScrapButton();
	TextInput is pathInput: TextInput();
	ScrapButton is newFolderBtn: ScrapButton();
	ScrapButton is hiddenBtn: ScrapButton();
	FilePinnedPane is pinnedPane: FilePinnedPane();
	TableView is fileGrid: TableView();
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
		Float is widthPt: 580.0,
		Float is heightPt: 380.0,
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
		:entryNames: Array();
		:entryIsDir: Array();
		:entrySizes: Array();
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

	local Function of String is fileExtension(String is name){
		local Int is len: name:length();
		local Int is i: len - 1;
		while({ i > 0 }, {
			if({ name:byteAt(index: i) == 46 }, {
				if({ i + 1 < len }, {
					return name:substring(start: i + 1, end: len):toUpper();
				});
				return 'File';
			});
			i: i - 1;
		});
		return 'File';
	}

	local Function of String is formatSize(Int is bytes){
		if({ bytes < 0 }, { return ''; });
		if({ bytes < 1024 }, { return (bytes as String) . ' B'; });
		local Int is kb10: (bytes * 10) / 1024;
		if({ kb10 < 10240 }, {
			local Int is whole: kb10 / 10;
			local Int is frac: kb10 - whole * 10;
			return (whole as String) . '.' . (frac as String) . ' KB';
		});
		local Int is mb10: (bytes * 10) / (1024 * 1024);
		if({ mb10 < 10240 }, {
			local Int is whole: mb10 / 10;
			local Int is frac: mb10 - whole * 10;
			return (whole as String) . '.' . (frac as String) . ' MB';
		});
		local Int is gb10: (bytes * 10) / (1024 * 1024 * 1024);
		local Int is whole: gb10 / 10;
		local Int is frac: gb10 - whole * 10;
		return (whole as String) . '.' . (frac as String) . ' GB';
	}

	local Function of String is resolveDirCaseInsensitive(String is dirPath){
		if({ dirPath == '' }, { return curDir; });
		if({ Dir():isDir(path: dirPath) }, { return dirPath; });
		local Boolean is isAbs: dirPath:byteAt(index: 0) == 47;
		local Array of String is parts: dirPath:split(delimiter: '/');
		local String is cur: if({ isAbs }, { '/' }, { curDir });
		local Dir is d: Dir();
		local Int is pi: 0;
		while({ pi < parts:length() }, {
			local String is seg: parts:get(index: pi);
			if({ seg != '' && seg != '.' }, {
				if({ seg == '..' }, {
					cur: :parentDir(dir: cur);
				}, {
					local String is direct: :joinPath(dir: cur, name: seg);
					if({ d:isDir(path: direct) }, {
						cur: direct;
					}, {
						local Array of String is entries: d:dirList(path: cur);
						local String is lowSeg: seg:toLower();
						local String is matched: '';
						local Int is ei: 0;
						while({ ei < entries:length() && matched == '' }, {
							local String is cand: entries:get(index: ei);
							if({ cand:toLower() == lowSeg }, {
								local String is candFull: :joinPath(dir: cur, name: cand);
								if({ d:isDir(path: candFull) }, { matched: candFull; });
							});
							ei: ei + 1;
						});
						if({ matched == '' }, { return ''; });
						cur: matched;
					});
				});
			});
			pi: pi + 1;
		});
		return if({ d:isDir(path: cur) }, { cur }, { '' });
	}

	local Function of Array of String is pathAutocomplete(String is query){
		local Array of String is out: Array();
		if({ query == '' }, { return out; });
		local Int is slash: -1;
		local Int is i: query:length() - 1;
		while({ i >= 0 }, {
			if({ query:byteAt(index: i) == 47 }, {
				slash: i;
				i: -1;
			}, {
				i: i - 1;
			});
		});
		local String is rawBase: if({ slash < 0 }, { curDir }, {
			if({ slash == 0 }, { '/' }, { query:substring(start: 0, end: slash) })
		});
		local String is baseDir: :resolveDirCaseInsensitive(dirPath: rawBase);
		local String is rawPrefix: if({ slash < 0 }, { query }, { query:substring(start: slash + 1, end: query:length()) });
		local String is prefix: rawPrefix:toLower();
		if({ baseDir == '' || !Dir():isDir(path: baseDir) }, { return out; });
		local Dir is d: Dir();
		local Array of String is raw: d:dirList(path: baseDir);
		local Int is k: 0;
		while({ k < raw:length() }, {
			local String is nm: raw:get(index: k);
			if({ nm != '.' && nm != '..' && (showHidden || !nm:startsWith(prefix: '.')) }, {
				local String is full: :joinPath(dir: baseDir, name: nm);
				if({ d:isDir(path: full) && (prefix == '' || nm:toLower():startsWith(prefix: prefix)) }, {
					out:add(item: full);
				});
			});
			k: k + 1;
		});
		:sortParallel(names: out, isDirs: Array(), sizes: Array(), col: 0, asc: true);
		return out;
	}

	local Function of Array of String is nameAutocomplete(String is query){
		local Array of String is out: Array();
		local String is low: query:toLower();
		local Int is i: 0;
		while({ i < entryNames:length() }, {
			local String is nm: entryNames:get(index: i);
			local Boolean is isD: i < entryIsDir:length() && entryIsDir:get(index: i);
			if({ (!directoryMode:current() || isD) && (low == '' || nm:toLower():startsWith(prefix: low)) }, {
				out:add(item: nm);
			});
			i: i + 1;
		});
		return out;
	}

	local Function is initWidgets(){
		:contextMenu: MenuContext();
		:backBtn: ScrapButton(
			label: String:fromCodePoint(code: 8592),
			compact: true,
			minWidthPt: 18.0,
			heightPt: 18.0,
			tooltip: 'Back',
			enabled: false,
			onClick: local Function(){ :goBack(); }
		);
		:fwdBtn: ScrapButton(
			label: String:fromCodePoint(code: 8594),
			compact: true,
			minWidthPt: 18.0,
			heightPt: 18.0,
			tooltip: 'Forward',
			enabled: false,
			onClick: local Function(){ :goForward(); }
		);
		:upBtn: ScrapButton(
			label: String:fromCodePoint(code: 8593),
			compact: true,
			minWidthPt: 18.0,
			heightPt: 18.0,
			tooltip: 'Parent directory',
			onClick: local Function(){ :navigateTo(dirPath: :parentDir(dir: curDir), recordHistory: true); }
		);
		:pathInput: TextInput(
			text: curDir,
			placeholder: 'Directory path...',
			heightPt: 22.0,
			expand: true,
			rightButtonText: String:fromCodePoint(code: 8634),
			rightButtonTooltip: 'Reset path to current directory',
			onRightButtonClick: local Function(){
				pathInput:setText(next: curDir);
				:statusMessage: '';
				:isDirty: true;
			},
			hasAutocomplete: true,
			autocompleteProvider: local Function of Array of String(String is q){ return :pathAutocomplete(query: q); },
			onAutocompleteSelect: local Function(String is val){
				if({ val != '' && Dir():isDir(path: val) }, {
					:navigateTo(dirPath: val, recordHistory: true);
				});
			},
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
			width: Pt(value: 78.0),
			hasWidth: true,
			heightPt: 22.0,
			padXPt: 6.0,
			tooltip: 'Create a new folder in the current directory',
			onClick: local Function(){ :openNewFolderPrompt(); }
		);
		:hiddenBtn: ScrapButton(
			label: 'Hidden',
			width: Pt(value: 78.0),
			hasWidth: true,
			heightPt: 22.0,
			padXPt: 6.0,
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
		:fileGrid: TableView(
			columns: Array(['Name', 'Type', 'Size']),
			colWidthsPt: Array([120.0, 58.0, 66.0]),
			sortColumn: 0,
			sortAscending: true,
			sortable: true,
			autoSort: false,
			expand: true,
			emptyText: 'Empty folder',
			rowHeightPt: 20.0,
			onSelectMod: local Function(Int is idx, Int is mods){
				:onGridSelect(idx: idx, mods: mods);
			},
			onDoubleClick: local Function(Int is idx){
				:onGridDoubleClick(idx: idx);
			},
			onSort: local Function(Int is col, Boolean is asc){
				:sortColumn: col;
				:sortAscending: asc;
				:userSorted: true;
				:loadDirectory(dirPath: curDir);
			}
		);
		:newFolderInput: TextInput(
			text: '',
			placeholder: 'New folder name...',
			heightPt: 22.0,
			expand: true,
			onSubmit: local Function(String is _val){ :confirmNewFolder(); }
		);
		:nameInput: TextInput(
			text: fileName,
			placeholder: 'File name...',
			heightPt: 22.0,
			expand: true,
			hasAutocomplete: true,
			autocompleteProvider: local Function of Array of String(String is q){ return :nameAutocomplete(query: q); },
			onAutocompleteSelect: local Function(String is val){
				:fileName: val;
				:syncConfirmButton();
			},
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
			minWidthPt: 100.0,
			heightPt: 22.0,
			onSelect: local Function(Int is idx, String is _val){
				:activeFilterIdx: idx;
				:loadDirectory(dirPath: curDir);
			}
		);
		:cancelBtn: ScrapButton(
			label: 'Cancel',
			width: Pt(value: 76.0),
			hasWidth: true,
			heightPt: 22.0,
			onClick: local Function(){ :finishCancel(); }
		);
		:confirmBtn: ScrapButton(
			label: 'Open',
			width: Pt(value: 76.0),
			hasWidth: true,
			heightPt: 22.0,
			selected: true,
			onClick: local Function(){ :finishOpen(); }
		);
		:rebuildContent();
	}

	local Function is onGridSelect(Int is idx, Int is mods){
		if({ idx < 0 || idx >= entryNames:length() }, { return; });
		local String is name: entryNames:get(index: idx);
		local Boolean is isD: idx < entryIsDir:length() && entryIsDir:get(index: idx);
		if({ directoryMode:current() && !isD }, { return; });

		if({ isD }, {
			if({ !allowMultiple }, { :selectedPaths: Array(); });
			if({ directoryMode:current() }, {
				:fileName: name;
				nameInput:setText(next: name);
			}, {
				if({ !saveMode:current() }, {
					:fileName: '';
					nameInput:setText(next: '');
				});
			});
			:dragRowCandidate: idx;
			:dragStartX: win:pointerX();
			:dragStartY: win:pointerY();
			:dragFolderName: name;
			:dragFolderPath: :joinPath(dir: curDir, name: name);
			:overwritePendingPath: '';
			:statusMessage: '';
			:syncConfirmButton();
			:isDirty: true;
			return;
		});

		:dragRowCandidate: -1;
		local String is full: :joinPath(dir: curDir, name: name);
		if({ allowMultiple && !saveMode:current() && KeyMod:hasCtrl(mods: mods) }, {
			local Int is found: -1;
			local Int is i: 0;
			while({ i < selectedPaths:length() }, {
				if({ selectedPaths:get(index: i) == full }, { found: i; });
				i: i + 1;
			});
			if({ found >= 0 }, {
				:selectedPaths:removeAt(index: found);
			}, {
				:selectedPaths:add(item: full);
			});
		}, {
			if({ !saveMode:current() }, {
				:selectedPaths: Array([full]);
			});
		});
		:fileName: name;
		nameInput:setText(next: name);
		:overwritePendingPath: '';
		:statusMessage: '';
		:syncConfirmButton();
		:isDirty: true;
	}

	local Function is onGridDoubleClick(Int is idx){
		if({ idx < 0 || idx >= entryNames:length() }, { return; });
		local String is name: entryNames:get(index: idx);
		local Boolean is isD: idx < entryIsDir:length() && entryIsDir:get(index: idx);
		local String is full: :joinPath(dir: curDir, name: name);
		if({ isD }, {
			:navigateTo(dirPath: full, recordHistory: true);
			return;
		});
		if({ directoryMode:current() }, { return; });
		if({ !saveMode:current() }, {
			:selectedPaths: Array([full]);
		});
		:fileName: name;
		nameInput:setText(next: name);
		:finishOpen();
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
		return match(on: shape, when: [
			DEFAULT:   { 0 },
			TEXT:      { 1 },
			POINTER:   { 2 },
			EW_RESIZE: { 3 },
			NS_RESIZE: { 4 }
		]);
	}

	local Function is setStatus(String is msg){
		:statusMessage: msg;
		:rebuildContent();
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
			gapPt: 4.0
		);

		local GridFlexH is bodySplit: GridFlexH(
			panels: Array([
				GridFlexPanel(child: pinnedPane as SewNode, sizePt: 132.0, minSizePt: 70.0, maxSizePt: 280.0, flex: false),
				GridFlexPanel(child: fileGrid as SewNode, minSizePt: 120.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);

		local Array of SewNode is colItems: Array([
			Padding(padPt: 5.0, shrinkToChild: false, child: topBar) as SewNode,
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
						minWidthPt: 64.0,
						heightPt: 22.0,
						onClick: local Function(){ :confirmNewFolder(); }
					) as SewNode,
					ScrapButton(
						label: 'Cancel',
						minWidthPt: 60.0,
						heightPt: 22.0,
						onClick: local Function(){ :closeNewFolderPrompt(); }
					) as SewNode
				]),
				flexFlags: Array([false, true, false, false]),
				gapPt: 6.0
			);
			colItems:add(item: Padding(left: scale:px(pt: 6.0), right: scale:px(pt: 6.0), top: scale:px(pt: 3.0), bottom: scale:px(pt: 3.0), shrinkToChild: false, child: nfRow) as SewNode);
			colFlex:add(item: false);
		});

		if({ statusMessage != '' }, {
			colItems:add(item: Padding(
				left: scale:px(pt: 6.0),
				right: scale:px(pt: 6.0),
				top: scale:px(pt: 2.0),
				bottom: scale:px(pt: 2.0),
				shrinkToChild: false,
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
		local Row is nameRow: Row(children: nameRowItems, flexFlags: nameRowFlex, gapPt: 6.0);

		local String is selHint: if({ selectedPaths:length() > 1 }, {
			(selectedPaths:length() as String) . ' files selected'
		}, { '' });
		local Row is btnRow: Row(
			children: Array([
				Label(text: selHint, muted: true) as SewNode,
				ScrapPanel(bgColor: 0, useThemeBg: false, heightPt: 1.0) as SewNode,
				cancelBtn as SewNode,
				confirmBtn as SewNode
			]),
			flexFlags: Array([false, true, false, false]),
			gapPt: 6.0
		);

		local Column is footerCol: Column(
			children: Array([nameRow as SewNode, btnRow as SewNode]),
			flexFlags: Array([false, false]),
			gapPt: 5.0
		);
		colItems:add(item: Padding(padPt: 6.0, shrinkToChild: false, child: footerCol) as SewNode);
		colFlex:add(item: false);

		local Column is mainCol: Column(children: colItems, flexFlags: colFlex, gapPt: 0.0);
		:rootNode: ZStack(children: Array([
			ScrapPanel() as SewNode,
			mainCol as SewNode,
			contextMenu as SewNode
		]));
		rootNode:applyTheme(theme: theme);
		rootNode:setScale(scale: scale);
		rootNode:bindDirty(cb: local Function(){ :layoutDirty: true; :isDirty: true; });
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
		if({ saveMode:current() }, { return fileName:trim() != ''; });
		if({ fileName:trim() != '' || selectedPaths:length() > 0 }, { return true; });
		local Int is srow: fileGrid:selectedIndex;
		return srow >= 0 && srow < entryIsDir:length() && entryIsDir:get(index: srow);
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
		String is aName, Boolean is aIsDir, Int is aSize,
		String is bName, Boolean is bIsDir, Int is bSize,
		Int is col, Boolean is asc
	){
		local Int is cmp: 0;
		if({ col == 2 }, {
			cmp: if({ aSize < bSize }, { -1 }, { if({ aSize > bSize }, { 1 }, { 0 }) });
		}, {
			local String is aKey: aName:toLower();
			local String is bKey: bName:toLower();
			if({ col == 1 }, {
				aKey: if({ aIsDir }, { '0' }, { '1:' . :extLower(name: aName) });
				bKey: if({ bIsDir }, { '0' }, { '1:' . :extLower(name: bName) });
			});
			cmp: if({ aKey < bKey }, { -1 }, { if({ aKey > bKey }, { 1 }, { 0 }) });
		});
		if({ cmp == 0 }, {
			local String is al: aName:toLower();
			local String is bl: bName:toLower();
			cmp: if({ al < bl }, { -1 }, { if({ al > bl }, { 1 }, { 0 }) });
			return cmp < 0;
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

	local Function is sortParallel(Array of String is names, Array of Boolean is isDirs, Array of Int is sizes, Int is col, Boolean is asc){
		local Int is n: names:length();
		local Boolean is hasDirs: isDirs:length() == n;
		local Boolean is hasSizes: sizes:length() == n;
		local Int is i: 1;
		while({ i < n }, {
			local String is kName: names:get(index: i);
			local Boolean is kDir: if({ hasDirs }, { isDirs:get(index: i) }, { false });
			local Int is kSize: if({ hasSizes }, { sizes:get(index: i) }, { 0 });
			local Int is j: i - 1;
			while({ j >= 0 && :entryLess(aName: kName, aIsDir: kDir, aSize: kSize, bName: names:get(index: j), bIsDir: if({ hasDirs }, { isDirs:get(index: j) }, { false }), bSize: if({ hasSizes }, { sizes:get(index: j) }, { 0 }), col: col, asc: asc) }, {
				names:set(index: j + 1, item: names:get(index: j));
				if({ hasDirs }, { isDirs:set(index: j + 1, item: isDirs:get(index: j)); });
				if({ hasSizes }, { sizes:set(index: j + 1, item: sizes:get(index: j)); });
				j: j - 1;
			});
			names:set(index: j + 1, item: kName);
			if({ hasDirs }, { isDirs:set(index: j + 1, item: kDir); });
			if({ hasSizes }, { sizes:set(index: j + 1, item: kSize); });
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

	Function is loadDirectory(String is dirPath){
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

		:entryNames: Array();
		:entryIsDir: Array();
		:entrySizes: Array();
		if({ userSorted }, {
			i: 0;
			while({ i < dirs:length() }, {
				entryNames:add(item: dirs:get(index: i));
				entryIsDir:add(item: true);
				entrySizes:add(item: -1);
				i: i + 1;
			});
			i: 0;
			while({ i < files:length() }, {
				entryNames:add(item: files:get(index: i));
				entryIsDir:add(item: false);
				entrySizes:add(item: fileSizes:get(index: i));
				i: i + 1;
			});
			:sortParallel(names: entryNames, isDirs: entryIsDir, sizes: entrySizes, col: sortColumn, asc: sortAscending);
		}, {
			:sortParallel(names: dirs, isDirs: Array(), sizes: dirSizes, col: 0, asc: true);
			:sortParallel(names: files, isDirs: Array(), sizes: fileSizes, col: 0, asc: true);
			i: 0;
			while({ i < dirs:length() }, {
				entryNames:add(item: dirs:get(index: i));
				entryIsDir:add(item: true);
				entrySizes:add(item: -1);
				i: i + 1;
			});
			i: 0;
			while({ i < files:length() }, {
				entryNames:add(item: files:get(index: i));
				entryIsDir:add(item: false);
				entrySizes:add(item: fileSizes:get(index: i));
				i: i + 1;
			});
		});

		local Array of Array of String is gridRows: Array();
		local Array of Array of String is gridSortKeys: Array();
		local Array of Array of Int is gridSortNums: Array();
		local Array of Array of Boolean is gridHasSortNum: Array();
		i: 0;
		while({ i < entryNames:length() }, {
			local String is en: entryNames:get(index: i);
			local String is enLow: en:toLower();
			if({ entryIsDir:get(index: i) }, {
				gridRows:add(item: Array([en, 'Folder', '']));
				gridSortKeys:add(item: Array([enLow, '0', '']));
				gridSortNums:add(item: Array([0, 0, -1]));
				gridHasSortNum:add(item: Array([false, false, true]));
			}, {
				local Int is szBytes: entrySizes:get(index: i);
				gridRows:add(item: Array([en, :fileExtension(name: en), :formatSize(bytes: szBytes)]));
				gridSortKeys:add(item: Array([enLow, '1:' . :extLower(name: en), '']));
				gridSortNums:add(item: Array([0, 0, szBytes]));
				gridHasSortNum:add(item: Array([false, false, true]));
			});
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
		:dragRowCandidate: -1;
		:isDraggingFolder: false;
		:lastDirClickRow: -1;
		:lastDirClickMs: 0;

		fileGrid:setSelectedIndex(index: -1);
		fileGrid:setRows(next: gridRows);
		fileGrid:setSortKeys(next: gridSortKeys);
		fileGrid:setSortNums(next: gridSortNums, hasMask: gridHasSortNum);
		i: 0;
		while({ i < entryNames:length() }, {
			if({ entryIsDir:get(index: i) }, {
				local Int is rowIdx: i;
				local String is dirLabel: entryNames:get(index: i);
				fileGrid:setCellWidget(
					row: i,
					col: 0,
					widget: ScrapButton(
						label: dirLabel,
						compact: true,
						expand: true,
						onClick: local Function(){
							local Int is nowMs: dirClickClock:monotonicMs();
							local Boolean is isDouble: (rowIdx == lastDirClickRow) && ((nowMs - lastDirClickMs) <= 500);
							:lastDirClickRow: rowIdx;
							:lastDirClickMs: nowMs;
							fileGrid:setSelectedIndex(index: rowIdx);
							if({ isDouble }, {
								:onGridDoubleClick(idx: rowIdx);
							}, {
								:onGridSelect(idx: rowIdx, mods: 0);
							});
						}
					) as SewNode
				);
			});
			i: i + 1;
		});

		:syncNavButtons();
		:syncConfirmButton();
		:layoutDirty: true;
		:isDirty: true;
	}

	local Function of Boolean is openGridContextMenu(Int is x, Int is y){
		local Int is idx: fileGrid:rowAtPoint(x: x, y: y);
		if({ idx < 0 || idx >= entryNames:length() }, { return false; });
		if({ !entryIsDir:get(index: idx) }, { return false; });

		local String is dirName: entryNames:get(index: idx);
		local String is full: :joinPath(dir: curDir, name: dirName);
		local Array of MenuItemConfig is items: Array([
			MenuItemConfig(
				id: 'grid_open',
				label: 'Open',
				onClick: local Function(){
					:navigateTo(dirPath: full, recordHistory: true);
				}
			),
			MenuItemConfig(
				id: 'grid_pin',
				label: 'Pin',
				onClick: local Function(){
					if({ pinned:add(name: dirName, path: full) }, {
						pinned:save();
						pinnedPane:rebuildItems();
						:isDirty: true;
					});
				}
			)
		]);
		contextMenu:open(x: x, y: y, items: items);
		return true;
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

		if({ isDraggingFolder && dragFolderName != '' }, {
			local Int is fpx: scale:px(pt: theme:scaledTextPt(defaultPt: 13.0));
			local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
			local Int is dx: win:pointerX() + 10;
			local Int is dy: win:pointerY() + 10;
			local Int is dw: ctx:measureTextWidth(text: dragFolderName, pixelHeight: fpx) + scale:px(pt: 14.0);
			local Int is dh: scale:px(pt: 22.0);
			ctx:fillRoundRect(x: dx, y: dy, w: dw, h: dh, radius: 4, color: theme:menuBg);
			ctx:strokeRoundRect(x: dx, y: dy, w: dw, h: dh, radius: 4, color: theme:textAccent);
			ctx:drawText(x: dx + scale:px(pt: 7.0), y: dy + (dh - th) / 2, text: dragFolderName, color: theme:textPrimary, pixelHeight: fpx);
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
		win:setMinSize(minW: scale:px(pt: 440.0), minH: scale:px(pt: 280.0));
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
			:setFocusTarget(target: fileGrid);
		});
		:paintDialog();
	}

	Function is closeWindow(){
		if({ overwriteDialogOpen:current() }, {
			overwriteDialogOpen:emit(value: false);
			overwriteDialog:closeWindow();
		});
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
			local Int is srow: fileGrid:selectedIndex;
			if({ srow >= 0 && srow < entryIsDir:length() && entryIsDir:get(index: srow) }, {
				chosenDir: :joinPath(dir: curDir, name: entryNames:get(index: srow));
			});
			:completeWithPaths(paths: Array([chosenDir]));
			return;
		});

		if({ saveMode:current() }, {
			local String is saveName: fileName:trim();
			if({ saveName == '' }, { return; });
			if({ defaultExt != '' && !saveName:contains(needle: '.') }, {
				local String is dotExt: if({ defaultExt:startsWith(prefix: '.') }, { defaultExt }, { '.' . defaultExt });
				saveName: saveName . dotExt;
			});
			local String is target: if({ saveName:byteAt(index: 0) == 47 }, { saveName }, { :joinPath(dir: curDir, name: saveName) });
			if({ Dir():isDir(path: target) }, {
				:navigateTo(dirPath: target, recordHistory: true);
				return;
			});
			if({ fileExists(path: target) && overwritePendingPath != target }, {
				:overwritePendingPath: target;
				:overwriteDialogOpen:emit(value: true);
				:overwriteDialog: Dialog:compose(
					title: 'Confirm Save As',
					message: TextScrap(
						content: 'File "' . :dirLabelOf(p: target) . "\" already exists.\nDo you want to replace it?",
						align: HAlign:CENTER,
						wrap: true
					) as SewNode,
					buttons: Array([
						DialogButton(
							title: 'Cancel',
							onClick: local Function(){
								:overwritePendingPath: '';
								:overwriteDialogOpen:emit(value: false);
							}
						),
						DialogButton(
							title: 'Overwrite',
							primary: true,
							onClick: local Function(){
								local String is confirmed: overwritePendingPath;
								:overwritePendingPath: '';
								:overwriteDialogOpen:emit(value: false);
								if({ confirmed != '' }, {
									:completeWithPaths(paths: Array([confirmed]));
								});
							}
						)
					]),
					open: overwriteDialogOpen,
					theme: theme,
					scale: scale,
					widthPt: 380.0,
					heightPt: 164.0,
					minWidthPt: 300.0,
					minHeightPt: 140.0
				);
				return;
			});
			:completeWithPaths(paths: Array([target]));
			return;
		});

		local Array of String is chosen: selectedPaths;
		if({ chosen:length() == 0 }, {
			local String is trimmedName: fileName:trim();
			if({ trimmedName == '' }, {
				local Int is srow: fileGrid:selectedIndex;
				if({ srow >= 0 && srow < entryIsDir:length() && entryIsDir:get(index: srow) }, {
					:navigateTo(dirPath: :joinPath(dir: curDir, name: entryNames:get(index: srow)), recordHistory: true);
				});
				return;
			});
			local String is resolved: if({ trimmedName:byteAt(index: 0) == 47 }, { trimmedName }, { :joinPath(dir: curDir, name: trimmedName) });
			if({ Dir():isDir(path: resolved) }, {
				:navigateTo(dirPath: resolved, recordHistory: true);
				return;
			});
			if({ !fileExists(path: resolved) }, {
				:setStatus(msg: 'File does not exist: ' . trimmedName);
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
		if({ overwriteDialog:poll() }, {
			active: true;
		});
		if({ !isShown }, { return true; });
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
				if({ key == KeyCode:BACKSPACE && fileGrid:isFocused() }, {
					:navigateTo(dirPath: :parentDir(dir: curDir), recordHistory: true);
				}, {
				if({ rootNode:onKey(key: key, mods: curMods) }, {
					:isDirty: true;
				}); });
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
			if({ rootNode:onOverlayScroll(deltaY: sy) || rootNode:onScroll(deltaY: sy) }, {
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
				if({ dragRowCandidate >= 0 && !isDraggingFolder }, {
					local Int is dx: px - dragStartX;
					local Int is dy: py - dragStartY;
					if({ dx * dx + dy * dy > 36 }, {
						:isDraggingFolder: true;
					});
				});
				if({ isDraggingFolder }, {
					pinnedPane:setDragOver(over: pinnedPane:hasPoint(x: px, y: py));
					:isDirty: true;
				});
				if({ rootNode:onOverlayPointerDrag(x: px, y: py, mods: curMods) }, {
					:isDirty: true;
				}, {
				if({ rootNode:onPointerDrag(x: px, y: py, mods: curMods) }, {
					:isDirty: true;
				}); });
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
			if({ isDraggingFolder && pinnedPane:hasPoint(x: px, y: py) }, {
				if({ pinned:add(name: dragFolderName, path: dragFolderPath) }, {
					pinned:save();
					pinnedPane:rebuildItems();
				});
			});
			:dragRowCandidate: -1;
			:isDraggingFolder: false;
			:dragFolderName: '';
			:dragFolderPath: '';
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
			}, {
				if({ :openGridContextMenu(x: rcx, y: rcy) }, {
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
