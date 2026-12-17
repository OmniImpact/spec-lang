#! Package cleodbg:coordinator:interfaces
#! Interface contract driving [CleoDbgView] with formatted session, backtrace, locals, and output lines.

## Cohesive CIMV interface exposing debugger snapshot queries and command execution to [CleoDbgView].
Interface is ICleoDbgCoordinator{
	replace [String] is namespace: ['cleodbg', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', StringListEmitter],
		['base', 'struct', Array]
	];

	## Returns the formatted session title displayed in the outer Cleo frame.
	##
	## @return: Header string including the target binary path.
	Function of String is sessionTitle();

	## Returns a one-line summary of the current stop or exit status.
	##
	## @return: Status banner text.
	Function of String is statusSummary();

	## Returns formatted backtrace lines (or a placeholder when no frames are available).
	##
	## @return: Array of backtrace display lines.
	Function of Array of String is backtraceLines();

	## Returns formatted local variable lines for the selected stack frame.
	##
	## @return: Array of local variable display lines.
	Function of Array of String is localLines();

	## Returns captured target stdout/stderr lines (or a placeholder when empty).
	##
	## @return: Array of program output lines.
	Function of Array of String is outputLines();

	## Returns a reactive [StringListEmitter] of formatted backtrace lines.
	##
	## @return: Backtrace line emitter.
	Function of StringListEmitter is backtraceEmitter();

	## Returns a reactive [StringListEmitter] of formatted local variable lines.
	##
	## @return: Locals line emitter.
	Function of StringListEmitter is localEmitter();

	## Returns a reactive [StringListEmitter] of captured program output lines.
	##
	## @return: Output line emitter.
	Function of StringListEmitter is outputEmitter();

	## Returns the debugger command to execute when interactive input reaches EOF.
	##
	## @return: Default EOF command string.
	Function of String is eofCommand();

	## Returns the text result produced by the most recent [runCommand] invocation.
	##
	## @return: Command output string, or empty when no output was produced.
	Function of String is lastCommandResult();

	## Returns `true` once the debugged target has exited, timed out, or quit.
	##
	## @return: Session completion state.
	Function of Boolean is isFinished();

	## Executes one interactive debugger command (`c`, `n`, `s`, `o`, `frame <n>`, `p <expr>`, `q`).
	##
	## @param rawCmd: Raw command line entered by the user.
	Function is runCommand(String is rawCmd);
}
