#! Package spectoolkit:coordinator
#! CIMV Coordinator for the SpecUnit Test Runner tab, owning suite outcomes,
#! progress calculations, and source documentation extraction.

Class is TestRunnerCoordinator{
	replace [String] is namespace: ['spectoolkit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'struct', [Array, Map]],
		['base', 'tooling', 'unit', [SpecUnitCaseResult, SpecUnitProtocol, SpecUnitSuiteOutcome, SpecUnitSuiteWork]],
		['spectoolkit', 'index', DocParser],
		['spectoolkit', 'model', [DocFileEntry, DocSymbol, SuiteDocSummary]],
		['spectoolkit', 'util', BrowserStrings]
	];

	String is rootDir: '';
	Array of SpecUnitSuiteWork is suites: Array();
	Array of SpecUnitSuiteOutcome is outcomes: Array();
	Array of Boolean is completedFlags: Array();

	## Initializes state for [suites] under [rootDir].
	replace Function is init(String is rootDir: '', Array of SpecUnitSuiteWork is suites: Array()){
		:rootDir: rootDir;
		:suites: suites;
		resetForRun();
	}

	## Resets all per-suite outcomes and completion flags for a fresh run.
	Function is resetForRun(){
		outcomes: Array();
		completedFlags: Array();
		local Int is i: 0;
		while { i < suites:length() } {
			local SpecUnitSuiteWork is sw: suites:get(index: i);
			outcomes:add(item: SpecUnitSuiteOutcome(path: sw:path));
			completedFlags:add(item: false);
			i: i + 1;
		}
	}

	## Builds the initial table rows (`[Suite, '', 'Pending']`) for all suites.
	Function of Array of Array of String is initialTableRows(){
		local Array of Array of String is rows: Array();
		local Int is i: 0;
		while { i < suites:length() } {
			local SpecUnitSuiteWork is sw: suites:get(index: i);
			rows:add(item: Array([sw:path, '', BrowserStrings:UNIT_STATE_PENDING]));
			i: i + 1;
		}
		return rows;
	}

	## Returns `true` when suite [idx] has completed.
	Function of Boolean is isCompleted(Int is idx){
		if { idx < 0 || idx >= completedFlags:length() } then { return false; }
		return completedFlags:get(index: idx, default: false);
	}

	## Returns the recorded [SpecUnitSuiteOutcome] for suite [idx].
	Function of SpecUnitSuiteOutcome is outcomeAt(Int is idx){
		if { idx < 0 || idx >= outcomes:length() } then { return SpecUnitSuiteOutcome(); }
		return outcomes:get(index: idx);
	}

	## Records [outcome] for suite [idx] and returns the updated overall progress fraction in `[0.0, 1.0]`.
	Function of Float is recordOutcome(Int is idx, SpecUnitSuiteOutcome is outcome){
		if { idx >= 0 && idx < outcomes:length() } then {
			outcomes:set(index: idx, item: outcome);
			completedFlags:set(index: idx, item: true);
		}
		return overallProgressFraction();
	}

	## Returns the fraction of completed suites in `[0.0, 1.0]`.
	Function of Float is overallProgressFraction(){
		if { suites:length() == 0 } then { return 1.0; }
		local Int is doneSuites: 0;
		local Int is i: 0;
		while { i < completedFlags:length() } {
			if { completedFlags:get(index: i, default: false) } then { doneSuites: doneSuites + 1; }
			i: i + 1;
		}
		return (doneSuites as Float) / (suites:length() as Float);
	}

	## Computes per-suite progress fraction for [done] of [total] tests.
	Function of Float is suiteProgressFraction(Int is done, Int is total){
		if { total <= 0 } then { return 0.0; }
		return (done as Float) / (total as Float);
	}

	## Returns the display text for a [SpecUnitCaseResult] body.
	Function of String is caseBodyText(SpecUnitCaseResult is cr){
		if { cr:output != '' } then { return cr:output; }
		return if({ cr:passed }, { BrowserStrings:UNIT_CASE_PASSED }, { BrowserStrings:UNIT_CASE_FAILED });
	}

	## Returns the semantic row/header tint kind for a pass/fail boolean.
	Function of Int is tintKindFor(Boolean is passed){
		return if({ passed }, { BrowserStrings:TINT_PASS }, { BrowserStrings:TINT_FAIL });
	}

	## Extracts the method name after the `Class.` prefix in [caseName].
	Function of String is extractMethodName(String is caseName){
		local Int is dotIdx: caseName:indexOf(search: '.');
		return if({ dotIdx >= 0 }, { caseName:substring(start: dotIdx + 1, end: caseName:length()) }, { caseName });
	}

	local Function of String is filterDirectives(String is raw){
		local Array of String is lines: raw:trim():split(delimiter: "\n");
		local String is out: '';
		local Int is i: 0;
		while { i < lines:length() } {
			local String is dt: lines:get(index: i):trim();
			if { dt != '' && !SpecUnitProtocol:isDirectiveTag(trimmedLine: dt) } then {
				out: if({ out == '' }, { dt }, { "{{out}}\n{{dt}}" });
			}
			i: i + 1;
		}
		return out;
	}

	## Parses class-level and per-test method documentation for [suitePath], filtering SpecUnit directives.
	Function of SuiteDocSummary is loadSuiteDocs(String is suitePath){
		local String is relFile: suitePath;
		local Int is hashIdx: relFile:indexOf(search: '#');
		if { hashIdx > 0 } then { relFile: relFile:substring(start: 0, end: hashIdx); }
		local String is absFile: if({ relFile:startsWith(prefix: '/') }, { relFile }, { "{{rootDir}}/{{relFile}}" });
		local String is srcText: fileRead(path: absFile, default: '');
		if { srcText == '' } then { return SuiteDocSummary(); }

		local DocFileEntry is fe: DocParser():parseSpecFile(filePath: absFile, content: srcText);
		local String is classDoc: filterDirectives(raw: fe:summary);

		local Map of String is methodDocs: Map();
		local Int is si: 0;
		while { si < fe:symbols:length() } {
			local DocSymbol is sym: fe:symbols:get(index: si);
			local String is sDoc: filterDirectives(raw: sym:docComment);
			if { sym:kind == BrowserStrings:SYM_CLASS && sDoc != '' && sDoc != classDoc } then {
				classDoc: if({ classDoc == '' }, { sDoc }, { "{{classDoc}}\n{{sDoc}}" });
			}
			if { sym:kind == BrowserStrings:SYM_METHOD && sDoc != '' } then {
				methodDocs:set(key: sym:name, value: sDoc);
			}
			si: si + 1;
		}
		return SuiteDocSummary(classDoc: classDoc, methodDocs: methodDocs);
	}
}
