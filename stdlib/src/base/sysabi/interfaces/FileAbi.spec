#! Package base:sysabi:interfaces
#! Platform-neutral OS ABI contract for filesystem I/O (`base:sys:File`).

Interface is FileAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Reads the entire file at [pathCstr] into a heap buffer (`Mem:free` to release),
	## writing byte length to [outLenAddr]. Returns `-1` on I/O error, `-2` on OOM.
	Function of Int is fileRead(Int is pathCstr, Int is outLenAddr);

	## Writes (or appends when [append] != 0) [len] bytes at [dataAddr] to [pathCstr].
	## Returns bytes written or `-1` on error.
	Function of Int is fileWrite(Int is pathCstr, Int is dataAddr, Int is len, Int is append);

	## Returns `true` when [pathCstr] exists.
	Function of Boolean is fileExists(Int is pathCstr);

	## Deletes [pathCstr], returning `true` on success.
	Function of Boolean is fileRemove(Int is pathCstr);

	## Renames [srcCstr] to [dstCstr], returning `true` on success.
	Function of Boolean is fileRename(Int is srcCstr, Int is dstCstr);

	## Creates a unique temporary file matching [tplCstr], returning a heap NUL-terminated path (`Mem:free`) or `0`.
	Function of Int is fileTemp(Int is tplCstr);

	## Returns a C-string pointer describing the current thread's last OS error, or `0`.
	Function of Int is lastErrorCstr();

	## Opens [pathCstr] with stdio mode [modeCstr], returning an opaque handle or `0`.
	Function of Int is rawOpen(Int is pathCstr, Int is modeCstr);

	## Reads up to [maxBytes] from [handle] into [dstAddr], returning bytes read or `-1` on error.
	Function of Int is rawReadChunk(Int is handle, Int is dstAddr, Int is maxBytes);

	## Writes [len] bytes from [srcAddr] to [handle], returning bytes written or `-1` on error.
	Function of Int is rawWriteChunk(Int is handle, Int is srcAddr, Int is len);

	## Seeks [handle] to [offset] relative to [whence] (`0`=SET, `1`=CUR, `2`=END). Returns `0` or `-1`.
	Function of Int is rawSeek(Int is handle, Int is offset, Int is whence);

	## Returns the current byte offset of [handle], or `-1` on error.
	Function of Int is rawTell(Int is handle);

	## Flushes buffered writes on [handle]. Returns `0` or `-1`.
	Function of Int is rawFlush(Int is handle);

	## Closes [handle]. Returns `0` or `-1`.
	Function of Int is rawClose(Int is handle);
}
