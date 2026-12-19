#! Package specifide:coordinator:interfaces
#! No-op [IDebugSessionPort] implementation for tests and default coordinator wiring.

## No-op [IDebugSessionPort] returning empty snapshots.
Class of IDebugSessionPort is NoOpDebugSessionPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['specifide', 'coordinator', 'interfaces', IDebugSessionPort],
		['specifide', 'model', DebugSnapshot]
	];

	replace Function of Boolean is startSession(
		String is _program,
		Array of String is _args,
		String is _cwd,
		Map of Array of Int is _breakpoints,
		Boolean is stopAtEntry: false
	){ return false; }

	replace Function is syncBreakpoints(Map of Array of Int is _breakpoints){}
	replace Function is syncWatches(Array of String is _watches){}
	replace Function is continueExec(){}
	replace Function is stepOver(){}
	replace Function is stepIn(){}
	replace Function is stepOut(){}
	replace Function is selectFrame(Int is _index){}
	replace Function is expandVariable(Int is _variablesReference, String is _parentExpr){}
	replace Function is evaluateExpr(String is _expr){}
	replace Function is stop(){}
	replace Function of Boolean is isActive(){ return false; }
	replace Function of Array of DebugSnapshot is drainSnapshots(){ return Array(); }
}
