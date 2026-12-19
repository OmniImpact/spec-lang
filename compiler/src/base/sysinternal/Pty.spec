#! Package base:sysinternal
#! Low-level PTY (pseudo-terminal) C PAL bindings.

Class is Pty{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Spawns [cmd_cstr] inside a new pseudo-terminal sized [cols]x[rows].
	## Bound to `spec_pal_pty_spawn`.
	Function of Int is pal_pty_spawn(Int is cmd_cstr, Int is argv_addr, Int is nargs, Int is cwd_cstr, Int is cols, Int is rows);

	## Non-blocking read of up to [max_len] bytes into [buf_addr].
	## Returns `> 0` bytes read, `0` when no data ready, `-1` on EOF/error.
	## Bound to `spec_pal_pty_read`.
	Function of Int is pal_pty_read(Int is handle, Int is buf_addr, Int is max_len);

	## Writes [len] bytes from [buf_addr] to the PTY master.
	## Bound to `spec_pal_pty_write`.
	Function of Int is pal_pty_write(Int is handle, Int is buf_addr, Int is len);

	## Updates the PTY window size to [cols]x[rows].
	## Bound to `spec_pal_pty_resize`.
	Function of Int is pal_pty_resize(Int is handle, Int is cols, Int is rows);

	## Returns `1` while the child process is still running, `0` once exited.
	## Bound to `spec_pal_pty_is_alive`.
	Function of Int is pal_pty_is_alive(Int is handle);

	## Returns the child process ID (PID), or `0` if unavailable.
	## Bound to `spec_pal_pty_pid`.
	Function of Int is pal_pty_pid(Int is handle);

	## Returns the reaped child exit code, or `-1` if still running or unavailable.
	## Bound to `spec_pal_pty_exit_code`.
	Function of Int is pal_pty_exit_code(Int is handle);

	## Closes the PTY master fd and terminates/reaps the child process.
	## Bound to `spec_pal_pty_close`.
	Function is pal_pty_close(Int is handle);
}
