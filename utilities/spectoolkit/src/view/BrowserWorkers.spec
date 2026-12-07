#! Package spectoolkit:view
#! Background worker channels bridging [DocIndex], [LintRunner], and
#! [SpecUnitBatchRunner] onto the [BrowserView] UI thread.

Class is BrowserWorkers{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [ThreadScope, Channel, ReadOnly]],
		['base', 'struct', Array],
		['base', 'suit', SuitApp],
		['base', 'tooling', 'lint', [LintReport, LintRunner]],
		['base', 'tooling', 'unit', [SpecUnitBatchRunner, SpecUnitSuiteWork]],
		['spectoolkit', 'model', [SearchHit, SearchResultBatch, UnitDiscoveryBatch, UnitProgressEvent, UnitProgressKind, UnitRunRequest]],
		['spectoolkit', 'index', DocIndex],
		['spectoolkit', 'viewmodel', BrowserViewModel],
		['spectoolkit', 'view', UnitWorkerListener]
	];

	Channel of SearchResultBatch is searchChannel: Channel:bounded(capacity: 4);
	Channel of String is searchReqChannel: Channel:bounded(capacity: 4);
	Channel of DocIndex is indexChannel: Channel:bounded(capacity: 4);
	Channel of String is indexReqChannel: Channel:bounded(capacity: 4);
	Channel of LintReport is lintChannel: Channel:bounded(capacity: 4);
	Channel of String is lintReqChannel: Channel:bounded(capacity: 4);
	Channel of UnitDiscoveryBatch is unitDiscChannel: Channel:bounded(capacity: 4);
	Channel of String is unitDiscReqChannel: Channel:bounded(capacity: 4);
	Channel of UnitProgressEvent is unitProgressChannel: Channel:bounded(capacity: 512);
	Channel of UnitRunRequest is unitRunReqChannel: Channel:bounded(capacity: 4);
	UnitWorkerListener is unitListener: UnitWorkerListener();
	Function is onUnitProgress: local Function(UnitProgressEvent is _ev){};

	## Spawns persistent background index, search, lint, and SpecUnit worker threads on [scope].
	Function is start(ThreadScope is scope, SuitApp is app, BrowserViewModel is vm){
		local ReadOnly of SuitApp is roApp: ReadOnly(value: app);
		local ReadOnly of BrowserViewModel is roVm: ReadOnly(value: vm);
		local Channel of String is idxReq: indexReqChannel;
		local Channel of DocIndex is idxOut: indexChannel;
		local Channel of String is srchReq: searchReqChannel;
		local Channel of SearchResultBatch is srchOut: searchChannel;
		local Channel of String is lntReq: lintReqChannel;
		local Channel of LintReport is lntOut: lintChannel;
		local Channel of String is uDiscReq: unitDiscReqChannel;
		local Channel of UnitDiscoveryBatch is uDiscOut: unitDiscChannel;
		local Channel of UnitRunRequest is uRunReq: unitRunReqChannel;
		local Channel of UnitProgressEvent is uProgOut: unitProgressChannel;
		unitListener:progressChannel: uProgOut;
		unitListener:roApp: roApp;
		local ReadOnly of UnitWorkerListener is roListener: ReadOnly(value: unitListener);

		scope:spawn(task: local Function(){
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is dirToIndex: idxReq:receive(default: '');
				if { dirToIndex == '' } then {
					keepGoing: false;
				} else {
					local DocIndex is bg: DocIndex();
					bg:indexDirectory(dir: dirToIndex);
					idxOut:send(item: bg);
					roApp:get():requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is q: srchReq:receive(default: '');
				if { q == '' } then {
					keepGoing: false;
				} else {
					local Array of SearchHit is hits: roVm:get():docIndex:searchHits(query: q, maxResults: 40);
					srchOut:send(item: SearchResultBatch(hasQuery: true, query: q, hits: hits));
					roApp:get():requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local LintRunner is runner: LintRunner();
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is dirToLint: lntReq:receive(default: '');
				if { dirToLint == '' } then {
					keepGoing: false;
				} else {
					local LintReport is rep: runner:lintDirectory(dir: dirToLint);
					lntOut:send(item: rep);
					roApp:get():requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local SpecUnitBatchRunner is runner: SpecUnitBatchRunner();
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is dirToDiscover: uDiscReq:receive(default: '');
				if { dirToDiscover == '' } then {
					keepGoing: false;
				} else {
					local Array of SpecUnitSuiteWork is suites: runner:discoverDefaultDirs(root: dirToDiscover);
					uDiscOut:send(item: UnitDiscoveryBatch(dirPath: dirToDiscover, suites: suites));
					roApp:get():requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local SpecUnitBatchRunner is runner: SpecUnitBatchRunner();
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local UnitRunRequest is req: uRunReq:receive(default: UnitRunRequest());
				if { req:rootDir == '' } then {
					keepGoing: false;
				} else {
					runner:runBatchParallel(root: req:rootDir, suites: req:suites, listener: roListener:get());
					uProgOut:send(item: UnitProgressEvent(kind: UnitProgressKind:FINISHED));
					roApp:get():requestUiRedraw();
				}
			}
		});
	}

	## Requests cancellation of the active SpecUnit run.
	Function is cancelUnitRun(){
		unitListener:requestCancel();
	}

	## Enqueues a background directory indexing request for [dir].
	Function is requestIndex(String is dir){
		indexReqChannel:send(item: dir);
	}

	## Enqueues a background full-text search request for [query].
	Function is requestSearch(String is query){
		searchReqChannel:send(item: query);
	}

	## Enqueues a background Spec Lint request for [dir].
	Function is requestLint(String is dir){
		lintReqChannel:send(item: dir);
	}

	## Enqueues background SpecUnit suite discovery for [dir].
	Function is requestUnitDiscovery(String is dir){
		unitDiscReqChannel:send(item: dir);
	}

	## Starts a background SpecUnit execution run for [suites] under [rootDir].
	Function is requestUnitRun(String is rootDir, Array of SpecUnitSuiteWork is suites){
		unitListener:resetCancel();
		unitRunReqChannel:send(item: UnitRunRequest(rootDir: rootDir, suites: suites));
	}

	## Drains any completed background index, search, lint, or SpecUnit results into [vm].
	Function is poll(BrowserViewModel is vm){
		local DocIndex is completed: indexChannel:tryReceive(default: DocIndex());
		if { completed:rootDir != '' } then {
			vm:applyCompletedIndex(completed: completed);
		}
		local SearchResultBatch is sBatch: searchChannel:tryReceive(default: SearchResultBatch());
		if { sBatch:hasQuery } then {
			vm:applySearchResults(hits: sBatch:hits, query: sBatch:query, hasQuery: true);
		}
		local LintReport is lRep: lintChannel:tryReceive(default: LintReport());
		if { lRep:rootDir != '' } then {
			vm:applyCompletedLint(report: lRep);
		}
		local UnitDiscoveryBatch is uDisc: unitDiscChannel:tryReceive(default: UnitDiscoveryBatch());
		if { uDisc:dirPath != '' } then {
			vm:applyUnitDiscovery(dirPath: uDisc:dirPath, suites: uDisc:suites);
		}
		local Boolean is drainingUnit: true;
		while { drainingUnit } {
			local UnitProgressEvent is uev: unitProgressChannel:tryReceive(default: UnitProgressEvent());
			if { uev:kind == UnitProgressKind:NONE } then {
				drainingUnit: false;
			} else {
				if { uev:kind == UnitProgressKind:FINISHED } then {
					vm:unitRunning:emit(value: false);
				}
				local Function is ucb: onUnitProgress;
				ucb(uev);
			}
		}
	}

	## Signals all worker threads to exit cleanly.
	Function is shutdown(){
		cancelUnitRun();
		indexReqChannel:send(item: '');
		searchReqChannel:send(item: '');
		lintReqChannel:send(item: '');
		unitDiscReqChannel:send(item: '');
		unitRunReqChannel:send(item: UnitRunRequest());
	}
}
