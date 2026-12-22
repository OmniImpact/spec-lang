#! Package base:sysabi:interfaces
#! Platform-neutral OS ABI contract for directory traversal, stat metadata, and executable path queries (`base:sys:Dir`).

Interface is DirAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Opens a directory stream for [pathCstr], returning an opaque handle or `0`.
	Function of Int is dirOpen(Int is pathCstr);

	## Advances [handle] and returns the next entry name C-string (skipping `.` and `..`), or `0` at end.
	Function of Int is dirNext(Int is handle);

	## Closes directory stream [handle].
	Function is dirClose(Int is handle);

	## Returns a C-string pointer describing the current thread's last OS error.
	Function of Int is lastErrorCstr();

	## Writes the running executable's directory into [bufAddr] (up to [bufSize] bytes) and returns its length.
	Function of Int is exeDir(Int is bufAddr, Int is bufSize);

	## Writes the running executable's full path into [bufAddr] (up to [bufSize] bytes) and returns its length.
	Function of Int is exePath(Int is bufAddr, Int is bufSize);

	## Returns the byte size of [pathCstr], or `-1` on error.
	Function of Int is fileSize(Int is pathCstr);

	## Creates directory [pathCstr] with mode `0755`, returning `true` on success.
	Function of Boolean is makeDir(Int is pathCstr);

	## Removes empty directory [pathCstr], returning `true` on success.
	Function of Boolean is removeDir(Int is pathCstr);

	## Populates 8 `i64` slots at [outBufAddr]: exists, isDir, size, mtimeNs, btimeNs, uid, gid, mode.
	Function of Boolean is fileStat(Int is pathCstr, Int is outBufAddr);

	## Resolves [uid] to a username in [outBufAddr] (up to [cap] bytes), returning byte length.
	Function of Int is uidName(Int is uid, Int is outBufAddr, Int is cap);

	## Resolves [gid] to a group name in [outBufAddr] (up to [cap] bytes), returning byte length.
	Function of Int is gidName(Int is gid, Int is outBufAddr, Int is cap);
}
