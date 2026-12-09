#! Package cleodbg:coordinator:interfaces
#! Interface contract driving [CleoDbgView] with formatted session, backtrace, locals, and output lines.

Interface is ICleoDbgCoordinator{
	replace [String] is namespace: ['cleodbg', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Session header and formatted snapshot lines.
	Function of String is sessionTitle();
	Function of String is statusSummary();
	Function of Array of String is backtraceLines();
	Function of Array of String is localLines();
	Function of Array of String is outputLines();
	Function of String is lastCommandResult();
	Function of Boolean is isFinished();

	## Executes one interactive debugger command (`n`, `s`, `o`, `c`, `frame <n>`, `p <expr>`, `q`).
	Function is runCommand(String is rawCmd);
}
