#! Package base:sysabi:interfaces
#! Cross-platform OS disk/partition usage and block-device I/O ABI contract.

Interface is DiskAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Returns capability bitmask on this OS: `1`=PARTITIONS, `2`=IO.
	Function of Int is supportedCapabilities();

	## Writes mounted partitions into [outBuf] (capacity [outCap]) as newline-separated
	## `<device>\t<mount>\t<fsType>\t<totalBytes>\t<usedBytes>\t<availBytes>` UTF-8 lines,
	## NUL-terminated. Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is listPartitions(Int is outBuf, Int is outCap);

	## Writes block-device I/O counters into [outBuf] (capacity [outCap]) as newline-separated
	## `<device>\t<reads>\t<writes>\t<readBytes>\t<writeBytes>\t<ioMs>` UTF-8 lines,
	## NUL-terminated. Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is listDiskIo(Int is outBuf, Int is outCap);
}
