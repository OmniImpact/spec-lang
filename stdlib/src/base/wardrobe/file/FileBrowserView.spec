#! Package base:wardrobe:file
#! Reusable embeddable directory/filesystem browser [Node] with a common-locations dropdown,
#! navigation toolbar, inline new-folder creator, and [TableView] listing (no pinned sidebar).

## Embeddable filesystem browser panel for wizards, settings screens, and standalone extractors.
Class of Node is FileBrowserView{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, StringListEmitter, TextEmitter]],
		['base', 'stitch', [Button, Checkbox, Label, SelectDropdown, TextInput]],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Constraints, Node, Rect, Row, Size]],
		['base', 'sys', [as Dir(), as File(), as Path(), Process, as Uri()]],
		['base', 'wardrobe', [TableRow, TableView]]
	];

	local Array of String is locLabels: Array();
	local Array of String is locPaths: Array();
	local StringListEmitter is locOptions: ();
	local IntEmitter is locIndex: (initial: 0);
	local TextEmitter is pathText: (initial: '');
	local TextEmitter is selectedText: (initial: '');
	local TextEmitter is newFolderText: (initial: '');
	local TextEmitter is statusText: (initial: '');
	local BoolEmitter is statusVisible: (initial: false);
	local BoolEmitter is newFolderOpen: (initial: false);
	local BoolEmitter is showHiddenState: (initial: false);
	local ListEmitter of TableRow is tableRows: ();
	local String is curDir: '';
	local String is selectedEntryPath: '';
	local Boolean is directoryMode: true;
	local Node is rootNode: ();
	local Function is onSelect: local Function(String is _path){};
	local Function is onCancel: local Function(){};
	local Function is onDirChange: local Function(String is _path){};

	## Initializes an embeddable [FileBrowserView] starting at [initialDir].
	##
	## @param initialDir: Starting directory path (defaults to user home directory).
	## @param directoryMode: When `true` (default), lists folders only and confirms the selected/current folder.
	## @param showHidden: Initial visibility state for hidden dotfiles.
	## @param confirmLabel: Text shown on the primary confirm button.
	## @param cancelLabel: Text shown on the secondary cancel/back button.
	## @param onSelect: Callback invoked with the chosen absolute path when confirmed.
	## @param onCancel: Callback invoked when the cancel/back button is clicked.
	## @param onDirChange: Optional callback invoked whenever the active directory changes.
	replace Function is init(
		String is initialDir: '',
		Boolean is directoryMode: true,
		Boolean is showHidden: false,
		String | TextEmitter is confirmLabel: 'Select Folder',
		String is cancelLabel: 'Back',
		Function is onSelect: local Function(String is _path){},
		Function is onCancel: local Function(){},
		Function is onDirChange: local Function(String is _path){}
	){
		:directoryMode: directoryMode;
		:onSelect: onSelect;
		:onCancel: onCancel;
		:onDirChange: onDirChange;
		showHiddenState:emit(value: showHidden);
		populateCommonLocations();
		local String is startDir: initialDir:trim();
		if { startDir == '' || !Dir:isDir(path: startDir) } then {
			startDir: defaultStartDir();
		}
		buildTree(confirmLabel: confirmLabel, cancelLabel: cancelLabel);
		:addChild(child: rootNode);
		setDirectory(path: startDir);
	}

	local Function of String is defaultStartDir(){
		local String is home: Uri:homeDir();
		if { home != '' && Dir:isDir(path: home) } then { return home; }
		if { Process:isWindows } then { return 'C:/'; }
		return '/';
	}

	local Function is addLocationIfDir(String is label, String is path){
		if { path == '' || !Dir:isDir(path: path) } then { return; }
		locLabels:add(item: label);
		locPaths:add(item: path);
	}

	local Function is populateCommonLocations(){
		locLabels: Array();
		locPaths: Array();
		local String is home: Uri:homeDir();
		if { home != '' } then {
			local String is normHome: home:replaceAll(search: '\\', replacement: '/');
			if { normHome:endsWith(suffix: '/') && normHome:length() > 1 } then {
				normHome: normHome:substring(start: 0, end: normHome:length() - 1);
			}
			addLocationIfDir(label: 'Home', path: normHome);
			addLocationIfDir(label: 'Desktop', path: "{{normHome}}/Desktop");
			addLocationIfDir(label: 'Documents', path: "{{normHome}}/Documents");
			addLocationIfDir(label: 'Downloads', path: "{{normHome}}/Downloads");
		}
		if { Process:isWindows } then {
			local String is drives: 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
			times drives:length() { (Int is di)
				local String is letter: drives:substring(start: di, end: di + 1);
				local String is root: "{{letter}}:/";
				if { Dir:isDir(path: root) } then {
					locLabels:add(item: "{{letter}}:\\");
					locPaths:add(item: root);
				}
			}
		} else {
			addLocationIfDir(label: 'Root (/)', path: '/');
			addLocationIfDir(label: 'Applications', path: '/Applications');
		}
		local [String] is items: [];
		times locLabels:length() { (Int is i)
			items:push(item: locLabels:get(index: i, default: ''));
		}
		locOptions:emit(value: items);
	}

	local Function is syncLocationIndex(String is dir){
		local Int is matchIdx: -1;
		times locPaths:length() { (Int is i)
			if { matchIdx < 0 && locPaths:get(index: i, default: '') == dir } then {
				matchIdx: i;
			}
		}
		if { matchIdx >= 0 } then {
			locIndex:emit(value: matchIdx);
		}
	}

	local Function is buildTree(String | TextEmitter is confirmLabel, String is cancelLabel){
		local Node is locDrop: SelectDropdown(
			optionsEmitter: locOptions,
			selectedIndex: locIndex,
			compact: false,
			tooltip: 'Common locations',
			onSelect: local Function(Int is idx){
				if { idx >= 0 && idx < locPaths:length() } then {
					setDirectory(path: locPaths:get(index: idx, default: ''));
				}
			}
		);
		local Node is upBtn: Button(
			label: 'Up',
			compact: false,
			tooltip: 'Parent directory',
			onClick: local Function(){ goUp(); }
		);
		local Node is newBtn: Button(
			label: 'New Folder',
			compact: false,
			tooltip: 'Create a folder in the current directory',
			onClick: local Function(){
				newFolderText:emit(value: '');
				newFolderOpen:emit(value: !newFolderOpen:current());
			}
		);
		local Node is hiddenChk: Checkbox(
			label: 'Hidden',
			checked: showHiddenState,
			onChange: local Function(Boolean is checked){
				showHiddenState:emit(value: checked);
				refreshListing();
			}
		);
		local Node is pathBar: TextInput(
			text: pathText,
			placeholder: 'Directory path',
			onChange: local Function(String is next){ pathText:emit(value: next); },
			onSubmit: local Function(String is next){
				local String is trimmed: next:trim();
				if { Dir:isDir(path: trimmed) } then {
					statusText:emit(value: '');
					statusVisible:emit(value: false);
					setDirectory(path: trimmed);
				} else {
					statusText:emit(value: "Folder not found: {{trimmed}}");
					statusVisible:emit(value: true);
				}
			}
		);
		local Node is topRow: Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([false, false, true, false, false]),
			children: Array([locDrop, upBtn, pathBar, newBtn, hiddenChk])
		);
		local Node is createRow: Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			visible: newFolderOpen,
			flexFlags: Array([true, false, false]),
			children: Array([
				TextInput(
					text: newFolderText,
					placeholder: 'New folder name',
					onChange: local Function(String is next){ newFolderText:emit(value: next); },
					onSubmit: local Function(String is _v){ createFolder(); }
				) as Node,
				Button(label: 'Create', compact: false, onClick: local Function(){ createFolder(); }) as Node,
				Button(label: 'Cancel', compact: false, onClick: local Function(){ newFolderOpen:emit(value: false); }) as Node
			])
		);
		local Node is table: TableView(
			columns: Array(['Name', 'Type']),
			colWidthsPt: Array([0.0, 74.0]),
			tableRowsEmitter: tableRows,
			expand: true,
			flexCol: 0,
			sortColumn: 0,
			sortAscending: true,
			sortable: true,
			autoSort: true,
			emptyText: 'No subfolders',
			onSelectKey: local Function(String is key){
				selectedEntryPath: key;
				selectedText:emit(value: key);
			},
			onActivateKey: local Function(String is key){
				if { Dir:isDir(path: key) } then {
					setDirectory(path: key);
				} else if { !directoryMode } then {
					local Function is cb: onSelect;
					cb(key);
				}
			}
		);
		local Node is statusLbl: Label(text: statusText, muted: true, sizeMultiplier: 0.85, visible: statusVisible);
		local Node is footer: Row(
			gapPt: 8.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([true, false, false]),
			children: Array([
				Label(text: selectedText, muted: true, sizeMultiplier: 0.88) as Node,
				Button(label: cancelLabel, onClick: local Function(){
					local Function is cb: onCancel;
					cb();
				}) as Node,
				Button(label: confirmLabel, selected: true, onClick: local Function(){
					local Boolean is useSel: selectedEntryPath != '' && (!directoryMode || Dir:isDir(path: selectedEntryPath));
					local String is chosen: if({ useSel }, { selectedEntryPath }, { curDir });
					local Function is cb: onSelect;
					cb(chosen);
				}) as Node
			])
		);
		rootNode: Column(
			gapPt: 8.0,
			flexFlags: Array([false, false, true, false, false]),
			children: Array([topRow, createRow, table, statusLbl, footer])
		);
	}

	## Navigates to [path] and refreshes the directory listing.
	Function is setDirectory(String is path){
		local String is norm: path:trim():replaceAll(search: '\\', replacement: '/');
		if { norm == '' || !Dir:isDir(path: norm) } then { return; }
		if { norm:length() > 1 && norm:endsWith(suffix: '/') && !(Process:isWindows && norm:length() == 3 && norm:byteAt(index: 1) == 58) } then {
			norm: norm:substring(start: 0, end: norm:length() - 1);
		}
		curDir: norm;
		selectedEntryPath: norm;
		pathText:emit(value: norm);
		selectedText:emit(value: norm);
		statusText:emit(value: '');
		statusVisible:emit(value: false);
		syncLocationIndex(dir: norm);
		refreshListing();
		local Function is cb: onDirChange;
		cb(norm);
	}

	## Returns the currently browsed directory path.
	Function of String is currentDirectory(){
		return curDir;
	}

	local Function is goUp(){
		if { curDir == '' || curDir == '/' } then { return; }
		if { Process:isWindows && curDir:length() == 3 && curDir:byteAt(index: 1) == 58 } then { return; }
		local String is parent: Path:dirname(path: curDir):replaceAll(search: '\\', replacement: '/');
		if { parent != '' && parent != curDir && Dir:isDir(path: parent) } then {
			setDirectory(path: parent);
		}
	}

	local Function is createFolder(){
		local String is name: newFolderText:current():trim();
		if { name == '' } then { return; }
		if { name:contains(needle: '/') || name:contains(needle: '\\') } then {
			statusText:emit(value: 'Folder name cannot contain path separators.');
			statusVisible:emit(value: true);
			return;
		}
		local String is sep: if({ curDir:endsWith(suffix: '/') }, { '' }, { '/' });
		local String is target: "{{curDir}}{{sep}}{{name}}";
		if { !Dir:makeDirAll(path: target) && !Dir:isDir(path: target) } then {
			statusText:emit(value: "Could not create folder: {{name}}");
			statusVisible:emit(value: true);
			return;
		}
		newFolderOpen:emit(value: false);
		newFolderText:emit(value: '');
		setDirectory(path: target);
	}

	local Function is refreshListing(){
		local [TableRow] is out: [];
		local Array of String is entries: Dir:dirList(path: curDir);
		local Boolean is incHidden: showHiddenState:current();
		local String is sep: if({ curDir:endsWith(suffix: '/') }, { '' }, { '/' });
		times entries:length() { (Int is i)
			local String is name: entries:get(index: i, default: '');
			if { name != '' && name != '.' && name != '..' && (incHidden || !name:startsWith(prefix: '.')) } then {
				local String is full: "{{curDir}}{{sep}}{{name}}";
				local Boolean is isSubDir: Dir:isDir(path: full);
				if { !directoryMode || isSubDir } then {
					local String is kind: if({ isSubDir }, { 'Folder' }, { 'File' });
					out:push(item: TableRow(
						cells: Array([name, kind]),
						rowKey: full,
						canActivate: isSubDir || !directoryMode
					));
				}
			}
		}
		tableRows:emit(value: out);
	}

	## Measures the embedded [FileBrowserView] within [c].
	replace Function of Size is onMeasure(Constraints is c){
		return rootNode:measure(c: c);
	}

	## Arranges the embedded [FileBrowserView] within [bounds].
	replace Function is onArrange(Rect is bounds){
		rootNode:arrange(bounds: bounds);
	}
}
