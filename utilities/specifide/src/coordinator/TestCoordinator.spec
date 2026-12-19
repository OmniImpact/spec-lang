#! Package specifide:coordinator
#! Feature coordinator discovering and running SpecUnit suites asynchronously via [SpecUnitBatchRunner].

## Implements [ITestCoordinator] over [SpecUnitBatchRunner] and [TestProgressListener].
Class of ITestCoordinator is TestCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['base', 'tooling', 'unit', [SpecUnitBatchRunner, SpecUnitCaseResult, SpecUnitProtocol, SpecUnitSuiteOutcome, SpecUnitSuiteWork]],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, ITestCoordinator, NoOpIdeHost]],
		['specifide', 'model', [DocItemKind, DocSymbolEntry, TestCaseDetail, TestEventKind, TestProgressEvent]],
		['specifide', 'util', [DocIndexer, TestProgressListener]]
	];

	local IIdeHost is host: NoOpIdeHost();
	local Function is spawnTask: local Function(Function is _task){};
	local Boolean is hasSpawner: false;
	local Function(String, Int) is onOpenLocationCb: local Function(String is _file, Int is _line){};
	local String is projectDir: '';
	local TestProgressListener is listener: ();

	local Array of SpecUnitSuiteWork is suites: Array();
	local Array of String is suiteStates: Array();
	local Array of Float is suiteProgress: Array();
	local Array of SpecUnitSuiteOutcome is suiteOutcomes: Array();
	local Int is selectedIdx: -1;
	local Int is completedCount: 0;
	local Int is currentRunGen: 0;

	local BoolEmitter is runningEm: (initial: false);
	local TextEmitter is statusEm: (initial: 'Idle — click Run All to execute SpecUnit suites.');
	local FloatEmitter is progressEm: (initial: 0.0);
	local ListEmitter of Array of String is suiteRowsEm: (initial: []);
	local ListEmitter of Array of String is caseRowsEm: (initial: []);
	local ListEmitter of Float is compileProgEm: (initial: []);
	local ListEmitter of Boolean is compilingFlagsEm: (initial: []);
	local TextEmitter is suiteDocEm: (initial: '');
	local IntEmitter is caseDetRevEm: (initial: 0);
	local Array of TestCaseDetail is caseDetails: Array();
	local TextEmitter is outputEm: (initial: '');
	local BoolEmitter is hasOutputEm: (initial: false);

	## Initializes [TestCoordinator] with [host], [spawnTask], [enableWorker], and [onOpenLocation].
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
		listener: TestProgressListener(host: host);
	}

	## Cancels any running batch and releases callbacks during teardown.
	Function is destroy(){
		listener:requestCancel();
		host: NoOpIdeHost();
		onOpenLocationCb: local Function(String is _file, Int is _line){};
	}

	## Updates the active project directory and clears stale results from any previous project.
	Function is setProjectDir(String is dirPath){
		if { projectDir == dirPath } then { return; }
		projectDir: dirPath;
		listener:invalidate();
		currentRunGen: currentRunGen + 1;
		runningEm:emit(value: false);
		clearResults();
	}

	replace Function of BoolEmitter is running(){ runningEm }
	replace Function of TextEmitter is statusText(){ statusEm }
	replace Function of FloatEmitter is progress(){ progressEm }
	replace Function of ListEmitter of Array of String is suiteRows(){ suiteRowsEm }
	replace Function of ListEmitter of Array of String is selectedCaseRows(){ caseRowsEm }
	replace Function of TextEmitter is selectedSuiteDoc(){ suiteDocEm }
	replace Function of IntEmitter is caseDetailsRevision(){ caseDetRevEm }
	replace Function of Array of TestCaseDetail is selectedCaseDetails(){ caseDetails }
	replace Function of ListEmitter of Float is compileProgress(){ compileProgEm }
	replace Function of ListEmitter of Boolean is compilingFlags(){ compilingFlagsEm }
	replace Function of TextEmitter is selectedOutputText(){ outputEm }
	replace Function of BoolEmitter is hasSelectedOutput(){ hasOutputEm }

	local Function is emitSelectedOutput(String is text){
		outputEm:emit(value: text);
		hasOutputEm:emit(value: text != '');
	}

	local Function of String is displayPath(String is fullPath){
		local String is prefix: "{{projectDir}}/";
		if { projectDir != '' && fullPath:startsWith(prefix: prefix) } then {
			return fullPath:substring(start: prefix:length(), end: fullPath:length());
		}
		return fullPath;
	}

	local Function is rebuildRows(){
		local [Array of String] is rows: [];
		local [Float] is progs: [];
		local [Boolean] is compFlags: [];
		times suites:length() { (Int is i)
			local SpecUnitSuiteWork is sw: suites:get(index: i);
			local String is st: suiteStates:get(index: i, default: 'Pending');
			local Float is pr: suiteProgress:get(index: i, default: 0.0);
			local SpecUnitSuiteOutcome is out: suiteOutcomes:get(index: i, default: SpecUnitSuiteOutcome());
			local String is stLabel: if({ st == 'Compiling' }, { "Compiling {{(pr * 100.0) as Int}}%" }, { st });
			local String is pStr: if({ st == 'Passed' || st == 'Failed' }, { "{{out:testsPassed}}" }, { '' });
			local String is fStr: if({ st == 'Passed' || st == 'Failed' }, { "{{out:testsFailed}}" }, { '' });
			local String is noteStr: if({ st == 'Passed' || st == 'Failed' }, { out:note }, { '' });
			rows:push(item: Array([stLabel, displayPath(fullPath: sw:path), pStr, fStr, noteStr]));
			progs:push(item: pr);
			compFlags:push(item: st == 'Compiling');
		}
		suiteRowsEm:emit(value: rows);
		compileProgEm:emit(value: progs);
		compilingFlagsEm:emit(value: compFlags);
	}

	local Function is emitOverallProgress(){
		if { suites:length() == 0 } then { return; }
		local Float is sum: 0.0;
		times suites:length() { (Int is i)
			local String is st: suiteStates:get(index: i, default: 'Pending');
			if { st == 'Passed' || st == 'Failed' } then {
				sum: sum + 1.0;
			} else if { st == 'Running' } then {
				sum: sum + 0.9;
			} else if { st == 'Compiling' } then {
				sum: sum + suiteProgress:get(index: i, default: 0.0) * 0.85;
			}
		}
		progressEm:emit(value: sum / (suites:length() as Float));
	}

	local Function of String is extractMethodName(String is caseName){
		local Int is dotIdx: caseName:indexOf(search: '.');
		return if({ dotIdx >= 0 }, { caseName:substring(start: dotIdx + 1, end: caseName:length()) }, { caseName });
	}

	local Function of String is filterDirectives(String is raw){
		local Array of String is lines: raw:trim():split(delimiter: "\n");
		local [String] is kept: [];
		times lines:length() { (Int is i)
			local String is t: lines:get(index: i):trim();
			if { t != '' && !SpecUnitProtocol:isDirectiveTag(trimmedLine: t) } then {
				kept:push(item: t);
			}
		}
		return Array(kept):join(separator: "\n");
	}

	local Function is refreshSelectedOutput(){
		local [Array of String] is cRows: [];
		caseDetails: Array();
		if { selectedIdx < 0 || selectedIdx >= suiteOutcomes:length() } then {
			suiteDocEm:emit(value: '');
			caseRowsEm:emit(value: cRows);
			caseDetRevEm:emit(value: caseDetRevEm:current() + 1);
			emitSelectedOutput(text: '');
			return;
		}
		local SpecUnitSuiteOutcome is out: suiteOutcomes:get(index: selectedIdx);
		local String is suitePath: if({ out:path != '' }, { out:path }, { suites:get(index: selectedIdx):path });
		local String is srcText: File:fileReadResult(path: suitePath):unwrapOr(default: '');
		local String is classDoc: '';
		local Map of String is methodDocs: Map();
		if { srcText != '' } then {
			local DocIndexer is docIdx: ();
			local Array of DocSymbolEntry is syms: docIdx:extractSpecSymbols(fullPath: suitePath, content: srcText);
			local String is hdr: filterDirectives(raw: docIdx:extractSpecHeaderDoc(content: srcText));
			classDoc: hdr;
			times syms:length() { (Int is si)
				local DocSymbolEntry is sym: syms:get(index: si);
				local String is sDoc: filterDirectives(raw: sym:doc);
				if { sym:kind == DocItemKind:CLASS && sDoc != '' && sDoc != classDoc } then {
					classDoc: if({ classDoc == '' }, { sDoc }, { "{{classDoc}}\n{{sDoc}}" });
				} else if { sym:kind == DocItemKind:METHOD && sDoc != '' } then {
					methodDocs:set(key: sym:name, value: sDoc);
				}
			}
		}
		suiteDocEm:emit(value: classDoc);
		times out:cases:length() { (Int is i)
			local SpecUnitCaseResult is cr: out:cases:get(index: i);
			local String is tag: if({ cr:passed }, { 'PASS' }, { 'FAIL' });
			local String is detail: if({ cr:output != '' }, { cr:output:trim() }, { if({ cr:passed }, { 'Passed' }, { 'Failed' }) });
			local String is mName: extractMethodName(caseName: cr:name);
			local String is mDoc: methodDocs:get(key: mName, default: '');
			cRows:push(item: Array([tag, cr:name, detail]));
			caseDetails:add(item: TestCaseDetail(name: cr:name, passed: cr:passed, doc: mDoc, output: detail));
		}
		caseRowsEm:emit(value: cRows);
		caseDetRevEm:emit(value: caseDetRevEm:current() + 1);
		if { cRows:length() == 0 && out:rawOutput != '' } then {
			emitSelectedOutput(text: out:rawOutput);
		} else {
			emitSelectedOutput(text: '');
		}
	}

	replace Function is runAll(){
		if { projectDir == '' } then {
			statusEm:emit(value: 'No project directory open.');
			return;
		}
		currentRunGen: listener:reset();
		local SpecUnitBatchRunner is disc: ();
		suites: disc:discoverDefaultDirs(root: projectDir);
		suiteStates: Array();
		suiteProgress: Array();
		suiteOutcomes: Array();
		completedCount: 0;
		selectedIdx: -1;
		suiteDocEm:emit(value: '');
		caseDetails: Array();
		caseRowsEm:emit(value: []);
		caseDetRevEm:emit(value: caseDetRevEm:current() + 1);
		emitSelectedOutput(text: '');
		times suites:length() { (Int is _i)
			suiteStates:add(item: 'Pending');
			suiteProgress:add(item: 0.0);
			suiteOutcomes:add(item: SpecUnitSuiteOutcome());
		}
		rebuildRows();
		if { suites:length() == 0 } then {
			progressEm:emit(value: 0.0);
			runningEm:emit(value: false);
			statusEm:emit(value: 'No Test*.spec suites found.');
			host:requestUiRedraw();
			return;
		}
		progressEm:emit(value: 0.02);
		runningEm:emit(value: true);
		statusEm:emit(value: "Running {{suites:length()}} suite(s)...");
		host:requestUiRedraw();

		if { !hasSpawner } then { return; }
		local String is rootCopy: projectDir;
		local Array of SpecUnitSuiteWork is suiteCopy: Array();
		times suites:length() { (Int is i) suiteCopy:add(item: suites:get(index: i)); }
		local Int is runGenCopy: currentRunGen;
		local >>TestProgressListener<< is lQ: ();
		lQ:push(item: listener);
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local TestProgressListener is wL: lQ:pop(default: TestProgressListener());
			SpecUnitBatchRunner():runBatchParallel(
				root: rootCopy,
				suites: suiteCopy,
				listener: wL,
				streamCompileProgress: true
			);
			wL:markFinished(gen: runGenCopy);
		});
	}

	replace Function is stopRun(){
		listener:requestCancel();
		statusEm:emit(value: 'Cancelling test run...');
		host:requestUiRedraw();
	}

	replace Function is clearResults(){
		suites: Array();
		suiteStates: Array();
		suiteProgress: Array();
		suiteOutcomes: Array();
		selectedIdx: -1;
		completedCount: 0;
		progressEm:emit(value: 0.0);
		caseRowsEm:emit(value: []);
		emitSelectedOutput(text: '');
		rebuildRows();
		statusEm:emit(value: 'Idle — click Run All to execute SpecUnit suites.');
		host:requestUiRedraw();
	}

	replace Function is selectSuiteAt(Int is index){
		if { index < 0 || index >= suites:length() } then { return; }
		selectedIdx: index;
		refreshSelectedOutput();
		host:requestUiRedraw();
	}

	replace Function is openSuiteAt(Int is index){
		if { index < 0 || index >= suites:length() } then { return; }
		onOpenLocationCb(suites:get(index: index):path, 1);
	}

	local Function of Boolean is applyEvent(TestProgressEvent is ev){
		if { ev:runGen != currentRunGen } then { return false; }
		local Int is si: ev:idx;
		match ev:kind when [
			TestEventKind:COMPILING: {
				if { si < 0 || si >= suiteStates:length() } then { return false; }
				suiteStates:set(index: si, item: 'Compiling');
				suiteProgress:set(index: si, item: 0.02);
				local String is suiteRel: displayPath(fullPath: suites:get(index: si):path);
				statusEm:emit(value: "Compiling {{suiteRel}}...");
				emitOverallProgress();
				return true;
			},
			TestEventKind:COMPILE_PROGRESS: {
				if { si < 0 || si >= suiteProgress:length() } then { return false; }
				if { ev:fraction <= suiteProgress:get(index: si, default: 0.0) } then { return false; }
				suiteProgress:set(index: si, item: ev:fraction);
				emitOverallProgress();
				return true;
			},
			TestEventKind:RUNNING: {
				if { si < 0 || si >= suiteStates:length() } then { return false; }
				suiteStates:set(index: si, item: 'Running');
				suiteProgress:set(index: si, item: 1.0);
				local String is runRel: displayPath(fullPath: suites:get(index: si):path);
				statusEm:emit(value: "Running {{runRel}}...");
				emitOverallProgress();
				return true;
			},
			TestEventKind:COMPLETED: {
				if { si < 0 || si >= suiteStates:length() } then { return false; }
				local SpecUnitSuiteOutcome is o: ev:outcome;
				suiteOutcomes:set(index: si, item: o);
				suiteStates:set(index: si, item: if({ o:passed }, { 'Passed' }, { 'Failed' }));
				suiteProgress:set(index: si, item: 1.0);
				completedCount: completedCount + 1;
				emitOverallProgress();
				if { si == selectedIdx } then { refreshSelectedOutput(); }
				return true;
			},
			TestEventKind:FINISHED: {
				runningEm:emit(value: false);
				local Int is passedSuites: 0;
				local Int is failedSuites: 0;
				times suiteStates:length() { (Int is j)
					local String is st: suiteStates:get(index: j);
					if { st == 'Passed' } then { passedSuites: passedSuites + 1; }
					else if { st == 'Failed' } then { failedSuites: failedSuites + 1; }
				}
				if { !listener:isCancelled() } then {
					progressEm:emit(value: 1.0);
					statusEm:emit(value: "{{passedSuites}} passed · {{failedSuites}} failed ({{suites:length()}} suites)");
				} else {
					statusEm:emit(value: "Cancelled ({{passedSuites}} passed · {{failedSuites}} failed)");
				}
				return true;
			}
		]
		return false;
	}

	## Drains queued background [TestProgressListener] events onto the UI thread.
	Function is pollResults(){
		local Array of TestProgressEvent is evs: listener:drainEvents();
		if { evs:length() == 0 } then { return; }
		local Boolean is dirty: false;
		times evs:length() { (Int is i)
			if { applyEvent(ev: evs:get(index: i)) } then { dirty: true; }
		}
		if { dirty } then {
			rebuildRows();
			host:requestUiRedraw();
		}
	}
}
