#! Package specifide:model
#! Snapshot event passed from the background DAP worker thread to [DebugCoordinator].

## Immutable snapshot describing a debugger stop, exit, verified breakpoints, expanded fields, or eval result.
Class is DebugSnapshot{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'tooling', 'debug', [DapFrame, DapVariable]]
	];

	String is eventType: '';
	Boolean is ok: false;
	Boolean is stopped: false;
	Boolean is exited: false;
	String is reason: '';
	String is description: '';
	String is error: '';
	Int is threadId: 0;
	Int is exitCode: 0;
	Int is selectedFrameIdx: 0;
	String is activeFile: '';
	Int is activeLine: 0;
	String is outputText: '';
	String is evalResult: '';
	Int is expandedRef: 0;
	Array of DapFrame is frames: Array();
	Array of DapVariable is locals: Array();
	Array of DapVariable is expandedVars: Array();
	Array of String is watchResults: Array();
	Map of Array of Int is verifiedBreakpoints: Map();
}
