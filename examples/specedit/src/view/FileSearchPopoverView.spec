#! Package specedit:view
#! Floating popover for File -> Search (find across files) with base-location selector and clickable results.

Class of BaseView is FileSearchPopoverView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', [as Dir(), as File(), as Process()]],
		['base', 'wardrobe', [ListView, Popover]],
		['base', 'wardrobe', 'file', FilePinnedLocations],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', EditorViewModel]
	];

	EditorViewModel is vm: ();
	Popover is popover: ();
	TextInput is queryInput: ();
	TextInput is filterInput: ();
	SelectDropdown is locationDropdown: ();
	Button is caseBtn: ();
	Button is wordBtn: ();
	Label is statusLabel: ();
	ListView is resultsList: ();
	FilePinnedLocations is pinned: ();

	Boolean is matchCase: false;
	Boolean is wholeWord: false;
	local Array of String is locationPaths: Array();
	local Array of String is resultPaths: Array();
	local Array of Int is resultLines: Array();
	local Array of Int is resultCols: Array();
	local Array of Int is resultLens: Array();
	local Int is maxResults: 200;
	local Int is maxFileBytes: 1048576;

	replace Function is init(EditorViewModel is vm, Node is anchor){
		:vm: vm;
		pinned: FilePinnedLocations();

		queryInput: TextInput(
			placeholder: SpecEditStrings:FILE_SEARCH_QUERY_PLACEHOLDER,
			clearable: true,
			onSubmit: local Function(String is _val){
				runSearch();
			}
		);
		caseBtn: Button(
			label: SpecEditStrings:FIND_CASE_LABEL,
			compact: true,
			selected: false,
			tooltip: SpecEditStrings:TOOLTIP_FIND_CASE,
			onClick: local Function(){
				matchCase: !matchCase;
				caseBtn:selected: matchCase;
				if { queryInput:text != '' } then { runSearch(); }
			}
		);
		wordBtn: Button(
			label: SpecEditStrings:FIND_WORD_LABEL,
			compact: true,
			selected: false,
			tooltip: SpecEditStrings:TOOLTIP_FIND_WORD,
			onClick: local Function(){
				wholeWord: !wholeWord;
				wordBtn:selected: wholeWord;
				if { queryInput:text != '' } then { runSearch(); }
			}
		);
		local Button is searchBtn: (
			label: SpecEditStrings:FILE_SEARCH_BTN_LABEL,
			compact: true,
			onClick: local Function(){
				runSearch();
			}
		);
		local Button is closeBtn: (
			label: SpecEditStrings:FIND_CLOSE_LABEL,
			compact: true,
			onClick: local Function(){
				close();
			}
		);

		locationDropdown: SelectDropdown();
		filterInput: TextInput(
			placeholder: SpecEditStrings:FILE_SEARCH_FILTER_PLACEHOLDER,
			clearable: true,
			onSubmit: local Function(String is _val){
				runSearch();
			}
		);
		statusLabel: Label(text: SpecEditStrings:FILE_SEARCH_EMPTY_HINT, muted: true);
		resultsList: ListView(
			heightPt: 230.0,
			minWidthPt: 480.0,
			onSelect: local Function(Int is idx){
				openResultAt(index: idx);
			}
		);

		local Row is hdrRow: (
			gapPt: 6.0,
			flexFlags: Array([true, false]),
			children: Array([
				Label(text: SpecEditStrings:FILE_SEARCH_TITLE, style: TextStyle:SUBTITLE, useTextStyle: true),
				closeBtn
			])
		);
		local Row is queryRow: (
			gapPt: 4.0,
			flexFlags: Array([true, false, false, false]),
			children: Array([queryInput, caseBtn, wordBtn, searchBtn])
		);
		local Row is baseRow: (
			gapPt: 6.0,
			flexFlags: Array([false, true, true]),
			children: Array([
				Label(text: SpecEditStrings:FILE_SEARCH_IN_LABEL, muted: true),
				locationDropdown,
				filterInput
			])
		);
		local Column is panel: (
			gapPt: 6.0,
			flexFlags: Array([false, false, false, false, true]),
			children: Array([hdrRow, queryRow, baseRow, statusLabel, resultsList])
		);

		popover: Popover(
			anchor: anchor,
			content: panel,
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: true,
			resizable: true,
			maxWidthPt: 580.0,
			maxHeightPt: 420.0
		);
	}

	local Function of String is baseName(String is path){
		if { path == '/' } then { return '/'; }
		local Int is i: path:length() - 1;
		while { i >= 0 && path:byteAt(index: i) != 47 } { i--; }
		local String is b: path:substring(start: i + 1, end: path:length());
		return if({ b == '' }, { path }, { b });
	}

	local Function is syncLocations(String is activeFilePath, String is treeRootDir){
		pinned:load();
		local Array of String is names: Array();
		local Array of String is paths: Array();
		local Int is bestIdx: -1;
		local Int is bestLen: -1;
		local Int is homeIdx: -1;

		times pinned:paths:length() { (Int is i)
			local String is nm: pinned:names:get(index: i);
			local String is pp: pinned:paths:get(index: i);
			names:add(item: nm);
			paths:add(item: pp);
			if { nm == 'Home' } then { homeIdx: i; }
			if { activeFilePath != '' } then {
				local Boolean is matches: false;
				if { activeFilePath == pp } then {
					matches: true;
				} else if { pp == '/' } then {
					matches: activeFilePath:startsWith(prefix: '/');
				} else {
					local String is pref: if({ pp:endsWith(suffix: '/') }, { pp }, { "{{pp}}/" });
					matches: activeFilePath:startsWith(prefix: pref);
				}
				if { matches && pp:length() > bestLen } then {
					bestLen: pp:length();
					bestIdx: i;
				}
			}
		}

		if { treeRootDir != '' && isDir(path: treeRootDir) } then {
			local Boolean is foundTree: false;
			times paths:length() { (Int is i)
				if { paths:get(index: i) == treeRootDir } then {
					foundTree: true;
					if { activeFilePath == '' } then { bestIdx: i; }
				}
			}
			if { !foundTree } then {
				names:add(item: baseName(path: treeRootDir));
				paths:add(item: treeRootDir);
				if { activeFilePath == '' } then { bestIdx: paths:length() - 1; }
			}
		}

		if { bestIdx < 0 } then {
			bestIdx: if({ homeIdx >= 0 }, { homeIdx }, { 0 });
		}
		locationPaths: paths;
		locationDropdown:options: names;
		locationDropdown:selectedIndex: bestIdx;
		locationDropdown:updatePopupHeight();
	}

	## Opens the File Search popover, defaulting the base folder to the closest pinned location.
	Function is open(String is activeFilePath, String is treeRootDir){
		if { popover:isOpen } then {
			close();
			return;
		}
		syncLocations(activeFilePath: activeFilePath, treeRootDir: treeRootDir);
		popover:setOpen(next: true);
		queryInput:setFocused(next: true);
	}

	## Closes the File Search popover.
	Function is close(){
		queryInput:setFocused(next: false);
		filterInput:setFocused(next: false);
		popover:setOpen(next: false);
	}

	local Function of Boolean is isWordByte(Int is b){
		return (b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122) || b == 95;
	}

	local Function of Boolean is isWholeWordAt(String is lineStr, Int is startCol, Int is endCol){
		if { startCol > 0 && isWordByte(b: lineStr:byteAt(index: startCol - 1) & 255) } then {
			return false;
		}
		if { endCol < lineStr:length() && isWordByte(b: lineStr:byteAt(index: endCol) & 255) } then {
			return false;
		}
		return true;
	}

	local Function of Boolean is isSkippedDir(String is name){
		if { name == '.' || name == '..' || name:startsWith(prefix: '.') } then { return true; }
		return name == 'node_modules' || name == 'build' || name == 'bin' || name == 'target';
	}

	local Function of Boolean is isMatchesFilter(String is fileName, String is filterSpec){
		local String is f: filterSpec:trim():toLower();
		if { f == '' || f == '*' } then { return true; }
		if { f:startsWith(prefix: '*') } then {
			local String is suf: f:substring(start: 1, end: f:length());
			return fileName:toLower():endsWith(suffix: suf);
		}
		return fileName:toLower():contains(needle: f);
	}

	local Function of Boolean is isLikelyBinary(String is content){
		local Int is checkLen: if({ content:length() < 512 }, { content:length() }, { 512 });
		local Int is i: 0;
		while { i < checkLen } {
			if { (content:byteAt(index: i) & 255) == 0 } then { return true; }
			i++;
		}
		return false;
	}

	local Function is searchFile(
		String is baseRoot,
		String is filePath,
		String is query,
		String is needle,
		Array of String is displayRows,
		Array of Int is fileMatchCounter
	){
		if { resultPaths:length() >= maxResults } then { return; }
		local Int is sz: fileSize(path: filePath);
		if { sz <= 0 || sz > maxFileBytes } then { return; }
		local String is content: fileRead(
			path: filePath,
			onSuccess: local Function(String is _s){},
			onError: local Function(Any is _err){},
			default: ''
		);
		if { content == '' || isLikelyBinary(content: content) } then { return; }

		local String is rel: if({ filePath:startsWith(prefix: baseRoot) }, {
			local String is r: filePath:substring(start: baseRoot:length(), end: filePath:length());
			if({ r:startsWith(prefix: '/') }, { r:substring(start: 1, end: r:length()) }, { r })
		}, {
			filePath
		});

		local Array of String is fileLines: content:lines();
		local Boolean is fileHadMatch: false;
		local Int is qLen: query:length();
		local Int is li: 0;
		while { li < fileLines:length() && resultPaths:length() < maxResults } {
			local String is rawLine: fileLines:get(index: li);
			local String is hay: if({ matchCase }, { rawLine }, { rawLine:toLower() });
			local Int is col: hay:indexOf(search: needle, default: -1);
			local Boolean is matched: false;
			while { col >= 0 && !matched } {
				if { !wholeWord || isWholeWordAt(lineStr: rawLine, startCol: col, endCol: col + qLen) } then {
					matched: true;
				} else {
					local Int is nextRel: if({ col + 1 < hay:length() }, {
						hay:substring(start: col + 1, end: hay:length()):indexOf(search: needle, default: -1)
					}, { -1 });
					col: if({ nextRel >= 0 }, { col + 1 + nextRel }, { -1 });
				}
			}
			if { matched } then {
				fileHadMatch: true;
				local String is preview: rawLine:trim();
				if { preview:length() > 72 } then {
					preview: "{{preview:substring(start: 0, end: 72)}}...";
				}
				displayRows:add(item: "{{rel}}:{{li + 1}}  {{preview}}");
				resultPaths:add(item: filePath);
				resultLines:add(item: li);
				resultCols:add(item: col);
				resultLens:add(item: qLen);
			}
			li++;
		}
		if { fileHadMatch } then {
			fileMatchCounter:set(index: 0, item: fileMatchCounter:get(index: 0) + 1);
		}
	}

	local Function is walkDir(
		String is baseRoot,
		String is curDir,
		String is filterSpec,
		String is query,
		String is needle,
		Array of String is displayRows,
		Array of Int is fileMatchCounter,
		Int is depth
	){
		if { depth > 12 || resultPaths:length() >= maxResults } then { return; }
		local Array of String is entries: dirList(path: curDir);
		local Int is i: 0;
		while { i < entries:length() && resultPaths:length() < maxResults } {
			local String is name: entries:get(index: i);
			if { !isSkippedDir(name: name) } then {
				local String is full: if({ curDir:endsWith(suffix: '/') }, { "{{curDir}}{{name}}" }, { "{{curDir}}/{{name}}" });
				if { isDir(path: full) } then {
					walkDir(
						baseRoot: baseRoot,
						curDir: full,
						filterSpec: filterSpec,
						query: query,
						needle: needle,
						displayRows: displayRows,
						fileMatchCounter: fileMatchCounter,
						depth: depth + 1
					);
				} else if { isMatchesFilter(fileName: name, filterSpec: filterSpec) } then {
					searchFile(
						baseRoot: baseRoot,
						filePath: full,
						query: query,
						needle: needle,
						displayRows: displayRows,
						fileMatchCounter: fileMatchCounter
					);
				}
			}
			i++;
		}
	}

	## Executes the across-files search from the selected base directory.
	Function is runSearch(){
		resultPaths: Array();
		resultLines: Array();
		resultCols: Array();
		resultLens: Array();
		local Array of String is displayRows: Array();

		local String is query: queryInput:text;
		if { query == '' } then {
			resultsList:setItems(next: displayRows);
			statusLabel:text: SpecEditStrings:FILE_SEARCH_EMPTY_HINT;
			return;
		}

		local Int is selIdx: locationDropdown:selectedIndex;
		local String is baseRoot: if({ selIdx >= 0 && selIdx < locationPaths:length() }, {
			locationPaths:get(index: selIdx)
		}, {
			getEnv(key: 'HOME', default: '/')
		});
		local String is needle: if({ matchCase }, { query }, { query:toLower() });
		local Array of Int is fileMatchCounter: Array([0]);
		walkDir(
			baseRoot: baseRoot,
			curDir: baseRoot,
			filterSpec: filterInput:text,
			query: query,
			needle: needle,
			displayRows: displayRows,
			fileMatchCounter: fileMatchCounter,
			depth: 0
		);

		resultsList:setItems(next: displayRows);
		local Int is hits: resultPaths:length();
		if { hits == 0 } then {
			statusLabel:text: SpecEditStrings:FILE_SEARCH_NO_RESULTS;
		} else {
			local String is capNote: if({ hits >= maxResults }, { " (limit {{maxResults}})" }, { '' });
			statusLabel:text: "{{hits}} match(es) in {{fileMatchCounter:get(index: 0)}} file(s){{capNote}}";
		}
	}

	local Function is openResultAt(Int is index){
		if { index < 0 || index >= resultPaths:length() } then { return; }
		local String is p: resultPaths:get(index: index);
		local Int is ln: resultLines:get(index: index);
		local Int is col: resultCols:get(index: index);
		local Int is len: resultLens:get(index: index);
		close();
		vm:openFileSearchResult(path: p, line: ln, col: col, length: len);
	}
}
