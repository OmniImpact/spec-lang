#! Package base:sysabi:interfaces
#! Platform-neutral OS ABI contract for local cross-process IPC (`base:sys:IpcChannel`).

Interface is IpcAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Creates and listens on a local IPC endpoint [nameCstr] (`AF_UNIX` path on POSIX, named pipe on Windows).
	## Returns a non-negative handle (or non-zero Win32 HANDLE), or `-1` on error.
	Function of Int is listen(Int is nameCstr);

	## Waits up to [timeoutMs] and accepts one client connection on server [handle].
	## Returns a client handle, `0` on timeout, or `-1` on error.
	Function of Int is accept(Int is handle, Int is timeoutMs);

	## Connects to an existing local IPC endpoint [nameCstr], waiting up to [timeoutMs].
	## Returns a client handle, or `-1` on error/timeout.
	Function of Int is connect(Int is nameCstr, Int is timeoutMs);

	## Sends up to [len] bytes from [dataAddr] over [handle]. Returns bytes sent or `-1`.
	Function of Int is send(Int is handle, Int is dataAddr, Int is len);

	## Receives up to [maxBytes] into [dstAddr] from [handle], waiting up to [timeoutMs].
	## Returns bytes read, `0` on clean EOF, `-2` on timeout, or `-1` on error.
	Function of Int is recv(Int is handle, Int is dstAddr, Int is maxBytes, Int is timeoutMs);

	## Closes [handle]. When [isServer] is `true` and [nameCstr] is non-null, unlinks the POSIX socket file.
	Function of Int is close(Int is handle, Boolean is isServer, Int is nameCstr);
}
