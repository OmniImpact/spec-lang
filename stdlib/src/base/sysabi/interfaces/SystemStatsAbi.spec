#! Package base:sysabi:interfaces
#! Cross-platform OS system memory, CPU, GPU, host status, and network telemetry ABI contract.

## Low-level OS telemetry contract implemented per platform.
Interface is SystemStatsAbi{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	## Returns capability bitmask: `1`=MEMORY, `2`=GPU_USAGE, `4`=GPU_MEMORY, `8`=CPU_TEMP, `16`=CORE_CPU, `32`=NETWORK, `64`=CPU_FREQ.
	Function of Int is supportedCapabilities();

	## Writes memory and swap counters into [outBuf] (capacity [outCap]) as a tab-separated
	## `<totalKb>\t<freeKb>\t<availableKb>\t<buffersKb>\t<cachedKb>\t<swapTotalKb>\t<swapFreeKb>` UTF-8 line, NUL-terminated.
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readMemoryStats(Int is outBuf, Int is outCap);

	## Writes GPU counters into [outBuf] (capacity [outCap]) as a tab-separated
	## `<busyPct>\t<vramUsedBytes>\t<vramTotalBytes>` UTF-8 line, NUL-terminated (empty if no GPU).
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readGpuStats(Int is outBuf, Int is outCap);

	## Writes hardware & host info into [outBuf] (capacity [outCap]) as
	## `<cpuModel>\t<gpuModel>\t<osName>\t<hostname>\t<kernel>\t<arch>`, NUL-terminated.
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readHardwareInfo(Int is outBuf, Int is outCap);

	## Returns current CPU package temperature in millidegrees Celsius, or `-1` if unavailable.
	Function of Int is readCpuTempMillic();

	## Returns current CPU clock frequency in MHz, or `-1` if unavailable.
	Function of Int is readCpuFreqMhz();

	## Writes per-core cumulative CPU ticks into [outBuf] (capacity [outCap]) as
	## `<total>\t<idle>` lines separated by `\n`, NUL-terminated.
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readCoreCpuStats(Int is outBuf, Int is outCap);

	## Writes live host status into [outBuf] (capacity [outCap]) as
	## `<uptimeSec>\t<load1>\t<load5>\t<load15>`, NUL-terminated.
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readHostStatus(Int is outBuf, Int is outCap);

	## Writes non-loopback network interface stats into [outBuf] (capacity [outCap]) as
	## `<name>\t<rxBytes>\t<txBytes>\t<isUp(0|1)>\t<speedMbps>` lines separated by `\n`, NUL-terminated.
	## Returns bytes written (excl. NUL), or `-neededBytes` if too small.
	Function of Int is readNetworkStats(Int is outBuf, Int is outCap);
}
