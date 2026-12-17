#! Package cleodbg:coordinator:interfaces
#! Outbound port interface abstracting DAP client operations for [CleoDbgCoordinator].

## Port contract for Debug Adapter Protocol operations used by [CleoDbgCoordinator].
Interface is IDapClient{
	replace [String] is namespace: ['cleodbg', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [DapFrame, DapStopEvent, DapVariable]]
	];

	## Starts the DAP adapter process, optionally overriding the adapter binary with [gdbPath].
	Function of Boolean is start(String is gdbPath);

	## Performs the DAP `initialize` handshake.
	Function of Boolean is initialize();

	## Queues a DAP `launch` request for [program] with [args] and optional [stopAtEntry].
	Function of Boolean is launch(String is program, Array of String is args, Boolean is stopAtEntry);

	## Sets line breakpoints in [file] at [lines], returning verified line numbers.
	Function of Array of Int is setBreakpoints(String is file, Array of Int is lines);

	## Sets function breakpoints by [names], returning verified function names.
	Function of Array of String is setFunctionBreakpoints(Array of String is names);

	## Sends `configurationDone` to begin execution of the launched target.
	Function of Boolean is configurationDone();

	## Waits up to [timeoutMs] milliseconds for the next stop or exit event.
	Function of DapStopEvent is waitForStop(Int is timeoutMs);

	## Retrieves stack frames for [threadId].
	Function of Array of DapFrame is stackTrace(Int is threadId);

	## Retrieves local variables for [frameId].
	Function of Array of DapVariable is locals(Int is frameId);

	## Evaluates [expr] in the context of [frameId].
	Function of String is evaluate(String is expr, Int is frameId);

	## Resumes execution of [threadId].
	Function of Boolean is continueExec(Int is threadId);

	## Steps over the next statement in [threadId].
	Function of Boolean is next(Int is threadId);

	## Steps into the next call in [threadId].
	Function of Boolean is stepIn(Int is threadId);

	## Steps out of the current frame in [threadId].
	Function of Boolean is stepOut(Int is threadId);

	## Returns the most recent DAP adapter error message.
	Function of String is lastError();

	## Returns accumulated stdout/stderr output from the debugged target.
	Function of String is lastOutput();

	## Closes the DAP session and underlying adapter process.
	Function is close();
}
