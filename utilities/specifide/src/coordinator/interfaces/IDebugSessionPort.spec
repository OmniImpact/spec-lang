#! Package specifide:coordinator:interfaces
#! Outbound port isolating the background DAP debugger worker from [DebugCoordinator].

## Port driving an asynchronous native DAP debugging session (`gdb -i dap` / `lldb-dap`).
Interface is IDebugSessionPort{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['specifide', 'model', DebugSnapshot]
	];

	## Starts a DAP debugging session for [program] with [args], [cwd], and initial [breakpoints].
	Function of Boolean is startSession(
		String is program,
		Array of String is args,
		String is cwd,
		Map of Array of Int is breakpoints,
		Boolean is stopAtEntry: false
	);

	## Synchronizes all source line breakpoints to the active DAP session.
	Function is syncBreakpoints(Map of Array of Int is breakpoints);

	## Synchronizes persistent watch expressions re-evaluated on every stop.
	Function is syncWatches(Array of String is watches);

	## Resumes execution of the paused target.
	Function is continueExec();

	## Steps over the current source line.
	Function is stepOver();

	## Steps into the call on the current source line.
	Function is stepIn();

	## Steps out of the current stack frame.
	Function is stepOut();

	## Selects stack frame [index] and refreshes its local variables.
	Function is selectFrame(Int is index);

	## Expands child fields for DAP variable handle [variablesReference] with [parentExpr].
	Function is expandVariable(Int is variablesReference, String is parentExpr);

	## Evaluates [expr] in the context of the currently selected frame.
	Function is evaluateExpr(String is expr);

	## Terminates the active debugging session.
	Function is stop();

	## Returns `true` when a debug session is active.
	Function of Boolean is isActive();

	## Drains queued [DebugSnapshot] updates produced on the background worker thread.
	Function of Array of DebugSnapshot is drainSnapshots();
}
