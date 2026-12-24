#! Package base:sysabi:interfaces
#! Cross-platform OS system memory and GPU telemetry ABI contract.

Interface is SystemStatsAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Returns capability bitmask on this OS: `1`=MEMORY, `2`=GPU_USAGE, `4`=GPU_MEMORY, `8`=CPU_TEMP.
	Function of Int is supportedCapabilities();

	## Writes memory counters into [outBuf] (capacity [outCap]) as a tab-separated
	## `<totalKb>\t<freeKb>\t<availableKb>\t<buffersKb>\t<cachedKb>` UTF-8 line, NUL-terminated.
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readMemoryStats(Int is outBuf, Int is outCap);

	## Writes GPU counters into [outBuf] (capacity [outCap]) as a tab-separated
	## `<busyPct>\t<vramUsedBytes>\t<vramTotalBytes>` UTF-8 line, NUL-terminated (empty if no GPU).
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readGpuStats(Int is outBuf, Int is outCap);

	## Writes hardware & OS info into [outBuf] (capacity [outCap]) as `<cpuModel>\t<gpuModel>\t<osName>`,
	## NUL-terminated. Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readHardwareInfo(Int is outBuf, Int is outCap);

	## Returns current CPU package temperature in millidegrees Celsius, or `-1` if unavailable.
	Function of Int is readCpuTempMillic();
}
