#! Package base:sysinternal
#! Low-level bidirectional process pipe (stdin/stdout/stderr) C PAL bindings.

Class is ProcessPipe{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Spawns [cmd_cstr] with [argv_addr]/[nargs] in [cwd_cstr] connected via stdin/stdout/stderr pipes.
	## Bound to `spec_pal_pipe_spawn`.
	Function of Int is pal_pipe_spawn(Int is cmd_cstr, Int is argv_addr, Int is nargs, Int is cwd_cstr);

	## Non-blocking read of up to [max_len] bytes from child stdout into [buf_addr].
	## Returns `> 0` bytes read, `0` when no data ready, `-1` on EOF/error.
	## Bound to `spec_pal_pipe_read`.
	Function of Int is pal_pipe_read(Int is handle, Int is buf_addr, Int is max_len);

	## Non-blocking read of up to [max_len] bytes from child stderr into [buf_addr].
	## Bound to `spec_pal_pipe_read_err`.
	Function of Int is pal_pipe_read_err(Int is handle, Int is buf_addr, Int is max_len);

	## Writes [len] bytes from [buf_addr] to child stdin.
	## Bound to `spec_pal_pipe_write`.
	Function of Int is pal_pipe_write(Int is handle, Int is buf_addr, Int is len);

	## Returns `1` while the child process is running, `0` once exited.
	## Bound to `spec_pal_pipe_is_alive`.
	Function of Int is pal_pipe_is_alive(Int is handle);

	## Returns the child process ID (PID), or `0` if unavailable.
	## Bound to `spec_pal_pipe_pid`.
	Function of Int is pal_pipe_pid(Int is handle);

	## Returns the reaped child exit code, or `-1` if still running or unavailable.
	## Bound to `spec_pal_pipe_exit_code`.
	Function of Int is pal_pipe_exit_code(Int is handle);

	## Closes all pipe fds and terminates/reaps the child process.
	## Bound to `spec_pal_pipe_close`.
	Function is pal_pipe_close(Int is handle);
}
