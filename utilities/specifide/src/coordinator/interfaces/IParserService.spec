#! Package specifide:coordinator:interfaces
#! Outbound port for the background headless Spec parser service.

## Background parser service interface used for entry-point discovery and future IDE operations.
Interface is IParserService{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', IIdeHost],
		['specifide', 'model', ParserResult]
	];

	## Starts the parser worker loop (if asynchronous) using [host] for UI redraw wakeups.
	Function is start(IIdeHost is host);

	## Enqueues a full project runnable entry-point scan and returns its monotonic request ID.
	Function of Int is requestScanEntryPoints(String is projectDir, String is manifestPath);

	## Non-blockingly drains completed [ParserResult] snapshots on the UI thread.
	Function of Array of ParserResult is drainResults();

	## Requests clean worker shutdown and releases resources.
	Function is stop();
}

## Deterministic in-memory [IParserService] implementation for headless unit tests.
Class of IParserService is InMemoryParserService{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IParserService],
		['specifide', 'model', [EntryPointInfo, ParserRequestKind]]
	];

	Int is nextId: 1;
	Array of EntryPointInfo is seededEntries: Array();
	Array of ParserResult is pending: Array();
	Boolean is stopped: false;
	Int is scanCount: 0;

	## Seeds [entries] returned for subsequent [requestScanEntryPoints] calls.
	Function is setEntries(Array of EntryPointInfo is entries){
		seededEntries: entries;
	}

	replace Function is start(IIdeHost is _host){
		stopped: false;
	}

	replace Function of Int is requestScanEntryPoints(String is projectDir, String is _manifestPath){
		local Int is id: nextId;
		nextId: nextId + 1;
		scanCount: scanCount + 1;
		pending:add(item: ParserResult(
			requestId: id,
			kind: ParserRequestKind:SCAN_PROJECT_ENTRY_POINTS,
			projectDir: projectDir,
			entryPoints: seededEntries,
			ok: true
		));
		return id;
	}

	replace Function of Array of ParserResult is drainResults(){
		local Array of ParserResult is out: pending;
		pending: Array();
		return out;
	}

	replace Function is stop(){
		stopped: true;
	}
}
