#! Package specifide:util
#! Pure helper that builds a [LintFixPreview] diff snapshot for a selected [LintIssue].

## Collects applicable `speclint` fixes and slices before/after diff context with inline spans.
Class is LintFixPreviewBuilder{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'struct', Array],
		['base', 'sys', as File()],
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [Linter, LintFix, LintIssue]],
		['specifide', 'model', LintFixPreview]
	];

	local Linter is fixLinter: ();

	local Function of [String] is splitSourceLines(String is src){
		if { src == '' } then { return []; }
		local Array of String is raw: src:split(delimiter: "\n");
		local [String] is out: [];
		local Int is limit: raw:length();
		if { limit > 0 && raw:get(index: limit - 1) == '' && src:endsWith(suffix: "\n") } then {
			limit--;
		}
		times limit { (Int is i)
			out:push(item: raw:get(index: i));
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

	local Function of LintFix is chooseFix([LintFix] is fixes, Int is lineNum, LintIssue is iss){
		times fixes:length() { (Int is fi)
			local LintFix is cand: fixes:get(index: fi);
			if { cand:edits:length() > 0 && cand:edits:get(index: 0):startLine == lineNum } then {
				return cand;
			}
		}
		if { iss:ruleId == 'unused-using' } then {
			local Int is q1: iss:message:indexOf(search: "'", default: -1);
			if { q1 >= 0 } then {
				local String is rest: iss:message:substring(start: q1 + 1, end: iss:message:length());
				local Int is q2: rest:indexOf(search: "'", default: -1);
				if { q2 > 0 } then {
					local String is sym: rest:substring(start: 0, end: q2);
					times fixes:length() { (Int is si)
						local LintFix is cand: fixes:get(index: si);
						if { cand:title:contains(needle: "'{{sym}}'") } then {
							return cand;
						}
					}
				}
			}
		}
		return fixes:get(index: 0);
	}

	local Function is populateInlineSpans(LintFixPreview is preview, [TextEdit] is edits, Int is ctxStart){
		local Boolean is hasRemove: false;
		local Boolean is hasChange: false;
		local Boolean is hasAdd: false;
		times edits:length() { (Int is ei)
			local TextEdit is ed: edits:get(index: ei);
			local Int is sl: ed:startLine - ctxStart;
			local Int is el: ed:endLine - ctxStart;
			if { sl >= 0 && el >= sl } then {
				local Boolean is pureInsert: sl == el && ed:endCol <= ed:startCol && ed:newText != '';
				local Boolean is pureDelete: ed:newText == '';
				if { pureDelete } then {
					hasRemove: true;
					local Int is ec: if({ sl == el && ed:endCol <= ed:startCol }, { ed:startCol + 1 }, { ed:endCol });
					preview:beforeInlineSpans:add(item: TextEdit(startLine: sl, startCol: ed:startCol, endLine: el, endCol: ec, newText: ''));
					preview:beforeSpanKinds:add(item: 'remove');
				} else if { pureInsert } then {
					hasAdd: true;
					preview:afterInlineSpans:add(item: TextEdit(
						startLine: sl, startCol: ed:startCol, endLine: sl, endCol: ed:startCol + ed:newText:length(), newText: ''
					));
					preview:afterSpanKinds:add(item: 'add');
				} else {
					hasChange: true;
					preview:beforeInlineSpans:add(item: TextEdit(startLine: sl, startCol: ed:startCol, endLine: el, endCol: ed:endCol, newText: ''));
					preview:beforeSpanKinds:add(item: 'change');
					preview:afterInlineSpans:add(item: TextEdit(
						startLine: sl, startCol: ed:startCol, endLine: sl, endCol: ed:startCol + ed:newText:length(), newText: ''
					));
					preview:afterSpanKinds:add(item: 'change');
				}
			}
		}
		preview:beforeLineKind: if({ hasChange }, { 'change' }, { if({ hasRemove }, { 'remove' }, { '' }) });
		preview:afterLineKind: if({ hasAdd }, { 'add' }, { if({ hasChange }, { 'change' }, { '' }) });
	}

	## Builds a [LintFixPreview] for [iss] in [filePath] and stores the full fixed source in [outUpdatedSource] (index 0).
	## Returns an empty preview (`filePath == ''`) when no auto-fix applies.
	Function of LintFixPreview is build(String is filePath, Int is lineNum, LintIssue is iss, Array of String is outUpdatedSource){
		outUpdatedSource:clear();
		local LintFixPreview is empty: ();
		if { iss:ruleId == '' || filePath == '' } then { return empty; }
		local String is src: File:fileReadResult(path: filePath):unwrapOr(default: '');
		if { src == '' } then { return empty; }

		local Lexer is lexer: (source: src);
		local Parser is parser: (tokens: []);
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: filePath);
		local ProgramNode is prog: parser:parseProgram();
		if { lexer:hasErrors() || parser:hasErrors() } then { return empty; }

		local [LintFix] is fixes: fixLinter:collectFixes(source: src, program: prog, ruleFilter: iss:ruleId);
		if { fixes:length() == 0 } then { return empty; }
		local LintFix is chosen: chooseFix(fixes: fixes, lineNum: lineNum, iss: iss);
		if { chosen:edits:length() == 0 } then { return empty; }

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
		if { !appliedOk || updatedSrc == src } then { return empty; }

		local Int is minLine: chosen:edits:get(index: 0):startLine;
		local Int is maxLine: chosen:edits:get(index: 0):endLine;
		local Int is ei: 1;
		while { ei < chosen:edits:length() } {
			local TextEdit is ed: chosen:edits:get(index: ei);
			if { ed:startLine < minLine } then { minLine: ed:startLine; }
			if { ed:endLine > maxLine } then { maxLine: ed:endLine; }
			ei++;
		}

		local [String] is beforeLines: splitSourceLines(src: src);
		local [String] is afterLines: splitSourceLines(src: updatedSrc);
		local Int is ctxStart: if({ minLine > 1 }, { minLine - 1 }, { 1 });
		local Int is beforeEnd: if({ maxLine + 1 <= beforeLines:length() }, { maxLine + 1 }, { beforeLines:length() });
		local Int is delta: afterLines:length() - beforeLines:length();
		local Int is afterEnd: beforeEnd + delta;
		if { afterEnd < ctxStart } then { afterEnd: ctxStart; }
		if { afterEnd > afterLines:length() } then { afterEnd: afterLines:length(); }

		local LintFixPreview is preview: (
			title: chosen:title,
			filePath: filePath,
			beforeText: sliceLines(lines: beforeLines, startLine: ctxStart, endLine: beforeEnd),
			afterText: sliceLines(lines: afterLines, startLine: ctxStart, endLine: afterEnd),
			beforeChangeStart: minLine - ctxStart,
			beforeChangeEnd: maxLine - ctxStart
		);
		local Int is afterCount: afterEnd - ctxStart + 1;
		if { maxLine + delta >= minLine } then {
			preview:afterChangeStart: minLine - ctxStart;
			preview:afterChangeEnd: maxLine + delta - ctxStart;
			if { preview:afterChangeEnd >= afterCount } then { preview:afterChangeEnd: afterCount - 1; }
		}
		populateInlineSpans(preview: preview, edits: chosen:edits, ctxStart: ctxStart);
		outUpdatedSource:add(item: updatedSrc);
		return preview;
	}
}
