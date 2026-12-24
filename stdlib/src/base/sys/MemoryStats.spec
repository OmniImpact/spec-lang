#! Package base:sys
#! Immutable system memory counter snapshot from [SystemStats].

## System RAM usage counters in kibibytes.
Class is MemoryStats{
	replace [String] is namespace: ['base', 'sys'];

	Int is totalKb: 0;
	Int is freeKb: 0;
	Int is availableKb: 0;
	Int is buffersKb: 0;
	Int is cachedKb: 0;
}
