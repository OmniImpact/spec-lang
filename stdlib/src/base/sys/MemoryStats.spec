#! Package base:sys
#! Immutable system memory and swap counter snapshot from [SystemStats].

## System RAM and swap usage counters in kibibytes.
Class is MemoryStats{
	replace [String] is namespace: ['base', 'sys'];

	## Total physical RAM in KiB.
	Int is totalKb: 0;
	## Free physical RAM in KiB.
	Int is freeKb: 0;
	## Available physical RAM in KiB.
	Int is availableKb: 0;
	## Kernel buffer memory in KiB.
	Int is buffersKb: 0;
	## Page cache memory in KiB.
	Int is cachedKb: 0;
	## Total configured swap space in KiB.
	Int is swapTotalKb: 0;
	## Free swap space in KiB.
	Int is swapFreeKb: 0;
}
