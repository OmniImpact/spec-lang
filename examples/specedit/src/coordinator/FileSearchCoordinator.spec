#! Package specedit:coordinator
#! Coordinator owning Find Across Files directory traversal, filtering, matching, and reactive emitters.

Class of BaseCoordinator, IFileSearchCoordinator is FileSearchCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', Time],
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, StringListEmitter, TextEmitter]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', [
			IFileSearchCoordinator, IFileStore, IPinnedLocations, NoOpFileStore, NoOpPinnedLocations
		]]
	];

	BoolEmitter is open: (initial: false);
	BoolEmitter is searching: (initial: false);
	BoolEmitter is queryInputFocused: (initial: false);
	BoolEmitter is filterInputFocused: (initial: false);
	BoolEmitter is matchCase: (initial: false);
	BoolEmitter is wholeWord: (initial: false);
	TextEmitter is statusText: (initial: SpecEditStrings:FILE_SEARCH_EMPTY_HINT);
	StringListEmitter is locationLabels: (initial: []);
	IntEmitter is selectedLocationIndex: (initial: 0);
	ListEmitter of Array of String is resultRows: (initial: []);

	IFileStore is fileStore: NoOpFileStore();
	IPinnedLocations is pinned: NoOpPinnedLocations();
	String is queryText: '';
	String is filterText: '';
	Array of String is locationPaths: Array();
	Array of String is resultPaths: Array();
	Array of Int is resultLines: Array();
	Array of Int is resultCols: Array();
	Array of Int is resultLens: Array();
	Int is maxResults: 200;
	Int is maxFileBytes: 1048576;

	local Boolean is incrementalMode: false;
	local Boolean is searchActive: false;
	local String is activeBaseRoot: '';
	local String is activeQuery: '';
	local String is activeNeedle: '';
	local String is activeFilter: '';
	local Array of String is pendingDirs: Array();
	local Array of Int is pendingDepths: Array();
	local Array of String is pendingFiles: Array();
	local [Array of String] is activeRows: [];
	local Int is activeFileMatches: 0;
	local Int is lastEmittedRowCount: 0;
	local Time is searchClock: ();

	Function of String is activeFileProvider: local Function of String(){ '' };
	Function of String is treeRootProvider: local Function of String(){ '' };
	Function is openResultHandler: local Function(String is _p, Int is _ln, Int is _col, Int is _len){};

	replace Function is init(
		IFileStore is fileStore: NoOpFileStore(),
		Function of String is activeFileProvider: local Function of String(){ '' },
		Function of String is treeRootProvider: local Function of String(){ '' },
		Function is onOpenResult: local Function(String is _p, Int is _ln, Int is _col, Int is _len){}
	){
		:fileStore: fileStore;
		:activeFileProvider: activeFileProvider;
		:treeRootProvider: treeRootProvider;
		openResultHandler: onOpenResult;
	}

	replace Function of BoolEmitter is getOpen(){ open }
	replace Function of BoolEmitter is getSearching(){ searching }
	replace Function of BoolEmitter is getQueryInputFocused(){ queryInputFocused }
	replace Function of BoolEmitter is getFilterInputFocused(){ filterInputFocused }
	replace Function of BoolEmitter is getMatchCase(){ matchCase }
	replace Function of BoolEmitter is getWholeWord(){ wholeWord }
	replace Function of TextEmitter is getStatusText(){ statusText }
	replace Function of StringListEmitter is getLocationLabels(){ locationLabels }
	replace Function of IntEmitter is getSelectedLocationIndex(){ selectedLocationIndex }
	replace Function of ListEmitter of Array of String is getResultRows(){ resultRows }

	## Enables or disables frame-sliced incremental searching for live UI sessions.
	Function is setIncrementalMode(Boolean is enabled){
		incrementalMode: enabled;
	}

	replace Function is setOpen(Boolean is next){
		if { next } then {
			if { !open:current() } then {
				syncLocations(activeFilePath: activeFileProvider(), treeRootDir: treeRootProvider());
				open:emit(value: true);
				queryInputFocused:emit(value: true);
				filterInputFocused:emit(value: false);
			}
		} else {
			close();
		}
	}

	## Opens or toggles the File Search popover, syncing pinned locations on open.
	Function is toggle(){
		if { open:current() } then {
			close();
			return;
		}
		syncLocations(activeFilePath: activeFileProvider(), treeRootDir: treeRootProvider());
		open:emit(value: true);
		queryInputFocused:emit(value: true);
		filterInputFocused:emit(value: false);
	}

	replace Function is close(){
		cancelActiveSearch();
		open:emit(value: false);
		queryInputFocused:emit(value: false);
		filterInputFocused:emit(value: false);
	}

	local Function is cancelActiveSearch(){
		searchActive: false;
		pendingDirs: Array();
		pendingDepths: Array();
		pendingFiles: Array();
		if { searching:current() } then {
			searching:emit(value: false);
		}
	}

	replace Function is onQueryChanged(String is query){ queryText: query; }
	replace Function is onFilterChanged(String is filter){ filterText: filter; }
	replace Function is onSearchSubmit(String is _val){ runSearch(); }

	replace Function is toggleMatchCase(){
		matchCase:emit(value: !matchCase:current());
		if { queryText != '' } then { runSearch(); }
	}

	replace Function is toggleWholeWord(){
		wholeWord:emit(value: !wholeWord:current());
		if { queryText != '' } then { runSearch(); }
	}

	replace Function is selectLocation(Int is idx){
		selectedLocationIndex:emit(value: idx);
		if { queryText != '' } then { runSearch(); }
	}

	local Function of String is baseName(String is path){
		if { path == '/' } then { return '/'; }
		local Int is i: path:length() - 1;
		while { i >= 0 && path:byteAt(index: i) != 47 } { i--; }
		local String is b: path:substring(start: i + 1, end: path:length());
		return if({ b == '' }, { path }, { b });
	}

	## Refreshes pinned locations and chooses the best matching base directory.
	Function is syncLocations(String is activeFilePath, String is treeRootDir){
		pinned: fileStore:loadPinnedLocations();
		local [String] is names: [];
		local Array of String is paths: Array();
		local Int is bestIdx: -1;
		local Int is bestLen: -1;
		local Int is homeIdx: -1;

		local Array of String is pinnedPaths: pinned:paths();
		local Array of String is pinnedNames: pinned:names();
		times pinnedPaths:length() { (Int is i)
			local String is nm: pinnedNames:get(index: i);
			local String is pp: pinnedPaths:get(index: i);
			names:push(item: nm);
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

		if { treeRootDir != '' && fileStore:isDir(path: treeRootDir) } then {
			local String is treePref: if({ treeRootDir:endsWith(suffix: '/') }, { treeRootDir }, { "{{treeRootDir}}/" });
			local Boolean is treeMatches: activeFilePath == '' || activeFilePath == treeRootDir || activeFilePath:startsWith(prefix: treePref);
			local Boolean is foundTree: false;
			times paths:length() { (Int is i)
				if { paths:get(index: i) == treeRootDir } then {
					foundTree: true;
					if { treeMatches && (activeFilePath == '' || treeRootDir:length() > bestLen) } then {
						bestLen: treeRootDir:length();
						bestIdx: i;
					}
				}
			}
			if { !foundTree } then {
				names:push(item: baseName(path: treeRootDir));
				paths:add(item: treeRootDir);
				if { treeMatches && (activeFilePath == '' || treeRootDir:length() > bestLen) } then {
					bestLen: treeRootDir:length();
					bestIdx: paths:length() - 1;
				}
			}
		}

		if { bestIdx < 0 } then {
			bestIdx: if({ homeIdx >= 0 }, { homeIdx }, { 0 });
		}
		locationPaths: paths;
		locationLabels:emit(value: names);
		selectedLocationIndex:emit(value: bestIdx);
	}

	local Function of Boolean is isWordByte(Int is b){
		(b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122) || b == 95
	}

	local Function of Boolean is isWholeWordAt(String is lineStr, Int is startCol, Int is endCol){
		if { startCol > 0 && isWordByte(b: lineStr:byteAt(index: startCol - 1) & 255) } then { return false; }
		if { endCol < lineStr:length() && isWordByte(b: lineStr:byteAt(index: endCol) & 255) } then { return false; }
		true
	}

	local Function of Boolean is isSkippedDir(String is name){
		if { name == '.' || name == '..' || name:startsWith(prefix: '.') } then { return true; }
		name == 'node_modules' || name == 'build' || name == 'bin' || name == 'target'
	}

	local Function of Boolean is isMatchesFilter(String is fileName, String is filterSpec){
		local String is f: filterSpec:trim():toLower();
		if { f == '' || f == '*' } then { return true; }
		if { f:startsWith(prefix: '*') } then {
			return fileName:toLower():endsWith(suffix: f:substring(start: 1, end: f:length()));
		}
		fileName:toLower():contains(needle: f)
	}

	local Function of Boolean is isLikelyBinary(String is content){
		local Int is checkLen: if({ content:length() < 512 }, { content:length() }, { 512 });
		local Int is i: 0;
		while { i < checkLen } {
			if { (content:byteAt(index: i) & 255) == 0 } then { return true; }
			i++;
		}
		false
	}

	local Function is searchFileIntoRows(String is filePath){
		if { resultPaths:length() >= maxResults } then { return; }
		local Int is sz: fileStore:fileSize(path: filePath);
		if { sz <= 0 || sz > maxFileBytes } then { return; }
		local String is content: fileStore:readText(path: filePath, default: '');
		if { content == '' || isLikelyBinary(content: content) } then { return; }

		local String is rel: if({ filePath:startsWith(prefix: activeBaseRoot) }, {
			local String is r: filePath:substring(start: activeBaseRoot:length(), end: filePath:length());
			if({ r:startsWith(prefix: '/') }, { r:substring(start: 1, end: r:length()) }, { r })
		}, { filePath });

		local Array of String is fileLines: content:lines();
		local Boolean is fileHadMatch: false;
		local Int is qLen: activeQuery:length();
		local Int is li: 0;
		while { li < fileLines:length() && resultPaths:length() < maxResults } {
			local String is rawLine: fileLines:get(index: li);
			local String is hay: if({ matchCase:current() }, { rawLine }, { rawLine:toLower() });
			local Int is col: hay:indexOf(search: activeNeedle, default: -1);
			local Boolean is matched: false;
			while { col >= 0 && !matched } {
				if { !wholeWord:current() || isWholeWordAt(lineStr: rawLine, startCol: col, endCol: col + qLen) } then {
					matched: true;
				} else {
					local Int is nextRel: if({ col + 1 < hay:length() }, {
						hay:substring(start: col + 1, end: hay:length()):indexOf(search: activeNeedle, default: -1)
					}, { -1 });
					col: if({ nextRel >= 0 }, { col + 1 + nextRel }, { -1 });
				}
			}
			if { matched } then {
				fileHadMatch: true;
				local String is preview: rawLine:trim();
				if { preview:length() > 96 } then { preview: "{{preview:substring(start: 0, end: 96)}}..."; }
				activeRows:push(item: Array([rel, "{{li + 1}}", preview]));
				resultPaths:add(item: filePath);
				resultLines:add(item: li);
				resultCols:add(item: col);
				resultLens:add(item: qLen);
			}
			li++;
		}
		if { fileHadMatch } then {
			activeFileMatches: activeFileMatches + 1;
		}
	}

	local Function is expandNextDir(){
		if { pendingDirs:length() == 0 } then { return; }
		local Int is lastIdx: pendingDirs:length() - 1;
		local String is curDir: pendingDirs:get(index: lastIdx);
		local Int is depth: pendingDepths:get(index: lastIdx);
		pendingDirs:removeAt(index: lastIdx);
		pendingDepths:removeAt(index: lastIdx);
		if { depth > 12 } then { return; }

		local Array of String is entries: fileStore:listDir(path: curDir);
		local Int is i: entries:length() - 1;
		while { i >= 0 } {
			local String is name: entries:get(index: i);
			if { !isSkippedDir(name: name) } then {
				local String is full: if({ curDir:endsWith(suffix: '/') }, { "{{curDir}}{{name}}" }, { "{{curDir}}/{{name}}" });
				if { fileStore:isDir(path: full) } then {
					pendingDirs:add(item: full);
					pendingDepths:add(item: depth + 1);
				} else if { isMatchesFilter(fileName: name, filterSpec: activeFilter) } then {
					pendingFiles:add(item: full);
				}
			}
			i--;
		}
	}

	local Function is finishSearch(){
		searchActive: false;
		pendingDirs: Array();
		pendingDepths: Array();
		pendingFiles: Array();
		resultRows:emit(value: activeRows);
		lastEmittedRowCount: activeRows:length();
		searching:emit(value: false);
		local Int is hits: resultPaths:length();
		if { hits == 0 } then {
			statusText:emit(value: SpecEditStrings:FILE_SEARCH_NO_RESULTS);
		} else {
			local String is capNote: if({ hits >= maxResults }, { " (limit {{maxResults}})" }, { '' });
			statusText:emit(value: "{{hits}} match(es) in {{activeFileMatches}} file(s){{capNote}}");
		}
	}

	## Advances an active incremental search for up to [budgetMs] milliseconds.
	## Returns `true` while search work remains.
	Function of Boolean is stepSearch(Int is budgetMs: 8){
		if { !searchActive } then { return false; }
		local Int is startMs: searchClock:nowMs();
		while { resultPaths:length() < maxResults && (pendingFiles:length() > 0 || pendingDirs:length() > 0) } {
			if { pendingFiles:length() > 0 } then {
				local Int is lastF: pendingFiles:length() - 1;
				local String is fp: pendingFiles:get(index: lastF);
				pendingFiles:removeAt(index: lastF);
				searchFileIntoRows(filePath: fp);
			} else {
				expandNextDir();
			}
			if { budgetMs > 0 && (searchClock:nowMs() - startMs) >= budgetMs } then {
				if { activeRows:length() != lastEmittedRowCount } then {
					resultRows:emit(value: activeRows);
					lastEmittedRowCount: activeRows:length();
				}
				return true;
			}
		}
		finishSearch();
		return false;
	}

	replace Function is runSearch(){
		cancelActiveSearch();
		resultPaths: Array();
		resultLines: Array();
		resultCols: Array();
		resultLens: Array();
		activeRows: [];
		activeFileMatches: 0;
		lastEmittedRowCount: 0;

		if { queryText == '' } then {
			resultRows:emit(value: activeRows);
			statusText:emit(value: SpecEditStrings:FILE_SEARCH_EMPTY_HINT);
			return;
		}

		local Int is selIdx: selectedLocationIndex:current();
		activeBaseRoot: if({ selIdx >= 0 && selIdx < locationPaths:length() }, {
			locationPaths:get(index: selIdx)
		}, {
			fileStore:getEnv(key: 'HOME', default: '/')
		});
		activeQuery: queryText;
		activeNeedle: if({ matchCase:current() }, { queryText }, { queryText:toLower() });
		activeFilter: filterText;
		pendingDirs: Array([activeBaseRoot]);
		pendingDepths: Array([0]);
		pendingFiles: Array();
		searchActive: true;
		resultRows:emit(value: activeRows);
		searching:emit(value: true);
		statusText:emit(value: SpecEditStrings:FILE_SEARCH_SEARCHING);

		if { !incrementalMode } then {
			stepSearch(budgetMs: 0);
		}
	}

	replace Function is selectResult(Int is idx){
		if { idx < 0 || idx >= resultPaths:length() } then { return; }
		local String is p: resultPaths:get(index: idx);
		local Int is ln: resultLines:get(index: idx);
		local Int is col: resultCols:get(index: idx);
		local Int is len: resultLens:get(index: idx);
		openResultHandler(p, ln, col, len);
	}
}
