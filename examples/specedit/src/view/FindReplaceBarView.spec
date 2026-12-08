#! Package specedit:view
#! Bottom Find & Replace panel for [EditorView], supporting Match Case, Whole Word, Regex, Prev/Next, Replace, and Replace All.

Class of BaseView is FindReplaceBarView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'regex', ArexPattern],
		['base', 'fabric', Color],
		['base', 'scrap', Triangle],
		['base', 'wardrobe', CodeEditorView],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', EditorViewModel]
	];

	EditorViewModel is vm: ();
	CodeEditorView is editorBody: ();
	Panel is container: ();
	TextInput is findInput: ();
	TextInput is replaceInput: ();
	Label is countLabel: ();
	Button is caseBtn: ();
	Button is wordBtn: ();
	Button is regexBtn: ();
	Switch is replaceSwitch: ();
	Button is prevBtn: ();
	Button is nextBtn: ();
	Button is replaceBtn: ();
	Button is replaceAllBtn: ();
	Column is inputsCol: (gapPt: 4.0);
	Column is actionsCol: (gapPt: 4.0);
	Row is findActionsRow: ();
	Row is replaceActionsRow: ();

	Boolean is open: false;
	Boolean is replaceMode: false;
	Boolean is matchCase: false;
	Boolean is wholeWord: false;
	Boolean is useRegex: false;

	local Array of Int is matchStartLines: Array();
	local Array of Int is matchStartCols: Array();
	local Array of Int is matchEndLines: Array();
	local Array of Int is matchEndCols: Array();
	local Int is currentMatchIdx: -1;
	local Int is searchOriginLine: 0;
	local Int is searchOriginCol: 0;
	local String is regexError: '';

	local Function is initFindControls(){
		replaceSwitch: Switch(
			checked: false,
			onChange: local Function(Boolean is next){
				setReplaceMode(next: next);
			}
		);
		findInput: TextInput(
			placeholder: SpecEditStrings:FIND_PLACEHOLDER,
			minWidthPt: 100.0,
			clearable: true,
			onChange: local Function(String is _next){
				refreshMatches(jumpToNearest: true);
			},
			onSubmit: local Function(String is _val){
				findNext();
			},
			onUp: local Function(){
				findPrev();
			},
			onDown: local Function(){
				findNext();
			}
		);
		countLabel: Label(text: '', muted: true);
		caseBtn: Button(
			label: SpecEditStrings:FIND_CASE_LABEL,
			compact: true,
			selected: false,
			tooltip: SpecEditStrings:TOOLTIP_FIND_CASE,
			onClick: local Function(){
				matchCase: !matchCase;
				caseBtn:selected: matchCase;
				refreshMatches(jumpToNearest: true);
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
				refreshMatches(jumpToNearest: true);
			}
		);
		regexBtn: Button(
			label: SpecEditStrings:FIND_REGEX_LABEL,
			compact: true,
			selected: false,
			tooltip: SpecEditStrings:TOOLTIP_FIND_REGEX,
			onClick: local Function(){
				useRegex: !useRegex;
				regexBtn:selected: useRegex;
				refreshMatches(jumpToNearest: true);
			}
		);
		prevBtn: Button(
			compact: true,
			enabled: false,
			tooltip: SpecEditStrings:TOOLTIP_FIND_PREV,
			onClick: local Function(){
				findPrev();
			}
		);
		prevBtn:triangleDir: Triangle:UP;
		nextBtn: Button(
			compact: true,
			enabled: false,
			tooltip: SpecEditStrings:TOOLTIP_FIND_NEXT,
			onClick: local Function(){
				findNext();
			}
		);
		nextBtn:triangleDir: Triangle:DOWN;
		local Button is closeBtn: (
			label: '×',
			compact: true,
			padXPt: 3.0,
			padYPt: 0.0,
			tooltip: SpecEditStrings:TOOLTIP_FIND_CLOSE,
			onClick: local Function(){
				close();
			}
		);

		findActionsRow: Row(
			gapPt: 4.0,
			children: Array([
				countLabel,
				caseBtn,
				wordBtn,
				regexBtn,
				prevBtn,
				nextBtn,
				replaceSwitch,
				Label(text: SpecEditStrings:REPLACE_ONE_LABEL, muted: true),
				closeBtn
			])
		);
	}

	local Function is initReplaceControls(){
		replaceInput: TextInput(
			placeholder: SpecEditStrings:REPLACE_PLACEHOLDER,
			minWidthPt: 100.0,
			clearable: true,
			onSubmit: local Function(String is _val){
				replaceOne();
			}
		);
		replaceBtn: Button(
			label: SpecEditStrings:REPLACE_ONE_LABEL,
			compact: true,
			enabled: false,
			onClick: local Function(){
				replaceOne();
			}
		);
		replaceAllBtn: Button(
			label: SpecEditStrings:REPLACE_ALL_LABEL,
			compact: true,
			enabled: false,
			onClick: local Function(){
				replaceAll();
			}
		);
		replaceActionsRow: Row(
			gapPt: 4.0,
			children: Array([replaceBtn, replaceAllBtn])
		);
	}

	replace Function is init(EditorViewModel is vm, CodeEditorView is editorBody){
		:vm: vm;
		:editorBody: editorBody;

		initFindControls();
		initReplaceControls();

		inputsCol: Column(
			gapPt: 4.0,
			flexFlags: Array([false]),
			children: Array([findInput])
		);
		actionsCol: Column(
			gapPt: 4.0,
			flexFlags: Array([false]),
			children: Array([findActionsRow])
		);
		local Row is outerRow: (
			gapPt: 6.0,
			flexFlags: Array([true, false]),
			children: Array([inputsCol, actionsCol])
		);
		container: Panel(paddingPt: 6.0, child: outerRow);
		container:setVisible(next: false);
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

	local Function is setReplaceMode(Boolean is next){
		replaceMode: next;
		replaceSwitch:setChecked(next: next);
		if { next } then {
			inputsCol:flexFlags: Array([false, false]);
			inputsCol:setChildren(children: Array([findInput, replaceInput]));
			actionsCol:flexFlags: Array([false, false]);
			actionsCol:setChildren(children: Array([findActionsRow, replaceActionsRow]));
		} else {
			inputsCol:flexFlags: Array([false]);
			inputsCol:setChildren(children: Array([findInput]));
			actionsCol:flexFlags: Array([false]);
			actionsCol:setChildren(children: Array([findActionsRow]));
		}
		inputsCol:applyTheme(theme: inputsCol:activeTheme);
		inputsCol:setScale(scale: inputsCol:activeScale);
		actionsCol:applyTheme(theme: actionsCol:activeTheme);
		actionsCol:setScale(scale: actionsCol:activeScale);
		updateButtons();
		container:markLayoutDirty();
	}

	local Function is prefillFromSelection(){
		local String is sel: editorBody:selectedText();
		if { sel != '' && !sel:contains(needle: "\n") } then {
			findInput:setText(next: sel);
			findInput:selectAll();
		}
	}

	## Opens Find mode, or closes the panel if Find mode is already active.
	Function is openFind(){
		if { open && !replaceMode } then {
			close();
			return;
		}
		open: true;
		searchOriginLine: editorBody:getCursorLine();
		searchOriginCol: editorBody:getCursorCol();
		setReplaceMode(next: false);
		container:setVisible(next: true);
		prefillFromSelection();
		findInput:setFocused(next: true);
		replaceInput:setFocused(next: false);
		editorBody:setFocused(next: false);
		refreshMatches(jumpToNearest: true);
		container:markLayoutDirty();
	}

	## Opens Replace mode, or closes the panel if Replace mode is already active.
	Function is openReplace(){
		if { open && replaceMode } then {
			close();
			return;
		}
		open: true;
		searchOriginLine: editorBody:getCursorLine();
		searchOriginCol: editorBody:getCursorCol();
		setReplaceMode(next: true);
		container:setVisible(next: true);
		prefillFromSelection();
		findInput:setFocused(next: true);
		replaceInput:setFocused(next: false);
		editorBody:setFocused(next: false);
		refreshMatches(jumpToNearest: true);
		container:markLayoutDirty();
	}

	## Closes the Find/Replace panel, clears highlights, and returns focus to the editor.
	Function is close(){
		if { !open } then { return; }
		open: false;
		findInput:setFocused(next: false);
		replaceInput:setFocused(next: false);
		container:setVisible(next: false);
		editorBody:clearInlineHighlights();
		editorBody:setFocused(next: true);
		container:markLayoutDirty();
	}

	## Returns `true` when any control inside the Find/Replace panel has keyboard focus.
	Function of Boolean is hasFocus(){
		return open && (findInput:isFocused() || replaceInput:isFocused());
	}

	## Recomputes matches if the panel is currently open (e.g. after document edits).
	Function is refreshIfOpen(){
		if { open } then {
			refreshMatches(jumpToNearest: false);
		}
	}

	local Function is collectMatchesForLine(Int is lineIdx, String is lineStr, String is query, String is needle){
		local Int is qLen: query:length();
		if { useRegex } then {
			local String is flags: if({ matchCase }, { '' }, { 'i' });
			local ArexPattern is pat: ArexPattern:compile(pattern: query as Str, flags: flags as Str);
			if { pat:hasError() } then {
				regexError: pat:errorMessage() as String;
				return;
			}
			pat:rFindAllSync(input: lineStr as Str, result: local Function(Array of Array of Int is spans){
				times spans:length() { (Int is si)
					local Array of Int is sp: spans:get(index: si);
					if { sp:length() >= 2 } then {
						local Int is ms: sp:get(index: 0);
						local Int is me: sp:get(index: 1);
						if { me > ms && (!wholeWord || isWholeWordAt(lineStr: lineStr, startCol: ms, endCol: me)) } then {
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
		local String is hay: if({ matchCase }, { lineStr }, { lineStr:toLower() });
		local Int is pos: 0;
		local Int is hayLen: hay:length();
		while { pos <= hayLen - qLen } {
			local Int is relFound: hay:substring(start: pos, end: hayLen):indexOf(search: needle, default: -1);
			if { relFound < 0 } then {
				pos: hayLen + 1;
			} else {
				local Int is found: pos + relFound;
				local Int is endC: found + qLen;
				if { !wholeWord || isWholeWordAt(lineStr: lineStr, startCol: found, endCol: endC) } then {
					matchStartLines:add(item: lineIdx);
					matchStartCols:add(item: found);
					matchEndLines:add(item: lineIdx);
					matchEndCols:add(item: endC);
				}
				pos: found + if({ qLen > 0 }, { qLen }, { 1 });
			}
		}
	}

	## Recomputes all matches in [editorBody] and updates highlights and selection.
	Function is refreshMatches(Boolean is jumpToNearest){
		matchStartLines: Array();
		matchStartCols: Array();
		matchEndLines: Array();
		matchEndCols: Array();
		currentMatchIdx: -1;
		regexError: '';
		editorBody:clearInlineHighlights();

		local String is query: findInput:text;
		if { query == '' } then {
			countLabel:text: '';
			updateButtons();
			return;
		}

		local String is needle: if({ matchCase }, { query }, { query:toLower() });
		local Int is lines: editorBody:lineCount();
		local Int is li: 0;
		while { li < lines } {
			local String is lineStr: editorBody:lineText(index: li);
			collectMatchesForLine(lineIdx: li, lineStr: lineStr, query: query, needle: needle);
			li++;
		}

		local Int is total: matchStartLines:length();
		if { regexError != '' } then {
			countLabel:text: 'Invalid regex';
			updateButtons();
			return;
		}
		if { total == 0 } then {
			countLabel:text: SpecEditStrings:FIND_NO_RESULTS;
			updateButtons();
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

	local Function is applyHighlights(Boolean is selectCurrent){
		editorBody:clearInlineHighlights();
		local Int is total: matchStartLines:length();
		local Boolean is isDark: editorBody:activeTheme:panel:background:fill:baseColorA():luminance() <= 0.5;
		local Color is otherBg: if({ isDark }, { (r: 255, g: 213, b: 79, a: 45) }, { (r: 255, g: 213, b: 79, a: 72) });
		local Color is activeBg: if({ isDark }, { (r: 255, g: 167, b: 38, a: 95) }, { (r: 255, g: 167, b: 38, a: 145) });

		local Int is i: 0;
		while { i < total } {
			local Color is col: if({ i == currentMatchIdx }, { activeBg }, { otherBg });
			editorBody:addInlineHighlight(
				startLine: matchStartLines:get(index: i),
				startCol: matchStartCols:get(index: i),
				endLine: matchEndLines:get(index: i),
				endCol: matchEndCols:get(index: i),
				color: col
			);
			i++;
		}
		if { total > 0 && currentMatchIdx >= 0 && currentMatchIdx < total } then {
			countLabel:text: "{{currentMatchIdx + 1}} of {{total}}";
			if { selectCurrent } then {
				editorBody:selectRange(
					startLine: matchStartLines:get(index: currentMatchIdx),
					startCol: matchStartCols:get(index: currentMatchIdx),
					endLine: matchEndLines:get(index: currentMatchIdx),
					endCol: matchEndCols:get(index: currentMatchIdx)
				);
			}
		} else {
			countLabel:text: if({ findInput:text == '' }, { '' }, { SpecEditStrings:FIND_NO_RESULTS });
		}
		updateButtons();
	}

	local Function is updateButtons(){
		local Boolean is hasMatches: matchStartLines:length() > 0;
		local Boolean is writable: vm:hasOpenDocument() && !vm:model:readOnly;
		prevBtn:enabled: hasMatches;
		nextBtn:enabled: hasMatches;
		replaceBtn:enabled: hasMatches && writable;
		replaceAllBtn:enabled: hasMatches && writable;
	}

	## Selects the next match, wrapping around to the first match at the end of the document.
	Function is findNext(){
		local Int is total: matchStartLines:length();
		if { total == 0 } then {
			refreshMatches(jumpToNearest: true);
			return;
		}
		currentMatchIdx: (currentMatchIdx + 1) % total;
		applyHighlights(selectCurrent: true);
	}

	## Selects the previous match, wrapping around to the last match at the start of the document.
	Function is findPrev(){
		local Int is total: matchStartLines:length();
		if { total == 0 } then {
			refreshMatches(jumpToNearest: true);
			return;
		}
		currentMatchIdx: (currentMatchIdx - 1 + total) % total;
		applyHighlights(selectCurrent: true);
	}

	## Replaces the currently highlighted match with [replaceInput:text] and advances.
	Function is replaceOne(){
		local Int is total: matchStartLines:length();
		if { total == 0 || currentMatchIdx < 0 || currentMatchIdx >= total || vm:model:readOnly } then {
			return;
		}
		local Int is sl: matchStartLines:get(index: currentMatchIdx);
		local Int is sc: matchStartCols:get(index: currentMatchIdx);
		local Int is el: matchEndLines:get(index: currentMatchIdx);
		local Int is ec: matchEndCols:get(index: currentMatchIdx);
		editorBody:replaceRange(startLine: sl, startCol: sc, endLine: el, endCol: ec, replacement: replaceInput:text);
		refreshMatches(jumpToNearest: true);
	}

	## Replaces all matches in the active document from bottom to top.
	Function is replaceAll(){
		local Int is total: matchStartLines:length();
		if { total == 0 || vm:model:readOnly } then { return; }
		local String is rep: replaceInput:text;
		downto (total - 1) 0 { (Int is i)
			editorBody:replaceRange(
				startLine: matchStartLines:get(index: i),
				startCol: matchStartCols:get(index: i),
				endLine: matchEndLines:get(index: i),
				endCol: matchEndCols:get(index: i),
				replacement: rep
			);
		}
		refreshMatches(jumpToNearest: false);
	}
}
