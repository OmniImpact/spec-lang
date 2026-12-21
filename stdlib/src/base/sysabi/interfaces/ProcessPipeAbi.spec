#! Package base:sysabi:interfaces
#! Cross-platform OS bidirectional process-pipe ABI contract implemented by
#! per-OS `base:sysabi:{linux,macos,windows}` providers.

Interface is ProcessPipeAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Spawns [cmdCstr] with [nargs] args at [argvAddr] in [cwdCstr], returning an opaque handle or `0`.
	Function of Int is spawn(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is cwdCstr);

	## Non-blocking read of up to [maxLen] bytes from child stdout into [bufAddr].
	Function of Int is read(Int is handle, Int is bufAddr, Int is maxLen);

	## Non-blocking read of up to [maxLen] bytes from child stderr into [bufAddr].
	Function of Int is readErr(Int is handle, Int is bufAddr, Int is maxLen);

	## Writes [len] bytes from [bufAddr] to child stdin, returning bytes written or `-1`.
	Function of Int is write(Int is handle, Int is bufAddr, Int is len);

	## Returns `1` while the child process is still running, `0` otherwise.
	Function of Int is isAlive(Int is handle);

	## Returns the child process OS PID, or `0` if unavailable.
	Function of Int is pid(Int is handle);

	## Returns the child exit code once exited, or `-1` while still running.
	Function of Int is exitCode(Int is handle);

	## Closes pipe descriptors and terminates/reaps the child process.
	Function is close(Int is handle);
}
