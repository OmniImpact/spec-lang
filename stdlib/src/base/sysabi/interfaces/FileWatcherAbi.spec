#! Package base:sysabi:interfaces
#! Platform-neutral OS ABI contract for filesystem change notifications (`base:sys:FileWatcher`).

Interface is FileWatcherAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Opens a native filesystem watcher handle, writing backend code (`0`=LINUX, `1`=OSX, `2`=WINDOWS, `3`=FALLBACK)
	## to [outBackendAddr]. Returns an opaque handle or `0` if unavailable.
	Function of Int is open(Int is outBackendAddr);

	## Registers directory [dirCstr] on watcher [watchHandle], returning `true` on success.
	Function of Boolean is addDir(Int is watchHandle, Int is dirCstr);

	## Polls [watchHandle] for up to [timeoutMs] ms. Writes event kind (`0`=CREATED, `1`=MODIFIED, `2`=DELETED, `3`=RENAMED)
	## to [outKindAddr] and NUL-terminated path to [outPathBuf] (capacity [pathCap]). Returns `1`, `0`, or `-1`.
	Function of Int is poll(Int is watchHandle, Int is timeoutMs, Int is outKindAddr, Int is outPathBuf, Int is pathCap);

	## Closes [watchHandle] and releases all associated OS resources.
	Function is close(Int is watchHandle);
}
