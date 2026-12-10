#! Package spectoolkit:view
#! Background worker queues bridging [DocIndex], [LintRunner], and
#! [SpecUnitBatchRunner] onto the [BrowserView] UI thread.

Class is BrowserWorkers{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'suit', SuitApp],
		['base', 'tooling', 'lint', [LintReport, LintRunner]],
		['base', 'tooling', 'unit', [SpecUnitBatchRunner, SpecUnitSuiteWork]],
		['spectoolkit', 'model', [SearchHit, SearchResultBatch, UnitDiscoveryBatch, UnitProgressEvent, UnitProgressKind, UnitRunRequest]],
		['spectoolkit', 'index', DocIndex],
		['spectoolkit', 'coordinator', BrowserCoordinator],
		['spectoolkit', 'view', UnitWorkerListener]
	];

	>>SearchResultBatch<< is searchChannel: ();
	>>String<< is searchReqChannel: ();
	>>DocIndex<< is indexChannel: ();
	>>String<< is indexReqChannel: ();
	>>LintReport<< is lintChannel: ();
	>>String<< is lintReqChannel: ();
	>>UnitDiscoveryBatch<< is unitDiscChannel: ();
	>>String<< is unitDiscReqChannel: ();
	>>UnitProgressEvent<< is unitProgressChannel: ();
	>>UnitRunRequest<< is unitRunReqChannel: ();
	UnitWorkerListener is unitListener: ();
	Function is onUnitProgress: local Function(UnitProgressEvent is _ev){};

	## Spawns persistent background index, search, lint, and SpecUnit worker threads on [scope].
	Function is start(ThreadScope is scope, SuitApp is app, BrowserCoordinator is vm){
		local >>SuitApp<< is appQ: ();
		times 5 { (Int is _i) appQ:push(item: app); }
		local >>BrowserCoordinator<< is vmQ: ();
		vmQ:push(item: vm);
		local >>String<< is idxReq: indexReqChannel;
		local >>DocIndex<< is idxOut: indexChannel;
		local >>String<< is srchReq: searchReqChannel;
		local >>SearchResultBatch<< is srchOut: searchChannel;
		local >>String<< is lntReq: lintReqChannel;
		local >>LintReport<< is lntOut: lintChannel;
		local >>String<< is uDiscReq: unitDiscReqChannel;
		local >>UnitDiscoveryBatch<< is uDiscOut: unitDiscChannel;
		local >>UnitRunRequest<< is uRunReq: unitRunReqChannel;
		local >>UnitProgressEvent<< is uProgOut: unitProgressChannel;
		unitListener:progressChannel: uProgOut;
		unitListener:app: app;
		local >>UnitWorkerListener<< is listenerQ: ();
		listenerQ:push(item: unitListener);

		scope:spawn(task: local Function(){
			local SuitApp is wApp: appQ:pop(default: SuitApp());
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is dirToIndex: idxReq:take(default: '');
				if { dirToIndex == '' } then {
					keepGoing: false;
				} else {
					local DocIndex is bg: ();
					bg:indexDirectory(dir: dirToIndex);
					idxOut:push(item: bg);
					wApp:requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local SuitApp is wApp: appQ:pop(default: SuitApp());
			local BrowserCoordinator is wVm: vmQ:pop(default: BrowserCoordinator());
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is q: srchReq:take(default: '');
				if { q == '' } then {
					keepGoing: false;
				} else {
					local Array of SearchHit is hits: wVm:docIndex:searchHits(query: q, maxResults: 40);
					srchOut:push(item: SearchResultBatch(hasQuery: true, query: q, hits: hits));
					wApp:requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local SuitApp is wApp: appQ:pop(default: SuitApp());
			local LintRunner is runner: ();
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is dirToLint: lntReq:take(default: '');
				if { dirToLint == '' } then {
					keepGoing: false;
				} else {
					local LintReport is rep: runner:lintDirectory(dir: dirToLint);
					lntOut:push(item: rep);
					wApp:requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local SuitApp is wApp: appQ:pop(default: SuitApp());
			local SpecUnitBatchRunner is runner: ();
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local String is dirToDiscover: uDiscReq:take(default: '');
				if { dirToDiscover == '' } then {
					keepGoing: false;
				} else {
					local Array of SpecUnitSuiteWork is suites: runner:discoverDefaultDirs(root: dirToDiscover);
					uDiscOut:push(item: UnitDiscoveryBatch(dirPath: dirToDiscover, suites: suites));
					wApp:requestUiRedraw();
				}
			}
		});

		scope:spawn(task: local Function(){
			local SuitApp is wApp: appQ:pop(default: SuitApp());
			local UnitWorkerListener is wListener: listenerQ:pop(default: UnitWorkerListener());
			local SpecUnitBatchRunner is runner: ();
			local Boolean is keepGoing: true;
			while { keepGoing } {
				local UnitRunRequest is req: uRunReq:take(default: UnitRunRequest());
				if { req:rootDir == '' } then {
					keepGoing: false;
				} else {
					runner:runBatchParallel(root: req:rootDir, suites: req:suites, listener: wListener);
					uProgOut:push(item: UnitProgressEvent(kind: UnitProgressKind:FINISHED));
					wApp:requestUiRedraw();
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
		indexReqChannel:push(item: dir);
	}

	## Enqueues a background full-text search request for [query].
	Function is requestSearch(String is query){
		searchReqChannel:push(item: query);
	}

	## Enqueues a background Spec Lint request for [dir].
	Function is requestLint(String is dir){
		lintReqChannel:push(item: dir);
	}

	## Enqueues background SpecUnit suite discovery for [dir].
	Function is requestUnitDiscovery(String is dir){
		unitDiscReqChannel:push(item: dir);
	}

	## Starts a background SpecUnit execution run for [suites] under [rootDir].
	Function is requestUnitRun(String is rootDir, Array of SpecUnitSuiteWork is suites){
		unitListener:resetCancel();
		unitRunReqChannel:push(item: UnitRunRequest(rootDir: rootDir, suites: suites));
	}

	## Drains any completed background index, search, lint, or SpecUnit results into [vm].
	Function is poll(BrowserCoordinator is vm){
		local DocIndex is completed: indexChannel:pop(default: DocIndex());
		if { completed:rootDir != '' } then {
			vm:applyCompletedIndex(completed: completed);
		}
		local SearchResultBatch is sBatch: searchChannel:pop(default: SearchResultBatch());
		if { sBatch:hasQuery } then {
			vm:applySearchResults(hits: sBatch:hits, query: sBatch:query, hasQuery: true);
		}
		local LintReport is lRep: lintChannel:pop(default: LintReport());
		if { lRep:rootDir != '' } then {
			vm:applyCompletedLint(report: lRep);
		}
		local UnitDiscoveryBatch is uDisc: unitDiscChannel:pop(default: UnitDiscoveryBatch());
		if { uDisc:dirPath != '' } then {
			vm:applyUnitDiscovery(dirPath: uDisc:dirPath, suites: uDisc:suites);
		}
		local Boolean is drainingUnit: true;
		while { drainingUnit } {
			local UnitProgressEvent is uev: unitProgressChannel:pop(default: UnitProgressEvent());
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
		indexReqChannel:push(item: '');
		searchReqChannel:push(item: '');
		lintReqChannel:push(item: '');
		unitDiscReqChannel:push(item: '');
		unitRunReqChannel:push(item: UnitRunRequest());
	}
}
