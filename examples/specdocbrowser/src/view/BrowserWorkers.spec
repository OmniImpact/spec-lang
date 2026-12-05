#! Package specdocbrowser:view
#! Background indexing and search worker channels for [BrowserView].

Class is BrowserWorkers{
	replace [String] is namespace: ['specdocbrowser', 'view'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [ThreadScope, Channel, ReadOnly]],
		['base', 'struct', Array],
		['base', 'suit', SuitApp],
		['specdocbrowser', 'model', [SearchHit, SearchResultBatch]],
		['specdocbrowser', 'index', DocIndex],
		['specdocbrowser', 'viewmodel', BrowserViewModel]
	];

	Channel of SearchResultBatch is searchChannel: Channel:bounded(capacity: 4);
	Channel of String is searchReqChannel: Channel:bounded(capacity: 4);
	Channel of DocIndex is indexChannel: Channel:bounded(capacity: 4);
	Channel of String is indexReqChannel: Channel:bounded(capacity: 4);

	## Spawns persistent background index and search worker threads on [scope].
	Function is start(ThreadScope is scope, SuitApp is app, BrowserViewModel is vm){
		local ReadOnly of SuitApp is roApp: ReadOnly(value: app);
		local ReadOnly of BrowserViewModel is roVm: ReadOnly(value: vm);
		local Channel of String is idxReq: indexReqChannel;
		local Channel of DocIndex is idxOut: indexChannel;
		local Channel of String is srchReq: searchReqChannel;
		local Channel of SearchResultBatch is srchOut: searchChannel;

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
	}

	## Enqueues a background directory indexing request for [dir].
	Function is requestIndex(String is dir){
		indexReqChannel:send(item: dir);
	}

	## Enqueues a background full-text search request for [query].
	Function is requestSearch(String is query){
		searchReqChannel:send(item: query);
	}

	## Drains any completed background index or search results into [vm].
	Function is poll(BrowserViewModel is vm){
		local DocIndex is completed: indexChannel:tryReceive(default: DocIndex());
		if({ completed:rootDir != '' }, {
			vm:applyCompletedIndex(completed: completed);
		});
		local SearchResultBatch is sBatch: searchChannel:tryReceive(default: SearchResultBatch());
		if({ sBatch:hasQuery }, {
			vm:applySearchResults(hits: sBatch:hits, query: sBatch:query, hasQuery: true);
		});
	}

	## Signals both worker threads to exit cleanly.
	Function is shutdown(){
		indexReqChannel:send(item: '');
		searchReqChannel:send(item: '');
	}
}
