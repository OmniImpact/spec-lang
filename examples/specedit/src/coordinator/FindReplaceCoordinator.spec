#! Package specedit:coordinator
#! Coordinator owning in-editor Find & Replace matching, regex compilation, navigation, and replacement.

Class of BaseCoordinator, IFindReplaceCoordinator is FindReplaceCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'regex', ArexPattern],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', IFindReplaceCoordinator]
	];

	BoolEmitter is open: (initial: false);
	BoolEmitter is replaceMode: (initial: false);
	BoolEmitter is findInputFocused: (initial: false);
	BoolEmitter is replaceInputFocused: (initial: false);
	TextEmitter is countText: (initial: '');
	BoolEmitter is matchCase: (initial: false);
	BoolEmitter is wholeWord: (initial: false);
	BoolEmitter is useRegex: (initial: false);
	BoolEmitter is replaceEnabled: (initial: false);
	BoolEmitter is hasMatches: (initial: false);

	String is findQuery: '';
	String is replaceQuery: '';
	Array of Int is matchStartLines: Array();
	Array of Int is matchStartCols: Array();
	Array of Int is matchEndLines: Array();
	Array of Int is matchEndCols: Array();
	Int is currentMatchIdx: -1;
	Int is searchOriginLine: 0;
	Int is searchOriginCol: 0;
	Boolean is invalidRegex: false;

	Function of Boolean is writableProvider: local Function of Boolean(){ false };
	Function of Int is lineCountProvider: local Function of Int(){ 0 };
	Function of String is lineTextProvider: local Function of String(Int is _idx){ '' };
	Function of Int is cursorLineProvider: local Function of Int(){ 0 };
	Function of Int is cursorColProvider: local Function of Int(){ 0 };
	Function of Boolean is darkThemeProvider: local Function of Boolean(){ true };
	Function is clearHighlightsFn: local Function(){};
	Function is addHighlightFn: local Function(Int is _sl, Int is _sc, Int is _el, Int is _ec, Int is _r, Int is _g, Int is _b, Int is _a){};
	Function is selectRangeFn: local Function(Int is _sl, Int is _sc, Int is _el, Int is _ec){};
	Function is replaceRangeFn: local Function(Int is _sl, Int is _sc, Int is _el, Int is _ec, String is _rep){};
	Function is focusEditorFn: local Function(Boolean is _focused){};

	## Binds editor buffer callbacks so matching, highlighting, and replacement run in the ViewModel.
	Function is bindTarget(
		Function of Boolean is isWritable,
		Function of Int is lineCount,
		Function of String is lineText,
		Function of Int is cursorLine,
		Function of Int is cursorCol,
		Function of Boolean is isDarkTheme,
		Function is clearHighlights,
		Function is addHighlight,
		Function is selectRange,
		Function is replaceRange,
		Function is focusEditor
	){
		writableProvider: isWritable;
		lineCountProvider: lineCount;
		lineTextProvider: lineText;
		cursorLineProvider: cursorLine;
		cursorColProvider: cursorCol;
		darkThemeProvider: isDarkTheme;
		clearHighlightsFn: clearHighlights;
		addHighlightFn: addHighlight;
		selectRangeFn: selectRange;
		replaceRangeFn: replaceRange;
		focusEditorFn: focusEditor;
	}

	## Resets bound editor buffer callbacks to no-ops on teardown.
	Function is unbindTarget(){
		writableProvider: local Function of Boolean(){ false };
		lineCountProvider: local Function of Int(){ 0 };
		lineTextProvider: local Function of String(Int is _idx){ '' };
		cursorLineProvider: local Function of Int(){ 0 };
		cursorColProvider: local Function of Int(){ 0 };
		darkThemeProvider: local Function of Boolean(){ true };
		clearHighlightsFn: local Function(){};
		addHighlightFn: local Function(Int is _sl, Int is _sc, Int is _el, Int is _ec, Int is _r, Int is _g, Int is _b, Int is _a){};
		selectRangeFn: local Function(Int is _sl, Int is _sc, Int is _el, Int is _ec){};
		replaceRangeFn: local Function(Int is _sl, Int is _sc, Int is _el, Int is _ec, String is _rep){};
		focusEditorFn: local Function(Boolean is _focused){};
	}

	replace Function of BoolEmitter is getOpen(){ open }
	replace Function of BoolEmitter is getReplaceMode(){ replaceMode }
	replace Function of BoolEmitter is getFindInputFocused(){ findInputFocused }
	replace Function of BoolEmitter is getReplaceInputFocused(){ replaceInputFocused }
	replace Function of TextEmitter is getCountText(){ countText }
	replace Function of BoolEmitter is getMatchCase(){ matchCase }
	replace Function of BoolEmitter is getWholeWord(){ wholeWord }
	replace Function of BoolEmitter is getUseRegex(){ useRegex }
	replace Function of BoolEmitter is getReplaceEnabled(){ replaceEnabled }
	replace Function of BoolEmitter is getHasMatches(){ hasMatches }

	## Opens Find mode, or closes if Find mode is already active.
	Function is openFind(){
		if { open:current() && !replaceMode:current() } then {
			close();
			return;
		}
		searchOriginLine: cursorLineProvider();
		searchOriginCol: cursorColProvider();
		replaceMode:emit(value: false);
		open:emit(value: true);
		findInputFocused:emit(value: true);
		replaceInputFocused:emit(value: false);
		focusEditorFn(false);
		refreshMatches(jumpToNearest: true);
	}

	## Opens Replace mode, or closes if Replace mode is already active.
	Function is openReplace(){
		if { open:current() && replaceMode:current() } then {
			close();
			return;
		}
		searchOriginLine: cursorLineProvider();
		searchOriginCol: cursorColProvider();
		replaceMode:emit(value: true);
		open:emit(value: true);
		findInputFocused:emit(value: true);
		replaceInputFocused:emit(value: false);
		focusEditorFn(false);
		refreshMatches(jumpToNearest: true);
	}

	replace Function is close(){
		if { !open:current() } then { return; }
		open:emit(value: false);
		findInputFocused:emit(value: false);
		replaceInputFocused:emit(value: false);
		clearHighlightsFn();
		focusEditorFn(true);
	}

	replace Function is onFindSubmit(String is _val){ findNext(); }
	replace Function is onReplaceSubmit(String is _val){ replaceCurrent(); }

	replace Function is onFindQueryChanged(String is query){
		findQuery: query;
		refreshMatches(jumpToNearest: true);
	}

	replace Function is onReplaceQueryChanged(String is replacement){
		replaceQuery: replacement;
	}

	replace Function is toggleMatchCase(){
		matchCase:emit(value: !matchCase:current());
		refreshMatches(jumpToNearest: true);
	}

	replace Function is toggleWholeWord(){
		wholeWord:emit(value: !wholeWord:current());
		refreshMatches(jumpToNearest: true);
	}

	replace Function is toggleRegex(){
		useRegex:emit(value: !useRegex:current());
		refreshMatches(jumpToNearest: true);
	}

	replace Function is setReplaceMode(Boolean is next){
		replaceMode:emit(value: next);
	}

	## Recomputes matches if the panel is currently open (e.g. after document edits).
	Function is refreshIfOpen(){
		if { open:current() } then { refreshMatches(jumpToNearest: false); }
	}

	local Function of Boolean is isWordByte(Int is b){
		(b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122) || b == 95
	}

	local Function of Boolean is isWholeWordAt(String is lineStr, Int is startCol, Int is endCol){
		if { startCol > 0 && isWordByte(b: lineStr:byteAt(index: startCol - 1) & 255) } then { return false; }
		if { endCol < lineStr:length() && isWordByte(b: lineStr:byteAt(index: endCol) & 255) } then { return false; }
		true
	}

	local Function is collectMatchesForLine(Int is lineIdx, String is lineStr, String is query, String is needle){
		local Int is qLen: query:length();
		if { useRegex:current() } then {
			local String is flags: if({ matchCase:current() }, { '' }, { 'i' });
			local ArexPattern is pat: ArexPattern:compile(pattern: query as Str, flags: flags as Str);
			if { pat:hasError() } then {
				invalidRegex: true;
				return;
			}
			pat:rFindAllSync(input: lineStr as Str, result: local Function(Array of Array of Int is spans){
				times spans:length() { (Int is si)
					local Array of Int is sp: spans:get(index: si);
					if { sp:length() >= 2 } then {
						local Int is ms: sp:get(index: 0);
						local Int is me: sp:get(index: 1);
						if { me > ms && (!wholeWord:current() || isWholeWordAt(lineStr: lineStr, startCol: ms, endCol: me)) } then {
							matchStartLines:add(item: lineIdx);
							matchStartCols:add(item: ms);
							matchEndLines:add(item: lineIdx);
							matchEndCols:add(item: me);
						}
					}
				}
			});
			return;
		}
		local String is hay: if({ matchCase:current() }, { lineStr }, { lineStr:toLower() });
		local Int is pos: 0;
		local Int is hayLen: hay:length();
		while { pos <= hayLen - qLen } {
			local Int is relFound: hay:substring(start: pos, end: hayLen):indexOf(search: needle, default: -1);
			if { relFound < 0 } then {
				pos: hayLen + 1;
			} else {
				local Int is found: pos + relFound;
				local Int is endC: found + qLen;
				if { !wholeWord:current() || isWholeWordAt(lineStr: lineStr, startCol: found, endCol: endC) } then {
					matchStartLines:add(item: lineIdx);
					matchStartCols:add(item: found);
					matchEndLines:add(item: lineIdx);
					matchEndCols:add(item: endC);
				}
				pos: found + if({ qLen > 0 }, { qLen }, { 1 });
			}
		}
	}

	local Function is updateActionEmitters(){
		local Boolean is anyMatch: matchStartLines:length() > 0;
		hasMatches:emit(value: anyMatch);
		replaceEnabled:emit(value: anyMatch && writableProvider());
	}

	local Function is applyHighlights(Boolean is selectCurrent){
		clearHighlightsFn();
		local Int is total: matchStartLines:length();
		local Boolean is isDark: darkThemeProvider();
		local Int is baseA: if({ isDark }, { 45 }, { 72 });
		local Int is activeA: if({ isDark }, { 95 }, { 145 });

		local Int is i: 0;
		while { i < total } {
			local Boolean is isActive: i == currentMatchIdx;
			local Int is cr: 255;
			local Int is cg: if({ isActive }, { 167 }, { 213 });
			local Int is cb: if({ isActive }, { 38 }, { 79 });
			local Int is ca: if({ isActive }, { activeA }, { baseA });
			addHighlightFn(
				matchStartLines:get(index: i),
				matchStartCols:get(index: i),
				matchEndLines:get(index: i),
				matchEndCols:get(index: i),
				cr,
				cg,
				cb,
				ca
			);
			i++;
		}
		if { total > 0 && currentMatchIdx >= 0 && currentMatchIdx < total } then {
			countText:emit(value: "{{currentMatchIdx + 1}} of {{total}}");
			if { selectCurrent } then {
				selectRangeFn(
					matchStartLines:get(index: currentMatchIdx),
					matchStartCols:get(index: currentMatchIdx),
					matchEndLines:get(index: currentMatchIdx),
					matchEndCols:get(index: currentMatchIdx)
				);
			}
		} else {
			countText:emit(value: if({ findQuery == '' }, { '' }, { SpecEditStrings:FIND_NO_RESULTS }));
		}
		updateActionEmitters();
	}

	## Recomputes all matches in the active document and updates highlights and status emitters.
	Function is refreshMatches(Boolean is jumpToNearest){
		matchStartLines: Array();
		matchStartCols: Array();
		matchEndLines: Array();
		matchEndCols: Array();
		currentMatchIdx: -1;
		invalidRegex: false;
		clearHighlightsFn();

		if { findQuery == '' } then {
			countText:emit(value: '');
			updateActionEmitters();
			return;
		}

		local String is needle: if({ matchCase:current() }, { findQuery }, { findQuery:toLower() });
		local Int is lines: lineCountProvider();
		local Int is li: 0;
		while { li < lines } {
			collectMatchesForLine(lineIdx: li, lineStr: lineTextProvider(li), query: findQuery, needle: needle);
			li++;
		}

		local Int is total: matchStartLines:length();
		if { invalidRegex } then {
			countText:emit(value: 'Invalid regex');
			updateActionEmitters();
			return;
		}
		if { total == 0 } then {
			countText:emit(value: SpecEditStrings:FIND_NO_RESULTS);
			updateActionEmitters();
			return;
		}

		if { jumpToNearest } then {
			local Int is best: 0;
			local Int is mi: 0;
			local Boolean is picked: false;
			while { mi < total && !picked } {
				local Int is ml: matchStartLines:get(index: mi);
				local Int is mc: matchStartCols:get(index: mi);
				if { ml > searchOriginLine || (ml == searchOriginLine && mc >= searchOriginCol) } then {
					best: mi;
					picked: true;
				}
				mi++;
			}
			currentMatchIdx: best;
		} else {
			currentMatchIdx: 0;
		}

		applyHighlights(selectCurrent: jumpToNearest);
	}

	replace Function is findNext(){
		local Int is total: matchStartLines:length();
		if { total == 0 } then {
			refreshMatches(jumpToNearest: true);
			return;
		}
		currentMatchIdx: (currentMatchIdx + 1) % total;
		applyHighlights(selectCurrent: true);
	}

	replace Function is findPrev(){
		local Int is total: matchStartLines:length();
		if { total == 0 } then {
			refreshMatches(jumpToNearest: true);
			return;
		}
		currentMatchIdx: (currentMatchIdx - 1 + total) % total;
		applyHighlights(selectCurrent: true);
	}

	replace Function is replaceCurrent(){
		local Int is total: matchStartLines:length();
		if { total == 0 || currentMatchIdx < 0 || currentMatchIdx >= total || !writableProvider() } then { return; }
		replaceRangeFn(
			matchStartLines:get(index: currentMatchIdx),
			matchStartCols:get(index: currentMatchIdx),
			matchEndLines:get(index: currentMatchIdx),
			matchEndCols:get(index: currentMatchIdx),
			replaceQuery
		);
		refreshMatches(jumpToNearest: true);
	}

	replace Function is replaceAll(){
		local Int is total: matchStartLines:length();
		if { total == 0 || !writableProvider() } then { return; }
		downto (total - 1) 0 { (Int is i)
			replaceRangeFn(
				matchStartLines:get(index: i),
				matchStartCols:get(index: i),
				matchEndLines:get(index: i),
				matchEndCols:get(index: i),
				replaceQuery
			);
		}
		refreshMatches(jumpToNearest: false);
	}
}
