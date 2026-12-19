#! Package specifide:coordinator:interfaces
#! Narrow coordinator interface driving the dockable `Debug` tool tab.

## Feature coordinator interface for interactive DAP debugging, breakpoints, stack frames, variables, and watches.
Interface is IDebugCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]],
		['base', 'struct', Array]
	];

	## Emits `true` while a debug session is active.
	Function of BoolEmitter is running();

	## Emits `true` while execution is paused at a breakpoint, step, or entry.
	Function of BoolEmitter is paused();

	## Emits the current debug session status text.
	Function of TextEmitter is statusText();

	## Emits the active short `file:line` location summary.
	Function of TextEmitter is locationText();

	## Emits table rows for the call stack (`['#', 'Function', 'Location']`).
	Function of ListEmitter of Array of String is stackRows();

	## Emits the selected call-stack frame index.
	Function of IntEmitter is activeFrameIndex();

	## Emits table rows for active variables (`['Name', 'Type', 'Value']`) including expanded object fields.
	Function of ListEmitter of Array of String is varRows();

	## Emits table rows for breakpoints (`['Status', 'Location']`).
	Function of ListEmitter of Array of String is bpRows();

	## Emits `true` when at least one breakpoint is set.
	Function of BoolEmitter is hasBreakpoints();

	## Emits table rows for persistent watches (`['Expression', 'Value']`).
	Function of ListEmitter of Array of String is watchRows();

	## Emits captured target stdout/stderr console output.
	Function of TextEmitter is consoleText();

	## Emits noisy GDB/DAP adapter status lines separated from target output.
	Function of TextEmitter is adapterLogText();

	## Emits the current watch/evaluate expression input text.
	Function of TextEmitter is evalExprText();

	## Emits the result of the last evaluated expression.
	Function of TextEmitter is evalResultText();

	## Resumes target execution.
	Function is continueExec();

	## Steps over the current line.
	Function is stepOver();

	## Steps into the call on the current line.
	Function is stepIn();

	## Steps out of the current frame.
	Function is stepOut();

	## Terminates the active debug session.
	Function is stopSession();

	## Clears captured debug output and adapter log.
	Function is clearOutput();

	## Selects stack frame [index], refreshing locals and jumping the editor to its source location.
	Function is selectFrameAt(Int is index);

	## Expands or collapses object fields when variable row [index] is double-clicked.
	Function is toggleVariableAt(Int is index);

	## Jumps the editor to the source location for breakpoint row [index].
	Function is selectBreakpointAt(Int is index);

	## Tracks the currently selected breakpoint row [index] for removal.
	Function is markSelectedBreakpoint(Int is index);

	## Removes the currently selected breakpoint row.
	Function is removeSelectedBreakpoint();

	## Removes all breakpoints.
	Function is clearBreakpoints();

	## Updates the pending evaluate/watch expression text.
	Function is setEvalExpr(String is expr);

	## Evaluates the current expression against the selected stack frame.
	Function is evaluateExpr();

	## Adds the current expression to the persistent Watches list.
	Function is addWatchFromInput();

	## Tracks the currently selected watch row [index] for removal.
	Function is markSelectedWatch(Int is index);

	## Removes the currently selected watch row.
	Function is removeSelectedWatch();
}
