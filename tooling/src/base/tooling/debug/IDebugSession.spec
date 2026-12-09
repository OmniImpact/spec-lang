#! Package base:tooling:debug
#! CIMV interface contract for an IDE or UI frontend driving an asynchronous DAP debug session.

Interface is IDebugSession{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'tooling', 'debug', [DapInstruction, DapMemoryBlock, DapVariable, DebugSessionState]]
	];

	## Returns the reactive emitter bundle reflecting live session state.
	Function of DebugSessionState is state();

	## Starts the adapter, launches [program] with [args], applies breakpoints, and waits for stop asynchronously.
	Function of Boolean is launch(String is program, Array of String is args, String is cwd: '', Boolean is stopAtEntry: false, String is gdbPath: '');

	## Sets source line breakpoints in [file] with optional [condition].
	Function of Array of Int is setBreakpoints(String is file, Array of Int is lines, String is condition: '');

	## Sets function/symbol breakpoints with optional [condition].
	Function of Array of String is setFunctionBreakpoints(Array of String is names, String is condition: '');

	## Resumes target execution asynchronously on the background worker.
	Function is continueExec();

	## Interrupts a running target asynchronously.
	Function is pause();

	## Steps over one source line asynchronously.
	Function is stepOver();

	## Steps into a call asynchronously.
	Function is stepIn();

	## Steps out of the current function asynchronously.
	Function is stepOut();

	## Selects stack frame [index] and refreshes `state():locals`.
	Function is selectFrame(Int is index);

	## Switches active thread to [threadId] and refreshes `state():frames` and `state():locals`.
	Function is selectThread(Int is threadId);

	## Expands child fields of a structured variable in the currently selected frame.
	Function of Array of DapVariable is expandVariable(Int is variablesReference, String is parentExpr: '');

	## Reads raw target memory at [memoryReference].
	Function of DapMemoryBlock is readMemory(String is memoryReference, Int is count: 64, Int is offset: 0);

	## Disassembles [instructionCount] instructions at [memoryReference].
	Function of Array of DapInstruction is disassemble(String is memoryReference, Int is instructionCount: 16, Int is instructionOffset: 0);

	## Evaluates [expr] in the currently selected frame.
	Function of String is evaluate(String is expr);

	## Non-blocking poll for stop/exit events (bind to a GUI/TUI `onTick` loop); returns `true` when state changed.
	Function of Boolean is poll();

	## Blocks up to [timeoutMs] waiting for the next stop/exit event and updates [state].
	Function of Boolean is waitForStop(Int is timeoutMs: 8000);

	## Terminates the debuggee and closes the adapter cleanly.
	Function is close();
}
