#! Package spectoolkit:coordinator
#! CIMV Coordinator for the Spec Lint Analysis tab, owning rule/file filter tables,
#! display path formatting, and code preview state.

Class is LintAnalysisCoordinator{
	replace [String] is namespace: ['spectoolkit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'text', TextEdit],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'sys', as File()],
		['base', 'struct', [Array, Map]],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'tooling', 'lint', [Linter, LintFileResult, LintFix, LintIssue, LintReport, LintRunner]],
		['spectoolkit', 'util', BrowserStrings]
	];

	LintReport is report: ();
	Array of String is ruleNames: Array();
	Map of Int is ruleIndexMap: Map();
	Array of String is fileFullPaths: Array();
	Array of String is fileDisplayNames: Array();
	Map of Int is fileIndexMap: Map();
	Array of String is typeNames: Array([
		BrowserStrings:LINT_TYPE_WARNING,
		BrowserStrings:LINT_TYPE_NOTICE,
		BrowserStrings:LINT_TYPE_BROKEN
	]);
	Array of Array of String is tableRows: Array();
	Array of String is rowPaths: Array();
	Array of Int is rowLines: Array();
	Array of LintIssue is rowIssues: Array();
	Int is totalIssues: 0;
	Linter is fixLinter: ();
	LintRunner is fixRunner: ();
	Array of Boolean is lastRuleChecked: Array();
	Array of Boolean is lastFileChecked: Array();
	Array of Boolean is lastTypeChecked: Array();
	String is activeFixPath: '';
	String is activeFixUpdatedSource: '';
	Int is fixBeforeLineCount: 0;
	Int is fixBeforeChangeStart: -1;
	Int is fixBeforeChangeEnd: -1;
	Int is fixAfterLineCount: 0;
	Int is fixAfterChangeStart: -1;
	Int is fixAfterChangeEnd: -1;
	Array of TextEdit is fixBeforeInlineSpans: Array();
	Array of String is fixBeforeSpanKinds: Array();
	Array of TextEdit is fixAfterInlineSpans: Array();
	Array of String is fixAfterSpanKinds: Array();
	String is fixBeforeLineKind: '';
	String is fixAfterLineKind: '';

	TextEmitter is filterSummary: (initial: '');
	TextEmitter is headerTitleText: (initial: BrowserStrings:LINT_TAB_TITLE);
	BoolEmitter is hasPreview: (initial: false);
	TextEmitter is codeText: (initial: '');
	TextEmitter is codeFilePath: (initial: '');
	BoolEmitter is hasFixPreview: (initial: false);
	TextEmitter is fixTitleText: (initial: '');
	TextEmitter is fixBeforeText: (initial: '');
	TextEmitter is fixAfterText: (initial: '');

	## Initializes filter indexes and initial rows from [report].
	replace Function is init(LintReport is report: ()){
		:report: report;
		indexReport();
	}

	## Formats [fullPath] relative to the report root directory.
	Function of String is displayPath(String is fullPath){
		local String is prefix: "{{report:rootDir}}/";
		if { report:rootDir != '' && fullPath:startsWith(prefix: prefix) } then {
			return fullPath:substring(start: prefix:length(), end: fullPath:length());
		}
		return fullPath;
	}

	## Returns the display label for a [LintIssue]'s rule.
	Function of String is ruleDisplayName(LintIssue is iss){
		if { iss:ruleName != '' } then { return iss:ruleName; }
		if { iss:ruleId != '' } then { return iss:ruleId; }
		return BrowserStrings:LINT_RULE_OTHER;
	}

	local Function is indexReport(){
		local Int is fi: 0;
		while { fi < report:fileResults:length() } {
			local LintFileResult is fr: report:fileResults:get(index: fi);
			local Boolean is hasItems: fr:broken || fr:issues:length() > 0;
			if { hasItems } then {
				if { !fileIndexMap:has(key: fr:path) } then {
					fileIndexMap:set(key: fr:path, value: fileFullPaths:length());
					fileFullPaths:add(item: fr:path);
					fileDisplayNames:add(item: displayPath(fullPath: fr:path));
				}
				if { fr:broken } then {
					if { !ruleIndexMap:has(key: BrowserStrings:LINT_RULE_SYNTAX_ERROR) } then {
						ruleIndexMap:set(key: BrowserStrings:LINT_RULE_SYNTAX_ERROR, value: ruleNames:length());
						ruleNames:add(item: BrowserStrings:LINT_RULE_SYNTAX_ERROR);
					}
					totalIssues: totalIssues + fr:syntaxErrors:length();
				} else {
					local Int is ii: 0;
					while { ii < fr:issues:length() } {
						local String is rName: ruleDisplayName(iss: fr:issues:get(index: ii));
						if { !ruleIndexMap:has(key: rName) } then {
							ruleIndexMap:set(key: rName, value: ruleNames:length());
							ruleNames:add(item: rName);
						}
						ii: ii + 1;
					}
					totalIssues: totalIssues + fr:issues:length();
				}
			}
			fi: fi + 1;
		}
	}

	local Function is appendBrokenRows(
		LintFileResult is fr,
		String is relPath,
		Array of Boolean is ruleChecked,
		Boolean is allowBroken
	){
		local Int is srIdx: ruleIndexMap:get(key: BrowserStrings:LINT_RULE_SYNTAX_ERROR, default: -1);
		local Boolean is srOk: srIdx < 0 || srIdx >= ruleChecked:length() || ruleChecked:get(index: srIdx, default: true);
		if { !srOk || !allowBroken } then { return; }
		local Int is sei: 0;
		while { sei < fr:syntaxErrors:length() } {
			local String is errMsg: fr:syntaxErrors:get(index: sei);
			tableRows:add(item: Array([
				BrowserStrings:LINT_SEV_ERROR,
				BrowserStrings:LINT_RULE_SYNTAX_ERROR,
				relPath,
				BrowserStrings:LINT_NO_LINE,
				errMsg
			]));
			rowPaths:add(item: fr:path);
			rowLines:add(item: 1);
			rowIssues:add(item: LintIssue(line: 1, isWarning: true, message: errMsg));
			sei: sei + 1;
		}
	}

	local Function is appendIssueRows(
		LintFileResult is fr,
		String is relPath,
		Array of Boolean is ruleChecked,
		Boolean is allowWarn,
		Boolean is allowNotice
	){
		local Int is ii: 0;
		while { ii < fr:issues:length() } {
			local LintIssue is iss: fr:issues:get(index: ii);
			local String is rName: ruleDisplayName(iss: iss);
			local Int is rIdx: ruleIndexMap:get(key: rName, default: -1);
			local Boolean is ruleOk: rIdx < 0 || rIdx >= ruleChecked:length() || ruleChecked:get(index: rIdx, default: true);
			local Boolean is typeOk: (iss:isWarning && allowWarn) || (!iss:isWarning && allowNotice);
			if { ruleOk && typeOk } then {
				local String is sev: if({ iss:isWarning }, { BrowserStrings:LINT_SEV_WARNING }, { BrowserStrings:LINT_SEV_NOTICE });
				local String is lineStr: if({ iss:line > 0 }, { "{{iss:line}}" }, { BrowserStrings:LINT_NO_LINE });
				tableRows:add(item: Array([sev, rName, relPath, lineStr, iss:message]));
				rowPaths:add(item: fr:path);
				rowLines:add(item: if({ iss:line > 0 }, { iss:line }, { 1 }));
				rowIssues:add(item: iss);
			}
			ii: ii + 1;
		}
	}

	## Rebuilds [tableRows], [rowPaths], [rowLines], and [filterSummary] for the selected [ruleChecked], [fileChecked], and [typeChecked] masks.
	Function is rebuildFiltered(Array of Boolean is ruleChecked, Array of Boolean is fileChecked, Array of Boolean is typeChecked: Array()){
		lastRuleChecked: ruleChecked;
		lastFileChecked: fileChecked;
		lastTypeChecked: typeChecked;
		local Boolean is allowWarn: typeChecked:get(index: 0, default: true);
		local Boolean is allowNotice: typeChecked:get(index: 1, default: true);
		local Boolean is allowBroken: typeChecked:get(index: 2, default: true);
		tableRows:clear();
		rowPaths:clear();
		rowLines:clear();
		rowIssues:clear();
		local Int is fi: 0;
		while { fi < report:fileResults:length() } {
			local LintFileResult is fr: report:fileResults:get(index: fi);
			local Int is fIdx: fileIndexMap:get(key: fr:path, default: -1);
			local Boolean is fileOk: fIdx < 0 || fIdx >= fileChecked:length() || fileChecked:get(index: fIdx, default: true);
			if { fileOk } then {
				local String is relPath: displayPath(fullPath: fr:path);
				if { fr:broken } then {
					appendBrokenRows(fr: fr, relPath: relPath, ruleChecked: ruleChecked, allowBroken: allowBroken);
				} else {
					appendIssueRows(
						fr: fr,
						relPath: relPath,
						ruleChecked: ruleChecked,
						allowWarn: allowWarn,
						allowNotice: allowNotice
					);
				}
			}
			fi: fi + 1;
		}
		filterSummary:emit(value: BrowserStrings:formatLintFilterSummary(
			showing: tableRows:length(),
			totalIssues: totalIssues,
			warnings: report:warnings,
			notices: report:notices,
			files: report:files,
			broken: report:broken
		));
	}

	## Loads source code preview for row [idx] and returns the target 1-based line number (`0` if invalid).
	Function of Int is selectRow(Int is idx){
		if { idx < 0 || idx >= rowPaths:length() } then { return 0; }
		local String is fpath: rowPaths:get(index: idx);
		if { fpath == '' } then { return 0; }
		local Int is lineNum: rowLines:get(index: idx);
		local String is src: fileRead(path: fpath, default: '');
		codeFilePath:emit(value: fpath);
		codeText:emit(value: src);
		local String is relName: displayPath(fullPath: fpath);
		headerTitleText:emit(value: "{{relName}}:{{lineNum}}");
		hasPreview:emit(value: true);
		if { idx < rowIssues:length() } then {
			:prepareFixPreview(fpath: fpath, src: src, lineNum: lineNum, iss: rowIssues:get(index: idx));
		} else {
			:clearFixPreview();
		}
		return lineNum;
	}

	local Function is clearFixPreview(){
		activeFixPath: '';
		activeFixUpdatedSource: '';
		fixBeforeLineCount: 0;
		fixBeforeChangeStart: -1;
		fixBeforeChangeEnd: -1;
		fixAfterLineCount: 0;
		fixAfterChangeStart: -1;
		fixAfterChangeEnd: -1;
		fixBeforeInlineSpans: Array();
		fixBeforeSpanKinds: Array();
		fixAfterInlineSpans: Array();
		fixAfterSpanKinds: Array();
		fixBeforeLineKind: '';
		fixAfterLineKind: '';
		hasFixPreview:emit(value: false);
		fixTitleText:emit(value: '');
		fixBeforeText:emit(value: '');
		fixAfterText:emit(value: '');
	}

	local Function of [String] is splitSourceLines(String is src){
		if { src == '' } then { return []; }
		local Array of String is raw: src:split(delimiter: "\n");
		local [String] is out: [];
		local Int is limit: raw:length();
		if { limit > 0 && raw:get(index: limit - 1) == '' && src:endsWith(suffix: "\n") } then {
			limit--;
		}
		local Int is i: 0;
		while { i < limit } {
			out:push(item: raw:get(index: i));
			i++;
		}
		return out;
	}

	local Function of String is sliceLines([String] is lines, Int is startLine, Int is endLine){
		if { lines:length() == 0 } then { return ''; }
		local Int is s: if({ startLine < 1 }, { 1 }, { startLine });
		local Int is e: if({ endLine > lines:length() }, { lines:length() }, { endLine });
		local Array of String is parts: Array();
		local Int is i: s;
		while { i <= e } {
			parts:add(item: lines:get(index: i - 1));
			i++;
		}
		return parts:join(separator: "\n");
	}

	local Function is prepareFixPreview(String is fpath, String is src, Int is lineNum, LintIssue is iss){
		:clearFixPreview();
		if { iss:ruleId == '' || src == '' } then { return; }
		local Lexer is lexer: (source: src);
		local Parser is parser: (tokens: []);
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: fpath);
		local ProgramNode is prog: parser:parseProgram();
		if { lexer:hasErrors() || parser:hasErrors() } then { return; }

		local [LintFix] is fixes: fixLinter:collectFixes(source: src, program: prog, ruleFilter: iss:ruleId);
		if { fixes:length() == 0 } then { return; }

		local LintFix is chosen: fixes:get(index: 0);
		local Boolean is matched: false;
		local Int is fi: 0;
		while { !matched && fi < fixes:length() } {
			local LintFix is cand: fixes:get(index: fi);
			if { cand:edits:length() > 0 && cand:edits:get(index: 0):startLine == lineNum } then {
				chosen: cand;
				matched: true;
			}
			fi++;
		}
		if { !matched && iss:ruleId == 'unused-using' } then {
			local Int is q1: iss:message:indexOf(search: "'", default: -1);
			if { q1 >= 0 } then {
				local String is rest: iss:message:substring(start: q1 + 1, end: iss:message:length());
				local Int is q2: rest:indexOf(search: "'", default: -1);
				if { q2 > 0 } then {
					local String is sym: rest:substring(start: 0, end: q2);
					local Int is si: 0;
					while { !matched && si < fixes:length() } {
						local LintFix is cand: fixes:get(index: si);
						if { cand:title:contains(needle: "'{{sym}}'") } then {
							chosen: cand;
							matched: true;
						}
						si++;
					}
				}
			}
		}

		if { chosen:edits:length() == 0 } then { return; }

		local String is updatedSrc: '';
		local Boolean is appliedOk: false;
		match TextEdit():applyAll(source: src, edits: chosen:edits) when [
			Result:Ok: local Function(String is v){
				updatedSrc: v;
				appliedOk: true;
			},
			Result:Err: local Function(Any is _e){
				appliedOk: false;
			}
		]
		if { !appliedOk || updatedSrc == src } then { return; }

		local Int is minLine: chosen:edits:get(index: 0):startLine;
		local Int is maxLine: chosen:edits:get(index: 0):endLine;
		local Int is ei: 1;
		while { ei < chosen:edits:length() } {
			local TextEdit is ed: chosen:edits:get(index: ei);
			if { ed:startLine < minLine } then { minLine: ed:startLine; }
			if { ed:endLine > maxLine } then { maxLine: ed:endLine; }
			ei++;
		}

		local [String] is beforeLines: :splitSourceLines(src: src);
		local [String] is afterLines: :splitSourceLines(src: updatedSrc);
		local Int is ctxStart: if({ minLine > 1 }, { minLine - 1 }, { 1 });
		local Int is beforeEnd: if({ maxLine + 1 <= beforeLines:length() }, { maxLine + 1 }, { beforeLines:length() });
		local Int is delta: afterLines:length() - beforeLines:length();
		local Int is afterEnd: beforeEnd + delta;
		if { afterEnd < ctxStart } then { afterEnd: ctxStart; }
		if { afterEnd > afterLines:length() } then { afterEnd: afterLines:length(); }

		activeFixPath: fpath;
		activeFixUpdatedSource: updatedSrc;
		fixBeforeLineCount: beforeEnd - ctxStart + 1;
		fixBeforeChangeStart: minLine - ctxStart;
		fixBeforeChangeEnd: maxLine - ctxStart;
		fixAfterLineCount: afterEnd - ctxStart + 1;
		if { maxLine + delta >= minLine } then {
			fixAfterChangeStart: minLine - ctxStart;
			fixAfterChangeEnd: maxLine + delta - ctxStart;
			if { fixAfterChangeEnd >= fixAfterLineCount } then { fixAfterChangeEnd: fixAfterLineCount - 1; }
		} else {
			fixAfterChangeStart: -1;
			fixAfterChangeEnd: -1;
		}
		:buildInlineSpans(edits: chosen:edits, ctxStart: ctxStart);
		fixTitleText:emit(value: chosen:title);
		fixBeforeText:emit(value: :sliceLines(lines: beforeLines, startLine: ctxStart, endLine: beforeEnd));
		fixAfterText:emit(value: :sliceLines(lines: afterLines, startLine: ctxStart, endLine: afterEnd));
		hasFixPreview:emit(value: true);
	}

	local Function is buildInlineSpans([TextEdit] is edits, Int is ctxStart){
		fixBeforeInlineSpans: Array();
		fixBeforeSpanKinds: Array();
		fixAfterInlineSpans: Array();
		fixAfterSpanKinds: Array();
		local Boolean is hasRemove: false;
		local Boolean is hasChange: false;
		local Boolean is hasAdd: false;
		local Int is ei: 0;
		while { ei < edits:length() } {
			local TextEdit is ed: edits:get(index: ei);
			local Int is sl: ed:startLine - ctxStart;
			local Int is el: ed:endLine - ctxStart;
			if { sl >= 0 && el >= sl } then {
				local Boolean is pureInsert: sl == el && ed:endCol <= ed:startCol && ed:newText != '';
				local Boolean is pureDelete: ed:newText == '';
				if { pureDelete } then {
					hasRemove: true;
					local Int is ec: if({ sl == el && ed:endCol <= ed:startCol }, { ed:startCol + 1 }, { ed:endCol });
					fixBeforeInlineSpans:add(item: TextEdit(startLine: sl, startCol: ed:startCol, endLine: el, endCol: ec, newText: ''));
					fixBeforeSpanKinds:add(item: 'remove');
				} else {
					if { pureInsert } then {
						hasAdd: true;
						fixAfterInlineSpans:add(item: TextEdit(
							startLine: sl,
							startCol: ed:startCol,
							endLine: sl,
							endCol: ed:startCol + ed:newText:length(),
							newText: ''
						));
						fixAfterSpanKinds:add(item: 'add');
					} else {
						hasChange: true;
						fixBeforeInlineSpans:add(item: TextEdit(startLine: sl, startCol: ed:startCol, endLine: el, endCol: ed:endCol, newText: ''));
						fixBeforeSpanKinds:add(item: 'change');
						fixAfterInlineSpans:add(item: TextEdit(
							startLine: sl,
							startCol: ed:startCol,
							endLine: sl,
							endCol: ed:startCol + ed:newText:length(),
							newText: ''
						));
						fixAfterSpanKinds:add(item: 'change');
					}
				}
			}
			ei++;
		}
		fixBeforeLineKind: if({ hasChange }, { 'change' }, { if({ hasRemove }, { 'remove' }, { '' }) });
		fixAfterLineKind: if({ hasAdd }, { 'add' }, { if({ hasChange }, { 'change' }, { '' }) });
	}

	## Returns `true` when the currently selected lint has an applicable fix preview.
	Function of Boolean is hasActiveFix(){
		return activeFixPath != '';
	}

	## Applies the currently previewed fix to disk, re-lints that file, and refreshes the table.
	Function of Boolean is applySelectedFix(){
		if { activeFixPath == '' || activeFixUpdatedSource == '' } then { return false; }
		local String is targetPath: activeFixPath;
		local String is nextSource: activeFixUpdatedSource;
		fileWrite(path: targetPath, content: nextSource);

		local LintFileResult is nextRes: fixRunner:lintFile(path: targetPath);
		local Int is newWarn: 0;
		local Int is newNotice: 0;
		local Int is newTotal: 0;
		local Int is fi: 0;
		while { fi < report:fileResults:length() } {
			local LintFileResult is fr: report:fileResults:get(index: fi);
			if { fr:path == targetPath } then {
				report:fileResults:set(index: fi, item: nextRes);
				fr: nextRes;
			}
			newWarn: newWarn + fr:warningCount;
			newNotice: newNotice + fr:noticeCount;
			newTotal: newTotal + (if({ fr:broken }, { fr:syntaxErrors:length() }, { fr:issues:length() }));
			fi++;
		}
		report:warnings: newWarn;
		report:notices: newNotice;
		totalIssues: newTotal;

		codeText:emit(value: nextSource);
		:clearFixPreview();
		rebuildFiltered(ruleChecked: lastRuleChecked, fileChecked: lastFileChecked, typeChecked: lastTypeChecked);
		return true;
	}

	## Closes the active code preview and restores the default tab header title.
	Function is closePreview(){
		headerTitleText:emit(value: BrowserStrings:LINT_TAB_TITLE);
		:clearFixPreview();
		hasPreview:emit(value: false);
	}
}
