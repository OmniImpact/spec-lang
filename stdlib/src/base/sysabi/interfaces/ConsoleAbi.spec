#! Package base:sysabi:interfaces
#! Platform-neutral OS ABI contract for console I/O and terminal metrics (`base:sys:{Output,Stderr,Input,Ansi}`).

Interface is ConsoleAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Writes [len] bytes at [dataAddr] to stdout and flushes.
	Function is print(Int is dataAddr, Int is len);

	## Writes [len] bytes at [dataAddr] followed by a newline to stdout.
	Function is printLine(Int is dataAddr, Int is len);

	## Writes [len] bytes at [dataAddr] followed by a newline to stderr.
	Function is errorLine(Int is dataAddr, Int is len);

	## Reads one line from stdin into a heap-allocated NUL-terminated buffer (`Mem:free` to release),
	## writing the byte length to [outLenAddr]. Returns `0` on EOF.
	Function of Int is readLine(Int is outLenAddr);

	## Reads up to [count] raw bytes from stdin into [dstAddr].
	Function of Int is readBytes(Int is dstAddr, Int is count);

	## Switches stdin/stdout to binary mode (no-op on POSIX).
	Function is setBinaryMode();

	## Enables or disables raw terminal input mode on stdin.
	Function is setRawMode(Boolean is enabled);

	## Polls stdin for a single byte up to [timeoutMs] ms (`-1` on timeout/EOF).
	Function of Int is pollByte(Int is timeoutMs);

	## Returns terminal width in columns (fallback `78`).
	Function of Int is termWidth();

	## Returns terminal height in rows (fallback `24`).
	Function of Int is termHeight();

	## Returns `true` when stdout is an interactive TTY.
	Function of Boolean is isTty();

	## Enables virtual terminal escape processing (or checks TTY on POSIX).
	Function of Boolean is enableVt();
}
