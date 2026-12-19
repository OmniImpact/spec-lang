#! Package specifide:model
#! Response envelope emitted from the background parser service worker to the UI thread.

## Completed result snapshot drained non-blockingly on the UI thread.
Class is ParserResult{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', [EntryPointInfo, ParserRequestKind]]
	];

	Int is requestId: 0;
	ParserRequestKind is kind: ParserRequestKind:SCAN_PROJECT_ENTRY_POINTS;
	String is projectDir: '';
	Array of EntryPointInfo is entryPoints: Array();
	Boolean is ok: false;
	String is errorMessage: '';
}
