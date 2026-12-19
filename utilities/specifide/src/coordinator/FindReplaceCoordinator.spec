#! Package specifide:coordinator
#! Coordinator owning inline Find & Replace matching, regex compilation, navigation, and replacement.

## Implements [IFindReplaceCoordinator] over the injected [IEditorHost].
Class of IFindReplaceCoordinator is FindReplaceCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'regex', ArexPattern],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [IEditorHost, IFindReplaceCoordinator, NoOpEditorHost]]
	];

	local IEditorHost is host: NoOpEditorHost();
	local BoolEmitter is open: (initial: false);
	local BoolEmitter is replaceMode: (initial: false);
	local BoolEmitter is findInputFocused: (initial: false);
	local BoolEmitter is replaceInputFocused: (initial: false);
	local TextEmitter is countText: (initial: '');
	local BoolEmitter is matchCase: (initial: false);
	local BoolEmitter is wholeWord: (initial: false);
	local BoolEmitter is useRegex: (initial: false);
	local BoolEmitter is replaceEnabled: (initial: false);
	local BoolEmitter is hasMatches: (initial: false);

	local String is findQuery: '';
	local String is replaceQuery: '';
	local Array of Int is matchSL: Array();
	local Array of Int is matchSC: Array();
	local Array of Int is matchEL: Array();
	local Array of Int is matchEC: Array();
	local Int is curIdx: -1;
	local Int is originLine: 0;
	local Int is originCol: 0;
	local Boolean is invalidRegex: false;

	## Binds the [IEditorHost] port for buffer queries and highlights.
	Function is bindHost(IEditorHost is host){
		:host: host;
	}

	## Detaches the bound [IEditorHost] port.
	Function is unbindHost(){
		host: NoOpEditorHost();
	}

	replace Function of BoolEmitter is getOpen(){ return open; }
	replace Function of BoolEmitter is getReplaceMode(){ return replaceMode; }
	replace Function of BoolEmitter is getFindInputFocused(){ return findInputFocused; }
	replace Function of BoolEmitter is getReplaceInputFocused(){ return replaceInputFocused; }
	replace Function of TextEmitter is getCountText(){ return countText; }
	replace Function of BoolEmitter is getMatchCase(){ return matchCase; }
	replace Function of BoolEmitter is getWholeWord(){ return wholeWord; }
	replace Function of BoolEmitter is getUseRegex(){ return useRegex; }
	replace Function of BoolEmitter is getReplaceEnabled(){ return replaceEnabled; }
	replace Function of BoolEmitter is getHasMatches(){ return hasMatches; }

	## Opens Find mode, or closes it if already open in Find mode.
	Function is openFind(){
		if { open:current() && !replaceMode:current() } then {
			close();
			return;
		}
		originLine: host:cursorLine();
		originCol: host:cursorCol();
		replaceMode:emit(value: false);
		open:emit(value: true);
		findInputFocused:emit(value: true);
		replaceInputFocused:emit(value: false);
		host:focusEditor(focused: false);
		refreshMatches(jumpToNearest: true);
	}

	## Opens Replace mode, or closes it if already open in Replace mode.
	Function is openReplace(){
		if { open:current() && replaceMode:current() } then {
			close();
			return;
		}
		originLine: host:cursorLine();
		originCol: host:cursorCol();
		replaceMode:emit(value: true);
		open:emit(value: true);
		findInputFocused:emit(value: true);
		replaceInputFocused:emit(value: false);
		host:focusEditor(focused: false);
		refreshMatches(jumpToNearest: true);
	}

	replace Function is close(){
		if { !open:current() } then { return; }
		open:emit(value: false);
		findInputFocused:emit(value: false);
		replaceInputFocused:emit(value: false);
		host:clearHighlights();
		host:focusEditor(focused: true);
	}

	replace Function is onFindSubmit(String is _value){ findNext(); }
	replace Function is onReplaceSubmit(String is _value){ replaceCurrent(); }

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

	replace Function is setReplaceMode(Boolean is enabled){
		replaceMode:emit(value: enabled);
		replaceEnabled:emit(value: enabled && matchSL:length() > 0 && !invalidRegex);
	}

	local Function of Boolean is isWordChar(Int is b){
		return (b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122) || b == 95;
	}

	local Function of Boolean is passesWordBoundary(String is line, Int is startCol, Int is endCol){
		if { !wholeWord:current() } then { return true; }
		if { startCol > 0 && isWordChar(b: line:byteAt(index: startCol - 1) & 255) } then { return false; }
		if { endCol < line:length() && isWordChar(b: line:byteAt(index: endCol) & 255) } then { return false; }
		return true;
	}

	local Function is collectLineMatches(Int is lineIdx, String is line, String is query, ArexPattern is pat){
		if { useRegex:current() } then {
			pat:rFindAllSync(input: line as Str, result: local Function(Array of Array of Int is spans){
				times spans:length() { (Int is si)
					local Array of Int is sp: spans:get(index: si);
					if { sp:length() >= 2 } then {
						local Int is s: sp:get(index: 0);
						local Int is e: sp:get(index: 1);
						if { e > s && passesWordBoundary(line: line, startCol: s, endCol: e) } then {
							matchSL:add(item: lineIdx);
							matchSC:add(item: s);
							matchEL:add(item: lineIdx);
							matchEC:add(item: e);
						}
					}
				}
			});
			return;
		}
		local String is hay: if({ matchCase:current() }, { line }, { line:toLower() });
		local String is needle: if({ matchCase:current() }, { query }, { query:toLower() });
		local Int is nLen: needle:length();
		local Int is pos: 0;
		while { pos + nLen <= hay:length() } {
			local Int is found: hay:indexOfFrom(search: needle, from: pos);
			if { found < 0 } then { return; }
			local Int is endC: found + nLen;
			if { passesWordBoundary(line: line, startCol: found, endCol: endC) } then {
				matchSL:add(item: lineIdx);
				matchSC:add(item: found);
				matchEL:add(item: lineIdx);
				matchEC:add(item: endC);
			}
			pos: found + nLen;
		}
	}

	local Function is applyHighlights(){
		host:clearHighlights();
		local Boolean is dark: host:isDarkTheme();
		times matchSL:length() { (Int is i)
			local Boolean is isCur: i == curIdx;
			local Int is r: if({ isCur }, { 255 }, { if({ dark }, { 230 }, { 250 }) });
			local Int is g: if({ isCur }, { 170 }, { if({ dark }, { 190 }, { 215 }) });
			local Int is b: if({ isCur }, { 40 }, { if({ dark }, { 60 }, { 90 }) });
			local Int is a: if({ isCur }, { 140 }, { 70 });
			host:addHighlight(
				sl: matchSL:get(index: i),
				sc: matchSC:get(index: i),
				el: matchEL:get(index: i),
				ec: matchEC:get(index: i),
				r: r, g: g, b: b, a: a
			);
		}
	}

	## Recomputes all matches in the active buffer and updates highlights and status text.
	Function is refreshMatches(Boolean is jumpToNearest){
		matchSL: Array();
		matchSC: Array();
		matchEL: Array();
		matchEC: Array();
		curIdx: -1;
		invalidRegex: false;
		if { !open:current() || findQuery == '' } then {
			host:clearHighlights();
			countText:emit(value: '');
			hasMatches:emit(value: false);
			replaceEnabled:emit(value: false);
			return;
		}
		local ArexPattern is pat: ();
		if { useRegex:current() } then {
			local String is flags: if({ matchCase:current() }, { '' }, { 'i' });
			pat: ArexPattern:compile(pattern: findQuery as Str, flags: flags as Str);
			if { pat:hasError() } then {
				invalidRegex: true;
				host:clearHighlights();
				countText:emit(value: 'Invalid regex');
				hasMatches:emit(value: false);
				replaceEnabled:emit(value: false);
				return;
			}
		}
		local Int is lines: host:lineCount();
		times lines { (Int is li)
			collectLineMatches(lineIdx: li, line: host:lineText(lineIdx: li), query: findQuery, pat: pat);
		}
		local Int is total: matchSL:length();
		hasMatches:emit(value: total > 0);
		replaceEnabled:emit(value: replaceMode:current() && total > 0);
		if { total == 0 } then {
			host:clearHighlights();
			countText:emit(value: '0 results');
			return;
		}
		if { jumpToNearest } then {
			local Int is pick: 0;
			local Boolean is found: false;
			times total { (Int is i)
				if { !found } then {
					local Int is ml: matchSL:get(index: i);
					local Int is mc: matchSC:get(index: i);
					if { ml > originLine || (ml == originLine && mc >= originCol) } then {
						pick: i;
						found: true;
					}
				}
			}
			curIdx: pick;
			host:selectRange(
				sl: matchSL:get(index: curIdx),
				sc: matchSC:get(index: curIdx),
				el: matchEL:get(index: curIdx),
				ec: matchEC:get(index: curIdx)
			);
		} else {
			curIdx: 0;
		}
		countText:emit(value: "{{curIdx + 1}} of {{total}}");
		applyHighlights();
	}

	replace Function is findNext(){
		local Int is total: matchSL:length();
		if { total == 0 } then { return; }
		curIdx: (curIdx + 1) % total;
		host:selectRange(
			sl: matchSL:get(index: curIdx),
			sc: matchSC:get(index: curIdx),
			el: matchEL:get(index: curIdx),
			ec: matchEC:get(index: curIdx)
		);
		countText:emit(value: "{{curIdx + 1}} of {{total}}");
		applyHighlights();
	}

	replace Function is findPrev(){
		local Int is total: matchSL:length();
		if { total == 0 } then { return; }
		curIdx: if({ curIdx <= 0 }, { total - 1 }, { curIdx - 1 });
		host:selectRange(
			sl: matchSL:get(index: curIdx),
			sc: matchSC:get(index: curIdx),
			el: matchEL:get(index: curIdx),
			ec: matchEC:get(index: curIdx)
		);
		countText:emit(value: "{{curIdx + 1}} of {{total}}");
		applyHighlights();
	}

	replace Function is replaceCurrent(){
		if { curIdx < 0 || curIdx >= matchSL:length() } then { return; }
		host:replaceRange(
			sl: matchSL:get(index: curIdx),
			sc: matchSC:get(index: curIdx),
			el: matchEL:get(index: curIdx),
			ec: matchEC:get(index: curIdx),
			replacement: replaceQuery
		);
		refreshMatches(jumpToNearest: true);
	}

	replace Function is replaceAll(){
		local Int is total: matchSL:length();
		if { total == 0 } then { return; }
		downto (total - 1) 0 { (Int is i)
			host:replaceRange(
				sl: matchSL:get(index: i),
				sc: matchSC:get(index: i),
				el: matchEL:get(index: i),
				ec: matchEC:get(index: i),
				replacement: replaceQuery
			);
		}
		refreshMatches(jumpToNearest: false);
	}
}
