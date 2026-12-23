#! Package base:sysabi:interfaces
#! Cross-platform OS pseudo-terminal (PTY) ABI contract implemented by
#! per-OS `base:sysabi:{linux,macos,windows}` providers.

Interface is PtyAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Spawns [cmdCstr] with [nargs] args at [argvAddr] in [cwdCstr] with size [cols]x[rows].
	Function of Int is spawn(Int is cmdCstr, Int is argvAddr, Int is nargs, Int is cwdCstr, Int is cols, Int is rows);

	## Non-blocking read of up to [maxLen] bytes from the PTY master into [bufAddr].
	Function of Int is read(Int is handle, Int is bufAddr, Int is maxLen);

	## Writes [len] bytes from [bufAddr] to the PTY master, returning bytes written or `-1`.
	Function of Int is write(Int is handle, Int is bufAddr, Int is len);

	## Resizes the PTY window to [cols]x[rows], returning `0` on success or `-1`.
	Function of Int is resize(Int is handle, Int is cols, Int is rows);

	## Returns `1` while the PTY child process is still running, `0` otherwise.
	Function of Int is isAlive(Int is handle);

	## Returns the PTY child OS PID, or `0` if unavailable.
	Function of Int is pid(Int is handle);

	## Returns the PTY child exit code once exited, or `-1` while still running.
	Function of Int is exitCode(Int is handle);

	## Closes the PTY master handle and signals/reaps the child process.
	Function is close(Int is handle);
}
