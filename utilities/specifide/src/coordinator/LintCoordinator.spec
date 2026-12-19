#! Package specifide:coordinator
#! Feature coordinator running [base:tooling:lint:LintRunner] off the UI thread with severity filtering.

## Implements [ILintCoordinator] over a background [LintRunner] worker.
Class of ILintCoordinator is LintCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as File(), SpinLock]],
		['base', 'tooling', 'lint', [LintFileResult, LintIssue, LintReport, LintRunner]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, ILintCoordinator, NoOpIdeHost]],
		['specifide', 'model', [LintFilterMode, LintFixPreview]],
		['specifide', 'util', LintFixPreviewBuilder]
	];

	local IIdeHost is host: NoOpIdeHost();
	local Function is spawnTask: local Function(Function is _task){};
	local Boolean is hasSpawner: false;
	local Function(String, Int) is onOpenLocationCb: local Function(String is _file, Int is _line){};
	local String is projectDir: '';
	local SpinLock is lock: ();
	local Int is runGen: 0;
	local Array of LintReport is reportQueue: Array();

	local LintReport is lastReport: ();
	local Boolean is hasReport: false;
	local LintFilterMode is filterMode: LintFilterMode:ALL;
	local Array of String is rowFiles: Array();
	local Array of Int is rowLines: Array();
	local Array of LintIssue is rowIssues: Array();
	local Array of String is ruleNames: Array();
	local Map of Int is ruleIndexMap: Map();
	local Array of String is fileFullPaths: Array();
	local Array of String is fileDisplayNames: Array();
	local Map of Int is fileIndexMap: Map();
	local Array of Boolean is ruleCheckedMask: Array();
	local Array of Boolean is fileCheckedMask: Array();
	local LintFixPreviewBuilder is fixBuilder: ();
	local LintFixPreview is activeFix: ();
	local String is activeFixUpdatedSrc: '';

	local BoolEmitter is runningEm: (initial: false);
	local TextEmitter is statusEm: (initial: 'Idle — click Run Lint to analyze the project.');
	local ListEmitter of Array of String is issueRowsEm: (initial: []);
	local ListEmitter of String is ruleOptionsEm: (initial: []);
	local ListEmitter of String is fileOptionsEm: (initial: []);
	local BoolEmitter is hasFixEm: (initial: false);
	local IntEmitter is fixRevEm: (initial: 0);
	local BoolEmitter is fAllEm: (initial: true);
	local BoolEmitter is fWarnEm: (initial: false);
	local BoolEmitter is fNoticeEm: (initial: false);
	local BoolEmitter is fErrorEm: (initial: false);

	## Initializes [LintCoordinator] with [host], [spawnTask], [enableWorker], and [onOpenLocation].
	replace Function is init(
		IIdeHost is host: NoOpIdeHost(),
		Function is spawnTask: local Function(Function is _task){},
		Boolean is enableWorker: false,
		Function(String, Int) is onOpenLocation: local Function(String is _file, Int is _line){}
	){
		:host: host;
		:spawnTask: spawnTask;
		hasSpawner: enableWorker;
		onOpenLocationCb: onOpenLocation;
	}

	## Releases callbacks and invalidates in-flight lint jobs during teardown.
	Function is destroy(){
		lock:lock();
		runGen: runGen + 1;
		lock:unlock();
		host: NoOpIdeHost();
		onOpenLocationCb: local Function(String is _file, Int is _line){};
	}

	## Sets the active project directory scanned by [runLint] and clears stale diagnostics on project switch.
	Function is setProjectDir(String is dirPath){
		if { projectDir == dirPath } then { return; }
		projectDir: dirPath;
		lock:lock();
		runGen: runGen + 1;
		reportQueue: Array();
		lock:unlock();
		runningEm:emit(value: false);
		clearResults();
	}

	replace Function of BoolEmitter is running(){ runningEm }
	replace Function of TextEmitter is statusText(){ statusEm }
	replace Function of ListEmitter of Array of String is issueRows(){ issueRowsEm }
	replace Function of ListEmitter of String is ruleOptions(){ ruleOptionsEm }
	replace Function of ListEmitter of String is fileOptions(){ fileOptionsEm }
	replace Function of BoolEmitter is hasFixPreview(){ hasFixEm }
	replace Function of IntEmitter is fixPreviewRevision(){ fixRevEm }
	replace Function of LintFixPreview is currentFixPreview(){ activeFix }
	replace Function of BoolEmitter is filterAllSelected(){ fAllEm }
	replace Function of BoolEmitter is filterWarnSelected(){ fWarnEm }
	replace Function of BoolEmitter is filterNoticeSelected(){ fNoticeEm }
	replace Function of BoolEmitter is filterErrorSelected(){ fErrorEm }

	local Function of String is displayPath(String is fullPath){
		local String is prefix: "{{projectDir}}/";
		if { projectDir != '' && fullPath:startsWith(prefix: prefix) } then {
			return fullPath:substring(start: prefix:length(), end: fullPath:length());
		}
		return fullPath;
	}

	local Function of String is ruleLabel(LintIssue is iss){
		if { iss:ruleName != '' } then { return iss:ruleName; }
		if { iss:ruleId != '' } then { return iss:ruleId; }
		return 'other';
	}

	local Function is registerRuleFacet(String is rName, [String] is rOut){
		if { ruleIndexMap:has(key: rName) } then { return; }
		ruleIndexMap:set(key: rName, value: ruleNames:length());
		ruleNames:add(item: rName);
		ruleCheckedMask:add(item: true);
		rOut:push(item: rName);
	}

	local Function is registerFileFacets(LintFileResult is fr, [String] is rOut, [String] is fOut){
		if { !fr:broken && fr:issues:length() == 0 } then { return; }
		if { !fileIndexMap:has(key: fr:path) } then {
			fileIndexMap:set(key: fr:path, value: fileFullPaths:length());
			fileFullPaths:add(item: fr:path);
			local String is disp: displayPath(fullPath: fr:path);
			fileDisplayNames:add(item: disp);
			fileCheckedMask:add(item: true);
			fOut:push(item: disp);
		}
		if { fr:broken } then {
			registerRuleFacet(rName: 'syntax-error', rOut: rOut);
			return;
		}
		times fr:issues:length() { (Int is ii)
			registerRuleFacet(rName: ruleLabel(iss: fr:issues:get(index: ii)), rOut: rOut);
		}
	}

	local Function is indexReportFacets(){
		ruleNames: Array();
		ruleIndexMap: Map();
		fileFullPaths: Array();
		fileDisplayNames: Array();
		fileIndexMap: Map();
		ruleCheckedMask: Array();
		fileCheckedMask: Array();
		local [String] is rOut: [];
		local [String] is fOut: [];
		if { hasReport } then {
			times lastReport:fileResults:length() { (Int is fi)
				registerFileFacets(fr: lastReport:fileResults:get(index: fi), rOut: rOut, fOut: fOut);
			}
		}
		ruleOptionsEm:emit(value: rOut);
		fileOptionsEm:emit(value: fOut);
	}

	local Function of Boolean is isRuleAllowed(String is ruleName){
		if { ruleCheckedMask:length() == 0 } then { return true; }
		local Int is idx: ruleIndexMap:get(key: ruleName, default: -1);
		if { idx < 0 || idx >= ruleCheckedMask:length() } then { return true; }
		return ruleCheckedMask:get(index: idx, default: true);
	}

	local Function of Boolean is isFileAllowed(String is fullPath){
		if { fileCheckedMask:length() == 0 } then { return true; }
		local Int is idx: fileIndexMap:get(key: fullPath, default: -1);
		if { idx < 0 || idx >= fileCheckedMask:length() } then { return true; }
		return fileCheckedMask:get(index: idx, default: true);
	}

	local Function is clearFixPreviewState(){
		activeFix: LintFixPreview();
		activeFixUpdatedSrc: '';
		hasFixEm:emit(value: false);
		fixRevEm:emit(value: fixRevEm:current() + 1);
	}

	local Function is rebuildRows(){
		rowFiles: Array();
		rowLines: Array();
		rowIssues: Array();
		local [Array of String] is rows: [];
		if { !hasReport } then {
			issueRowsEm:emit(value: rows);
			return;
		}
		local Int is warns: 0;
		local Int is notices: 0;
		local Int is broken: 0;
		times lastReport:fileResults:length() { (Int is fi)
			local LintFileResult is fr: lastReport:fileResults:get(index: fi);
			local String is shortPath: displayPath(fullPath: fr:path);
			local Boolean is fileOk: isFileAllowed(fullPath: fr:path);
			if { fr:broken } then {
				broken: broken + 1;
				if { fileOk && isRuleAllowed(ruleName: 'syntax-error') && (filterMode == LintFilterMode:ALL || filterMode == LintFilterMode:ERRORS) } then {
					local String is msg: if({ fr:syntaxErrors:length() > 0 }, { fr:syntaxErrors:get(index: 0) }, { 'Syntax error' });
					rows:push(item: Array(['Error', 'syntax-error', shortPath, msg]));
					rowFiles:add(item: fr:path);
					rowLines:add(item: 1);
					rowIssues:add(item: LintIssue());
				}
			} else {
				times fr:issues:length() { (Int is ii)
					local LintIssue is iss: fr:issues:get(index: ii);
					local Boolean is isWarn: iss:isWarning;
					if { isWarn } then { warns: warns + 1; } else { notices: notices + 1; }
					local String is rule: ruleLabel(iss: iss);
					local Boolean is sevOk: filterMode == LintFilterMode:ALL
						|| (filterMode == LintFilterMode:WARNINGS && isWarn)
						|| (filterMode == LintFilterMode:NOTICES && !isWarn);
					if { sevOk && fileOk && isRuleAllowed(ruleName: rule) } then {
						local String is sev: if({ isWarn }, { 'Warning' }, { 'Notice' });
						local String is loc: if({ iss:line > 0 }, { "{{shortPath}}:{{iss:line}}" }, { shortPath });
						rows:push(item: Array([sev, rule, loc, iss:message]));
						rowFiles:add(item: fr:path);
						rowLines:add(item: iss:line);
						rowIssues:add(item: iss);
					}
				}
			}
		}
		issueRowsEm:emit(value: rows);
		statusEm:emit(value: "{{lastReport:fileResults:length()}} file(s) · {{warns}} warning(s) · {{notices}} notice(s) · {{broken}} broken");
	}

	replace Function is setFilterMode(LintFilterMode is mode){
		filterMode: mode;
		fAllEm:emit(value: mode == LintFilterMode:ALL);
		fWarnEm:emit(value: mode == LintFilterMode:WARNINGS);
		fNoticeEm:emit(value: mode == LintFilterMode:NOTICES);
		fErrorEm:emit(value: mode == LintFilterMode:ERRORS);
		rebuildRows();
		host:requestUiRedraw();
	}

	replace Function is runLint(){
		if { projectDir == '' } then {
			statusEm:emit(value: 'No project directory open.');
			return;
		}
		lock:lock();
		runGen: runGen + 1;
		local Int is myGen: runGen;
		lock:unlock();
		runningEm:emit(value: true);
		statusEm:emit(value: 'Linting project...');
		host:requestUiRedraw();

		if { !hasSpawner } then { return; }
		local >>LintCoordinator<< is selfQ: ();
		selfQ:push(item: :);
		local >>IIdeHost<< is hostQ: ();
		hostQ:push(item: host);
		local String is targetDir: projectDir;
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local LintCoordinator is selfRef: selfQ:pop(default: LintCoordinator());
			local IIdeHost is wHost: hostQ:pop(default: NoOpIdeHost());
			local LintReport is rep: LintRunner():lintDirectory(dir: targetDir);
			selfRef:lock:lock();
			if { selfRef:runGen == myGen } then {
				selfRef:reportQueue:add(item: rep);
			}
			selfRef:lock:unlock();
			wHost:requestUiRedraw();
		});
	}

	replace Function is setRuleFilterMask(Array of Boolean is mask){
		ruleCheckedMask: mask;
		rebuildRows();
		host:requestUiRedraw();
	}

	replace Function is setFileFilterMask(Array of Boolean is mask){
		fileCheckedMask: mask;
		rebuildRows();
		host:requestUiRedraw();
	}

	replace Function is selectIssueAt(Int is index){
		if { index < 0 || index >= rowIssues:length() } then {
			clearFixPreviewState();
			host:requestUiRedraw();
			return;
		}
		local String is fp: rowFiles:get(index: index);
		local Int is ln: rowLines:get(index: index);
		local LintIssue is iss: rowIssues:get(index: index);
		local Array of String is updatedOut: Array();
		local LintFixPreview is preview: fixBuilder:build(filePath: fp, lineNum: ln, iss: iss, outUpdatedSource: updatedOut);
		if { preview:filePath == '' || updatedOut:length() == 0 } then {
			clearFixPreviewState();
		} else {
			activeFix: preview;
			activeFixUpdatedSrc: updatedOut:get(index: 0, default: '');
			hasFixEm:emit(value: true);
			fixRevEm:emit(value: fixRevEm:current() + 1);
		}
		host:requestUiRedraw();
	}

	replace Function is applySelectedFix(){
		if { activeFix:filePath == '' || activeFixUpdatedSrc == '' } then { return; }
		local String is targetPath: activeFix:filePath;
		local String is nextSource: activeFixUpdatedSrc;
		File:fileWrite(path: targetPath, content: nextSource);
		local LintFileResult is nextRes: LintRunner():lintFile(path: targetPath);
		times lastReport:fileResults:length() { (Int is fi)
			if { lastReport:fileResults:get(index: fi):path == targetPath } then {
				lastReport:fileResults:set(index: fi, item: nextRes);
			}
		}
		clearFixPreviewState();
		rebuildRows();
		host:requestUiRedraw();
	}

	replace Function is dismissFixPreview(){
		clearFixPreviewState();
		host:requestUiRedraw();
	}

	replace Function is clearResults(){
		hasReport: false;
		lastReport: LintReport();
		clearFixPreviewState();
		indexReportFacets();
		rebuildRows();
		statusEm:emit(value: 'Idle — click Run Lint to analyze the project.');
		host:requestUiRedraw();
	}

	replace Function is openIssueAt(Int is index){
		if { index < 0 || index >= rowFiles:length() } then { return; }
		onOpenLocationCb(rowFiles:get(index: index), rowLines:get(index: index));
	}

	## Drains completed background [LintReport] results onto the UI thread.
	Function is pollResults(){
		local Array of LintReport is batch: Array();
		lock:lock();
		times reportQueue:length() { (Int is i)
			batch:add(item: reportQueue:get(index: i));
		}
		reportQueue:clear();
		lock:unlock();
		if { batch:length() == 0 } then { return; }
		lastReport: batch:get(index: batch:length() - 1);
		hasReport: true;
		runningEm:emit(value: false);
		clearFixPreviewState();
		indexReportFacets();
		rebuildRows();
		host:requestUiRedraw();
	}
}
