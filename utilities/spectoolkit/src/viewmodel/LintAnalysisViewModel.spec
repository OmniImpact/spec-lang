#! Package spectoolkit:viewmodel
#! ViewModel for the Spec Lint Analysis tab, owning rule/file filter tables,
#! display path formatting, and code preview state.

Class is LintAnalysisViewModel{
	replace [String] is namespace: ['spectoolkit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'struct', [Array, Map]],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'tooling', 'lint', [LintFileResult, LintIssue, LintReport]],
		['spectoolkit', 'util', BrowserStrings]
	];

	LintReport is report: LintReport();
	Array of String is ruleNames: Array();
	Map of String to Int is ruleIndexMap: [:];
	Array of String is fileFullPaths: Array();
	Array of String is fileDisplayNames: Array();
	Map of String to Int is fileIndexMap: [:];
	Array of Array of String is tableRows: Array();
	Array of String is rowPaths: Array();
	Array of Int is rowLines: Array();
	Int is totalIssues: 0;

	TextEmitter is filterSummary: TextEmitter(initial: '');
	TextEmitter is headerTitleText: TextEmitter(initial: BrowserStrings:LINT_TAB_TITLE);
	BoolEmitter is hasPreview: BoolEmitter(initial: false);
	TextEmitter is codeText: TextEmitter(initial: '');
	TextEmitter is codeFilePath: TextEmitter(initial: '');

	## Initializes filter indexes and initial rows from [report].
	replace Function is init(LintReport is report: LintReport()){
		:report: report;
		indexReport();
	}

	## Formats [fullPath] relative to the report root directory.
	Function of String is displayPath(String is fullPath){
		local String is prefix: "{{report:rootDir}}/";
		if({ report:rootDir != '' && fullPath:startsWith(prefix: prefix) }, {
			return fullPath:substring(start: prefix:length(), end: fullPath:length());
		});
		return fullPath;
	}

	## Returns the display label for a [LintIssue]'s rule.
	Function of String is ruleDisplayName(LintIssue is iss){
		if({ iss:ruleName != '' }, { return iss:ruleName; });
		if({ iss:ruleId != '' }, { return iss:ruleId; });
		return BrowserStrings:LINT_RULE_OTHER;
	}

	local Function is indexReport(){
		local Int is fi: 0;
		while({ fi < report:fileResults:length() }, {
			local LintFileResult is fr: report:fileResults:get(index: fi);
			local Boolean is hasItems: fr:broken || fr:issues:length() > 0;
			if({ hasItems }, {
				if({ !fileIndexMap:has(key: fr:path) }, {
					fileIndexMap:set(key: fr:path, value: fileFullPaths:length());
					fileFullPaths:add(item: fr:path);
					fileDisplayNames:add(item: displayPath(fullPath: fr:path));
				});
				if({ fr:broken }, {
					if({ !ruleIndexMap:has(key: BrowserStrings:LINT_RULE_SYNTAX_ERROR) }, {
						ruleIndexMap:set(key: BrowserStrings:LINT_RULE_SYNTAX_ERROR, value: ruleNames:length());
						ruleNames:add(item: BrowserStrings:LINT_RULE_SYNTAX_ERROR);
					});
					totalIssues: totalIssues + fr:syntaxErrors:length();
				}, {
					local Int is ii: 0;
					while({ ii < fr:issues:length() }, {
						local String is rName: ruleDisplayName(iss: fr:issues:get(index: ii));
						if({ !ruleIndexMap:has(key: rName) }, {
							ruleIndexMap:set(key: rName, value: ruleNames:length());
							ruleNames:add(item: rName);
						});
						ii: ii + 1;
					});
					totalIssues: totalIssues + fr:issues:length();
				});
			});
			fi: fi + 1;
		});
	}

	## Rebuilds [tableRows], [rowPaths], [rowLines], and [filterSummary] for the selected [ruleChecked] and [fileChecked] masks.
	Function is rebuildFiltered(Array of Boolean is ruleChecked, Array of Boolean is fileChecked){
		tableRows:clear();
		rowPaths:clear();
		rowLines:clear();
		local Int is fi: 0;
		while({ fi < report:fileResults:length() }, {
			local LintFileResult is fr: report:fileResults:get(index: fi);
			local Int is fIdx: fileIndexMap:get(key: fr:path, default: -1);
			local Boolean is fileOk: fIdx < 0 || fIdx >= fileChecked:length() || fileChecked:get(index: fIdx, default: true);
			if({ fileOk }, {
				local String is relPath: displayPath(fullPath: fr:path);
				if({ fr:broken }, {
					local Int is srIdx: ruleIndexMap:get(key: BrowserStrings:LINT_RULE_SYNTAX_ERROR, default: -1);
					local Boolean is srOk: srIdx < 0 || srIdx >= ruleChecked:length() || ruleChecked:get(index: srIdx, default: true);
					if({ srOk }, {
						local Int is sei: 0;
						while({ sei < fr:syntaxErrors:length() }, {
							tableRows:add(item: Array([BrowserStrings:LINT_SEV_ERROR, BrowserStrings:LINT_RULE_SYNTAX_ERROR, relPath, BrowserStrings:LINT_NO_LINE, fr:syntaxErrors:get(index: sei)]));
							rowPaths:add(item: fr:path);
							rowLines:add(item: 1);
							sei: sei + 1;
						});
					});
				}, {
					local Int is ii: 0;
					while({ ii < fr:issues:length() }, {
						local LintIssue is iss: fr:issues:get(index: ii);
						local String is rName: ruleDisplayName(iss: iss);
						local Int is rIdx: ruleIndexMap:get(key: rName, default: -1);
						local Boolean is ruleOk: rIdx < 0 || rIdx >= ruleChecked:length() || ruleChecked:get(index: rIdx, default: true);
						if({ ruleOk }, {
							local String is sev: if({ iss:isWarning }, { BrowserStrings:LINT_SEV_WARNING }, { BrowserStrings:LINT_SEV_NOTICE });
							local String is lineStr: if({ iss:line > 0 }, { "{{iss:line}}" }, { BrowserStrings:LINT_NO_LINE });
							tableRows:add(item: Array([sev, rName, relPath, lineStr, iss:message]));
							rowPaths:add(item: fr:path);
							rowLines:add(item: if({ iss:line > 0 }, { iss:line }, { 1 }));
						});
						ii: ii + 1;
					});
				});
			});
			fi: fi + 1;
		});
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
		if({ idx < 0 || idx >= rowPaths:length() }, { return 0; });
		local String is fpath: rowPaths:get(index: idx);
		if({ fpath == '' }, { return 0; });
		local Int is lineNum: rowLines:get(index: idx);
		local String is src: fileRead(path: fpath, default: '');
		codeFilePath:emit(value: fpath);
		codeText:emit(value: src);
		local String is relName: displayPath(fullPath: fpath);
		headerTitleText:emit(value: "{{relName}}:{{lineNum}}");
		hasPreview:emit(value: true);
		return lineNum;
	}

	## Closes the active code preview and restores the default tab header title.
	Function is closePreview(){
		headerTitleText:emit(value: BrowserStrings:LINT_TAB_TITLE);
		hasPreview:emit(value: false);
	}
}
