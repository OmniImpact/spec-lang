#! Package spectoolkit:view
#! Background indexing and search worker channels for [BrowserView].

Class is BrowserWorkers{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [ThreadScope, Channel, ReadOnly]],
		['base', 'struct', Array],
		['base', 'suit', SuitApp],
		['speclint', [LintReport, LintRunner]],
		['spectoolkit', 'model', [SearchHit, SearchResultBatch]],
		['spectoolkit', 'index', DocIndex],
		['spectoolkit', 'viewmodel', BrowserViewModel]
	];

	Channel of SearchResultBatch is searchChannel: Channel:bounded(capacity: 4);
	Channel of String is searchReqChannel: Channel:bounded(capacity: 4);
	Channel of DocIndex is indexChannel: Channel:bounded(capacity: 4);
	Channel of String is indexReqChannel: Channel:bounded(capacity: 4);
	Channel of LintReport is lintChannel: Channel:bounded(capacity: 4);
	Channel of String is lintReqChannel: Channel:bounded(capacity: 4);

	## Spawns persistent background index, search, and lint worker threads on [scope].
	Function is start(ThreadScope is scope, SuitApp is app, BrowserViewModel is vm){
		local ReadOnly of SuitApp is roApp: ReadOnly(value: app);
		local ReadOnly of BrowserViewModel is roVm: ReadOnly(value: vm);
		local Channel of String is idxReq: indexReqChannel;
		local Channel of DocIndex is idxOut: indexChannel;
		local Channel of String is srchReq: searchReqChannel;
		local Channel of SearchResultBatch is srchOut: searchChannel;
		local Channel of String is lntReq: lintReqChannel;
		local Channel of LintReport is lntOut: lintChannel;

		scope:spawn(task: local Function(){
			local Boolean is keepGoing: true;
			while({ keepGoing }, {
				local String is dirToIndex: idxReq:receive(default: '');
				if({ dirToIndex == '' }, {
					keepGoing: false;
				}, {
					local DocIndex is bg: DocIndex();
					bg:indexDirectory(dir: dirToIndex);
					idxOut:send(item: bg);
					roApp:get():requestUiRedraw();
				});
			});
		});

		scope:spawn(task: local Function(){
			local Boolean is keepGoing: true;
			while({ keepGoing }, {
				local String is q: srchReq:receive(default: '');
				if({ q == '' }, {
					keepGoing: false;
				}, {
					local Array of SearchHit is hits: roVm:get():docIndex:searchHits(query: q, maxResults: 40);
					srchOut:send(item: SearchResultBatch(hasQuery: true, query: q, hits: hits));
					roApp:get():requestUiRedraw();
				});
			});
		});

		scope:spawn(task: local Function(){
			local LintRunner is runner: LintRunner();
			local Boolean is keepGoing: true;
			while({ keepGoing }, {
				local String is dirToLint: lntReq:receive(default: '');
				if({ dirToLint == '' }, {
					keepGoing: false;
				}, {
					local LintReport is rep: runner:lintDirectory(dir: dirToLint);
					lntOut:send(item: rep);
					roApp:get():requestUiRedraw();
				});
			});
		});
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

	## Drains any completed background index, search, or lint results into [vm].
	Function is poll(BrowserViewModel is vm){
		local DocIndex is completed: indexChannel:tryReceive(default: DocIndex());
		if({ completed:rootDir != '' }, {
			vm:applyCompletedIndex(completed: completed);
		});
		local SearchResultBatch is sBatch: searchChannel:tryReceive(default: SearchResultBatch());
		if({ sBatch:hasQuery }, {
			vm:applySearchResults(hits: sBatch:hits, query: sBatch:query, hasQuery: true);
		});
		local LintReport is lRep: lintChannel:tryReceive(default: LintReport());
		if({ lRep:rootDir != '' }, {
			vm:applyCompletedLint(report: lRep);
		});
	}

	## Signals all worker threads to exit cleanly.
	Function is shutdown(){
		indexReqChannel:send(item: '');
		searchReqChannel:send(item: '');
		lintReqChannel:send(item: '');
	}
}
