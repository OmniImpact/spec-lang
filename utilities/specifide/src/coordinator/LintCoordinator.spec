#! Package specifide:coordinator
#! Feature coordinator running [base:tooling:lint:LintRunner] off the UI thread with severity filtering.

## Implements [ILintCoordinator] over a background [LintRunner] worker.
Class of ILintCoordinator is LintCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['base', 'sys', SpinLock],
		['base', 'tooling', 'lint', [LintFileResult, LintIssue, LintReport, LintRunner]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, ILintCoordinator, NoOpIdeHost]],
		['specifide', 'model', LintFilterMode]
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

	local BoolEmitter is runningEm: (initial: false);
	local TextEmitter is statusEm: (initial: 'Idle — click Run Lint to analyze the project.');
	local ListEmitter of Array of String is issueRowsEm: (initial: []);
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

	local Function is rebuildRows(){
		rowFiles: Array();
		rowLines: Array();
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
			if { fr:broken } then {
				broken: broken + 1;
				if { filterMode == LintFilterMode:ALL || filterMode == LintFilterMode:ERRORS } then {
					local String is msg: if({ fr:syntaxErrors:length() > 0 }, { fr:syntaxErrors:get(index: 0) }, { 'Syntax error' });
					rows:push(item: Array(['Error', 'syntax-error', shortPath, msg]));
					rowFiles:add(item: fr:path);
					rowLines:add(item: 1);
				}
			} else {
				times fr:issues:length() { (Int is ii)
					local LintIssue is iss: fr:issues:get(index: ii);
					local Boolean is isWarn: iss:isWarning;
					if { isWarn } then { warns: warns + 1; } else { notices: notices + 1; }
					local Boolean is show: filterMode == LintFilterMode:ALL
						|| (filterMode == LintFilterMode:WARNINGS && isWarn)
						|| (filterMode == LintFilterMode:NOTICES && !isWarn);
					if { show } then {
						local String is sev: if({ isWarn }, { 'Warning' }, { 'Notice' });
						local String is rule: if({ iss:ruleName != '' }, { iss:ruleName }, { iss:ruleId });
						local String is loc: if({ iss:line > 0 }, { "{{shortPath}}:{{iss:line}}" }, { shortPath });
						rows:push(item: Array([sev, rule, loc, iss:message]));
						rowFiles:add(item: fr:path);
						rowLines:add(item: iss:line);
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

	replace Function is clearResults(){
		hasReport: false;
		lastReport: LintReport();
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
		rebuildRows();
		host:requestUiRedraw();
	}
}
