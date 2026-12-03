#! Package base:wardrobe:file
#! Reusable non-blocking file picker dialog built on [Dialog], [base:scrap], and [base:wardrobe].
#! Supports Open/Save/Directory modes, Back/Forward/Up navigation history, Path/Name inputs,
#! New Folder/Hidden toolbar buttons, a Pinned favorites sidebar, a sortable [TableView] datagrid
#! with [Button] folder cells, optional file-type filters, and Save overwrite confirmation.

Class of Dialog is FileDialog{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	merge [[String]] is using: [
		['base', 'sys', [Dir, as File(), Process, Time]],
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter, SignalBag]],
		['base', 'suit', [SuitWindow, KeyCode, KeyMod, Theme]],
		['base', 'suit', 'layout', [Node, Scale, Column, Row, Padding, GridFlexH, GridFlexPanel]],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [Button, TextInput, Label, MenuContext, MenuEntry, SelectDropdown, Dialog, DialogButton]],
		['base', 'wardrobe', TableView],
		['base', 'wardrobe', 'file', [FilePinnedLocations, FilePinnedPane]]
	];

	BoolEmitter is saveMode: BoolEmitter(initial: false);
	BoolEmitter is directoryMode: BoolEmitter(initial: false);
	TextEmitter is dialogTitle: TextEmitter(initial: '');
	TextEmitter is suggestedName: TextEmitter(initial: '');
	Boolean is allowMultiple: false;
	String is initialDir: '.';
	Array of String is filters: Array();
	String is defaultExt: '';
	Function is onSelect: local Function(Array of String is _paths){};
	Function is onCancel: local Function(){};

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
	MenuContext is contextMenu: MenuContext();

	Time is dirClickClock: Time();
	Int is lastDirClickRow: -1;
	Int is lastDirClickMs: 0;

	Button is backBtn: Button();
	Button is fwdBtn: Button();
	Button is upBtn: Button();
	TextInput is pathInput: TextInput();
	Button is resetPathBtn: Button();
	Button is newFolderBtn: Button();
	Button is hiddenBtn: Button();
	FilePinnedPane is pinnedPane: FilePinnedPane();
	TableView is fileGrid: TableView();
	TextInput is newFolderInput: TextInput();
	TextInput is nameInput: TextInput();
	SelectDropdown is filterDropdown: SelectDropdown();
	Button is cancelBtn: Button();
	Button is confirmBtn: Button();
	Column is newFolderBar: Column();
	Label is statusLbl: Label();
	Label is selHintLbl: Label();

	## Initializes a new [FileDialog] instance with [title], [open].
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
		Float is widthPt: 600.0,
		Float is heightPt: 400.0,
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
		:minWidthPt: 460.0;
		:minHeightPt: 300.0;
		:hasContent: true;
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
		:onTick: local Function(Int is nowMs){
			:overwriteDialog:tick(nowMs: nowMs);
			:overwriteDialog:poll();
		};
		:signalBag:track(
			slot: 'fd_open',
			emitter: :open,
			collector: :open:collect(onEmit: local Function(Boolean is next){
				if({ next }, {
					local String is effTitle: if({ :dialogTitle:current() != '' }, { :dialogTitle:current() }, { :title });
					:title: effTitle;
					:fileName: if({ :saveMode:current() }, { :suggestedName:current() }, { '' });
					:historyBack: Array();
					:historyForward: Array();
					:newFolderOpen: false;
					:newFolderBar:setVisible(next: false);
					:overwritePendingPath: '';
					:statusMessage: '';
					:statusLbl:setText(next: '');
					:statusLbl:setVisible(next: false);
					:nameInput:setText(next: :fileName);
					:loadDirectory(dirPath: :initialDir);
				});
			})
		);
		:signalBag:track(
			slot: 'fd_title',
			emitter: :dialogTitle,
			collector: :dialogTitle:collect(onEmit: local Function(String is next){
				if({ next != '' }, { :title: next; });
				:requestRedraw();
			})
		);
		:signalBag:track(
			slot: 'fd_save',
			emitter: :saveMode,
			collector: :saveMode:collect(onEmit: local Function(){
				:syncConfirmButton();
			})
		);
		:signalBag:track(
			slot: 'fd_dir',
			emitter: :directoryMode,
			collector: :directoryMode:collect(onEmit: local Function(){
				:syncConfirmButton();
			})
		);
		:signalBag:track(
			slot: 'fd_sugg',
			emitter: :suggestedName,
			collector: :suggestedName:collect(onEmit: local Function(String is next){
				:fileName: next;
				:nameInput:setText(next: next);
				:syncConfirmButton();
			})
		);
		:loadDirectory(dirPath: :initialDir);
	}

	local Function of String is resolveDir(String is dirPath){
		if({ dirPath == '.' || dirPath == '' }, {
			local String is home: Process():getEnv(key: 'HOME', default: '');
			if({ home == '' }, {
				home: Process():getEnv(key: 'USERPROFILE', default: '');
			});
			if({ home != '' && Dir():isDir(path: home) }, { return home; });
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
				if({ i + 1 < len }, { return name:substring(start: i + 1, end: len):toUpper(); });
				return '';
			});
			i: i - 1;
		});
		return '';
	}

	local Function of String is formatSize(Int is bytes){
		if({ bytes < 0 }, { return ''; });
		if({ bytes < 1024 }, { return (bytes as String) . ' B'; });
		if({ bytes < 1048576 }, { return ((bytes / 1024) as String) . ' KB'; });
		return ((bytes / 1048576) as String) . ' MB';
	}

	local Function is initWidgets(){
		:backBtn: Button(
			label: String:fromCodePoint(code: 8592),
			compact: true,
			enabled: false,
			onClick: local Function(){ :goBack(); }
		);
		:backBtn:tooltip: 'Back';

		:fwdBtn: Button(
			label: String:fromCodePoint(code: 8594),
			compact: true,
			enabled: false,
			onClick: local Function(){ :goForward(); }
		);
		:fwdBtn:tooltip: 'Forward';

		:upBtn: Button(
			label: String:fromCodePoint(code: 8593),
			compact: true,
			onClick: local Function(){ :navigateTo(dirPath: :parentDir(dir: :curDir), recordHistory: true); }
		);
		:upBtn:tooltip: 'Parent directory';

		:pathInput: TextInput(
			text: :curDir,
			placeholder: 'Directory path...',
			onSubmit: local Function(String is val){
				if({ val != '' && Dir():isDir(path: val) }, {
					:navigateTo(dirPath: val, recordHistory: true);
				}, {
					:setStatus(msg: 'Directory not found: ' . val);
				});
			}
		);
		:resetPathBtn: Button(
			label: String:fromCodePoint(code: 8634),
			compact: true,
			onClick: local Function(){
				:pathInput:setText(next: :curDir);
				:setStatus(msg: '');
			}
		);
		:resetPathBtn:tooltip: 'Reset path to current directory';

		:newFolderBtn: Button(
			label: 'New Folder',
			compact: true,
			onClick: local Function(){ :openNewFolderPrompt(); }
		);
		:newFolderBtn:tooltip: 'Create a new folder in the current directory';

		:hiddenBtn: Button(
			label: 'Hidden',
			compact: true,
			selected: :showHidden,
			onClick: local Function(){
				:showHidden: !:showHidden;
				:hiddenBtn:selected: :showHidden;
				:loadDirectory(dirPath: :curDir);
			}
		);
		:hiddenBtn:tooltip: 'Show hidden dotfiles';

		:pinnedPane: FilePinnedPane(
			pinned: :pinned,
			onSelectPin: local Function(String is p){
				if({ Dir():isDir(path: p) }, {
					:navigateTo(dirPath: p, recordHistory: true);
				}, {
					:setStatus(msg: 'Pinned directory not found: ' . p);
				});
			},
			onPinnedChanged: local Function(){
				:markLayoutDirty();
			}
		);

		:fileGrid: TableView(
			columns: Array(['Name', 'Type', 'Size']),
			colWidthsPt: Array([180.0, 70.0, 70.0]),
			sortColumn: 0,
			sortAscending: true,
			sortable: true,
			autoSort: false,
			flexCol: 0,
			maxCellLines: 3,
			emptyText: 'Empty folder',
			rowHeightPt: 22.0,
			onSelect: local Function(Int is idx){
				:onGridSelect(idx: idx);
			},
			onDoubleClick: local Function(Int is idx){
				:onGridDoubleClick(idx: idx);
			},
			onRightClickRow: local Function(Int is idx, Int is x, Int is y){
				:openGridContextMenu(idx: idx, x: x, y: y);
			},
			onSort: local Function(Int is col, Boolean is asc){
				:sortColumn: col;
				:sortAscending: asc;
				:userSorted: true;
				:loadDirectory(dirPath: :curDir);
			}
		);

		:newFolderInput: TextInput(
			text: '',
			placeholder: 'New folder name...',
			onSubmit: local Function(String is _val){ :confirmNewFolder(); }
		);

		:nameInput: TextInput(
			text: :fileName,
			placeholder: 'File name...',
			onChange: local Function(String is next){
				:fileName: next;
				if({ !:saveMode:current() }, {
					:selectedPaths: Array();
				});
				:overwritePendingPath: '';
				:setStatus(msg: '');
				:syncConfirmButton();
			},
			onSubmit: local Function(String is _val){
				if({ :canConfirm() }, { :finishOpen(); });
			}
		);

		local Array of String is filterOpts: Array(['All Files']);
		local Int is fi: 0;
		while({ fi < :filters:length() }, {
			filterOpts:add(item: :filters:get(index: fi));
			fi: fi + 1;
		});
		:filterDropdown: SelectDropdown(
			options: filterOpts,
			selectedIndex: 0,
			onSelect: local Function(Int is idx){
				:activeFilterIdx: idx;
				:loadDirectory(dirPath: :curDir);
			}
		);

		:cancelBtn: Button(
			label: 'Cancel',
			onClick: local Function(){ :finishCancel(); }
		);
		:confirmBtn: Button(
			label: 'Open',
			selected: true,
			onClick: local Function(){ :finishOpen(); }
		);

		:newFolderBar: Column(
			gapPt: 0.0,
			children: Array([
				Padding(
					top: 3.0,
					right: 6.0,
					bottom: 3.0,
					left: 6.0,
					child: Row(
						gapPt: 6.0,
						flexFlags: Array([false, true, false, false]),
						children: Array([
							Label(text: 'New Folder:'),
							:newFolderInput,
							Button(label: 'Create', selected: true, compact: true, onClick: local Function(){ :confirmNewFolder(); }),
							Button(label: 'Cancel', compact: true, onClick: local Function(){ :closeNewFolderPrompt(); })
						])
					)
				)
			])
		);
		:newFolderBar:setVisible(next: false);

		:statusLbl: Label(text: '', muted: true);
		:statusLbl:setVisible(next: false);
		:selHintLbl: Label(text: '', muted: true);

		local Row is topBar: Row(
			gapPt: 4.0,
			flexFlags: Array([false, false, false, true, false, false, false]),
			children: Array([:backBtn, :fwdBtn, :upBtn, :pathInput, :resetPathBtn, :newFolderBtn, :hiddenBtn])
		);

		local GridFlexH is bodySplit: GridFlexH(
			panels: Array([
				GridFlexPanel(child: :pinnedPane, sizePt: 132.0, minSizePt: 70.0, maxSizePt: 260.0, flex: false),
				GridFlexPanel(child: :fileGrid, minSizePt: 120.0, flex: true)
			]),
			spacingPt: 4.0,
			movable: true
		);

		local Array of Node is nameRowItems: Array([
			Label(text: 'Name:'),
			:nameInput
		]);
		local Array of Boolean is nameRowFlex: Array([false, true]);
		if({ :filters:length() > 0 }, {
			nameRowItems:add(item: :filterDropdown);
			nameRowFlex:add(item: false);
		});

		local Column is footerCol: Column(
			gapPt: 5.0,
			children: Array([
				Row(children: nameRowItems, flexFlags: nameRowFlex, gapPt: 6.0),
				Row(
					gapPt: 6.0,
					flexFlags: Array([false, true, false, false]),
					children: Array([:selHintLbl, Node(), :cancelBtn, :confirmBtn])
				)
			])
		);

		:contextMenu: MenuContext();
		:contextMenu:registerShared();
		:content: Column(
			gapPt: 0.0,
			flexFlags: Array([false, true, false, false, false, false]),
			children: Array([
				Padding(all: 6.0, child: topBar),
				bodySplit,
				:newFolderBar,
				Padding(top: 2.0, right: 6.0, bottom: 2.0, left: 6.0, child: :statusLbl),
				Padding(all: 6.0, child: footerCol),
				:contextMenu
			])
		);
		:syncNavButtons();
		:syncConfirmButton();
	}

	local Function is onGridSelect(Int is idx){
		if({ idx < 0 || idx >= :entryNames:length() }, { return; });
		local String is name: :entryNames:get(index: idx);
		local Boolean is isD: idx < :entryIsDir:length() && :entryIsDir:get(index: idx);
		if({ :directoryMode:current() && !isD }, { return; });

		if({ isD }, {
			if({ !:allowMultiple }, { :selectedPaths: Array(); });
			if({ :directoryMode:current() }, {
				:fileName: name;
				:nameInput:setText(next: name);
			}, {
				if({ !:saveMode:current() }, {
					:fileName: '';
					:nameInput:setText(next: '');
				});
			});
			:overwritePendingPath: '';
			:setStatus(msg: '');
			:syncConfirmButton();
			return;
		});

		local String is full: :joinPath(dir: :curDir, name: name);
		if({ !:saveMode:current() }, {
			:selectedPaths: Array([full]);
		});
		:fileName: name;
		:nameInput:setText(next: name);
		:overwritePendingPath: '';
		:setStatus(msg: '');
		:syncConfirmButton();
	}

	local Function is openGridContextMenu(Int is idx, Int is x, Int is y){
		if({ idx < 0 || idx >= :entryNames:length() }, { return; });
		if({ idx >= :entryIsDir:length() || !:entryIsDir:get(index: idx) }, { return; });
		local String is dirName: :entryNames:get(index: idx);
		local String is full: :joinPath(dir: :curDir, name: dirName);
		local Array of MenuEntry is items: Array([
			MenuEntry(label: 'Open', onSelect: local Function(){
				:navigateTo(dirPath: full, recordHistory: true);
			}),
			MenuEntry(label: 'Pin', onSelect: local Function(){
				if({ :pinned:add(name: dirName, path: full) }, {
					:pinned:save();
					:pinnedPane:rebuildItems();
				});
			})
		]);
		:contextMenu:open(x: x, y: y, items: items);
	}

	local Function is onGridDoubleClick(Int is idx){
		if({ idx < 0 || idx >= :entryNames:length() }, { return; });
		local String is name: :entryNames:get(index: idx);
		local Boolean is isD: idx < :entryIsDir:length() && :entryIsDir:get(index: idx);
		local String is full: :joinPath(dir: :curDir, name: name);
		if({ isD }, {
			:navigateTo(dirPath: full, recordHistory: true);
			return;
		});
		if({ :directoryMode:current() }, { return; });
		if({ !:saveMode:current() }, {
			:selectedPaths: Array([full]);
		});
		:fileName: name;
		:nameInput:setText(next: name);
		:finishOpen();
	}

	local Function is setStatus(String is msg){
		:statusMessage: msg;
		:statusLbl:setText(next: msg);
		:statusLbl:setVisible(next: msg != '');
		:markLayoutDirty();
	}

	local Function is openNewFolderPrompt(){
		:newFolderOpen: true;
		:overwritePendingPath: '';
		:setStatus(msg: '');
		:newFolderInput:setText(next: '');
		:newFolderBar:setVisible(next: true);
		:markLayoutDirty();
	}

	local Function is closeNewFolderPrompt(){
		if({ !:newFolderOpen }, { return; });
		:newFolderOpen: false;
		:newFolderBar:setVisible(next: false);
		:markLayoutDirty();
	}

	local Function is confirmNewFolder(){
		local String is folderName: :newFolderInput:text;
		if({ folderName == '' || folderName == '.' || folderName == '..' }, {
			:setStatus(msg: 'Enter a valid folder name.');
			return;
		});
		local String is target: :joinPath(dir: :curDir, name: folderName);
		if({ Dir():isDir(path: target) }, {
			:closeNewFolderPrompt();
			:navigateTo(dirPath: target, recordHistory: true);
			return;
		});
		if({ Dir():makeDir(path: target) }, {
			:closeNewFolderPrompt();
			:navigateTo(dirPath: target, recordHistory: true);
		}, {
			:setStatus(msg: 'Could not create folder: ' . folderName);
		});
	}

	local Function is syncNavButtons(){
		:backBtn:enabled: :historyBack:length() > 0;
		:fwdBtn:enabled: :historyForward:length() > 0;
	}

	local Function is syncConfirmButton(){
		local String is okLabel: if({ :directoryMode:current() }, { 'Select' }, { if({ :saveMode:current() }, { 'Save' }, { 'Open' }) });
		:confirmBtn:label: okLabel;
		:confirmBtn:enabled: :canConfirm();
	}

	local Function of Boolean is canConfirm(){
		if({ :directoryMode:current() }, { return true; });
		if({ :saveMode:current() }, { return :fileName:trim() != ''; });
		if({ :fileName:trim() != '' || :selectedPaths:length() > 0 }, { return true; });
		local Int is srow: :fileGrid:selectedIndex;
		return srow >= 0 && srow < :entryIsDir:length() && :entryIsDir:get(index: srow);
	}

	local Function of Boolean is matchesFilter(String is name){
		if({ :filters:length() == 0 || :activeFilterIdx <= 0 }, { return true; });
		local Int is fIdx: :activeFilterIdx - 1;
		if({ fIdx < 0 || fIdx >= :filters:length() }, { return true; });
		local String is pat: :filters:get(index: fIdx):toLower();
		if({ pat == '*' || pat == '*.*' || pat == 'all files' }, { return true; });
		local String is ext: if({ pat:startsWith(prefix: '*') }, { pat:substring(start: 1, end: pat:length()) }, { pat });
		return name:toLower():endsWith(suffix: ext);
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
		if({ recordHistory && dirPath != :curDir }, {
			:historyBack:add(item: :curDir);
			:historyForward: Array();
		});
		:loadDirectory(dirPath: dirPath);
	}

	local Function is goBack(){
		if({ :historyBack:length() == 0 }, { return; });
		local Int is last: :historyBack:length() - 1;
		local String is prev: :historyBack:get(index: last);
		:historyBack:removeAt(index: last);
		:historyForward:add(item: :curDir);
		:loadDirectory(dirPath: prev);
	}

	local Function is goForward(){
		if({ :historyForward:length() == 0 }, { return; });
		local Int is last: :historyForward:length() - 1;
		local String is next: :historyForward:get(index: last);
		:historyForward:removeAt(index: last);
		:historyBack:add(item: :curDir);
		:loadDirectory(dirPath: next);
	}

	## Executes load directory with [dirPath].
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
			local Boolean is isVis: :showHidden || !isDot;
			if({ name != '.' && name != '..' && isVis }, {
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
		if({ :userSorted }, {
			i: 0;
			while({ i < dirs:length() }, {
				:entryNames:add(item: dirs:get(index: i));
				:entryIsDir:add(item: true);
				:entrySizes:add(item: -1);
				i: i + 1;
			});
			i: 0;
			while({ i < files:length() }, {
				:entryNames:add(item: files:get(index: i));
				:entryIsDir:add(item: false);
				:entrySizes:add(item: fileSizes:get(index: i));
				i: i + 1;
			});
			:sortParallel(names: :entryNames, isDirs: :entryIsDir, sizes: :entrySizes, col: :sortColumn, asc: :sortAscending);
		}, {
			:sortParallel(names: dirs, isDirs: Array(), sizes: dirSizes, col: 0, asc: true);
			:sortParallel(names: files, isDirs: Array(), sizes: fileSizes, col: 0, asc: true);
			i: 0;
			while({ i < dirs:length() }, {
				:entryNames:add(item: dirs:get(index: i));
				:entryIsDir:add(item: true);
				:entrySizes:add(item: -1);
				i: i + 1;
			});
			i: 0;
			while({ i < files:length() }, {
				:entryNames:add(item: files:get(index: i));
				:entryIsDir:add(item: false);
				:entrySizes:add(item: fileSizes:get(index: i));
				i: i + 1;
			});
		});

		local Array of Array of String is gridRows: Array();
		i: 0;
		while({ i < :entryNames:length() }, {
			local String is en: :entryNames:get(index: i);
			if({ :entryIsDir:get(index: i) }, {
				gridRows:add(item: Array([en, 'Folder', '']));
			}, {
				local Int is szBytes: :entrySizes:get(index: i);
				gridRows:add(item: Array([en, :fileExtension(name: en), :formatSize(bytes: szBytes)]));
			});
			i: i + 1;
		});

		:curDir: dirPath;
		:pathInput:setText(next: dirPath);
		:pinnedPane:setCurDir(path: dirPath);
		if({ :directoryMode:current() }, {
			:fileName: :dirLabelOf(p: dirPath);
			:nameInput:setText(next: :fileName);
		});
		if({ !:allowMultiple }, {
			:selectedPaths: Array();
		});
		:overwritePendingPath: '';
		:setStatus(msg: '');
		:lastDirClickRow: -1;
		:lastDirClickMs: 0;

		:fileGrid:cellWidgets: Array();
		:fileGrid:setSelectedIndex(index: -1);
		:fileGrid:setRows(next: gridRows);
		i: 0;
		while({ i < :entryNames:length() }, {
			local String is en2: :entryNames:get(index: i);
			local String is enLow: en2:toLower();
			if({ :entryIsDir:get(index: i) }, {
				local Int is rowIdx: i;
				local String is dirLabel: en2;
				:fileGrid:setCellWidget(
					row: i,
					col: 0,
					widget: Button(
						label: dirLabel,
						compact: true,
						expand: true,
						dragPayload: :joinPath(dir: :curDir, name: dirLabel),
						onClick: local Function(){
							local Int is nowMs: :dirClickClock:monotonicMs();
							local Boolean is isDouble: (rowIdx == :lastDirClickRow) && ((nowMs - :lastDirClickMs) <= 500);
							:lastDirClickRow: rowIdx;
							:lastDirClickMs: nowMs;
							:fileGrid:setSelectedIndex(index: rowIdx);
							if({ isDouble }, {
								:onGridDoubleClick(idx: rowIdx);
							}, {
								:onGridSelect(idx: rowIdx);
							});
						}
					),
					sortKey: enLow,
					sortNum: -1,
					hasSortNum: false
				);
				:fileGrid:setCellSortKey(row: i, col: 1, key: '0');
				:fileGrid:setCellSortNum(row: i, col: 2, num: -1);
			}, {
				:fileGrid:setCellSortKey(row: i, col: 0, key: enLow);
				:fileGrid:setCellSortKey(row: i, col: 1, key: '1:' . :extLower(name: en2));
				:fileGrid:setCellSortNum(row: i, col: 2, num: :entrySizes:get(index: i));
			});
			i: i + 1;
		});

		:syncNavButtons();
		:syncConfirmButton();
		:markLayoutDirty();
	}

	local Function is finishCancel(){
		:open:emit(value: false);
		local Function is ccb: :onCancel;
		ccb();
	}

	local Function is completeWithPaths(Array of String is paths){
		:open:emit(value: false);
		local Function is scb: :onSelect;
		scb(paths);
	}

	local Function is finishOpen(){
		if({ :directoryMode:current() }, {
			local String is chosenDir: :curDir;
			local Int is srow: :fileGrid:selectedIndex;
			if({ srow >= 0 && srow < :entryIsDir:length() && :entryIsDir:get(index: srow) }, {
				chosenDir: :joinPath(dir: :curDir, name: :entryNames:get(index: srow));
			});
			:completeWithPaths(paths: Array([chosenDir]));
			return;
		});

		if({ :saveMode:current() }, {
			local String is saveName: :fileName:trim();
			if({ saveName == '' }, { return; });
			if({ :defaultExt != '' && !saveName:contains(needle: '.') }, {
				local String is dotExt: if({ :defaultExt:startsWith(prefix: '.') }, { :defaultExt }, { '.' . :defaultExt });
				saveName: saveName . dotExt;
			});
			local String is target: if({ saveName:byteAt(index: 0) == 47 }, { saveName }, { :joinPath(dir: :curDir, name: saveName) });
			if({ Dir():isDir(path: target) }, {
				:navigateTo(dirPath: target, recordHistory: true);
				return;
			});
			if({ fileExists(path: target) && :overwritePendingPath != target }, {
				:overwritePendingPath: target;
				:overwriteDialogOpen:emit(value: true);
				:overwriteDialog: Dialog:compose(
					title: 'Confirm Save As',
					message: Label(text: 'File "' . :dirLabelOf(p: target) . "\" already exists.\nDo you want to replace it?", wrap: true),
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
								local String is confirmed: :overwritePendingPath;
								:overwritePendingPath: '';
								:overwriteDialogOpen:emit(value: false);
								if({ confirmed != '' }, {
									:completeWithPaths(paths: Array([confirmed]));
								});
							}
						)
					]),
					open: :overwriteDialogOpen,
					theme: :theme,
					scale: :scale,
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

		local Array of String is chosen: :selectedPaths;
		if({ chosen:length() == 0 }, {
			local String is trimmedName: :fileName:trim();
			if({ trimmedName == '' }, {
				local Int is srow2: :fileGrid:selectedIndex;
				if({ srow2 >= 0 && srow2 < :entryIsDir:length() && :entryIsDir:get(index: srow2) }, {
					:navigateTo(dirPath: :joinPath(dir: :curDir, name: :entryNames:get(index: srow2)), recordHistory: true);
				});
				return;
			});
			local String is resolved: if({ trimmedName:byteAt(index: 0) == 47 }, { trimmedName }, { :joinPath(dir: :curDir, name: trimmedName) });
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
}
