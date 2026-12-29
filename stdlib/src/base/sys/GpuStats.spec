#! Package base:sys
#! Immutable GPU utilization and VRAM snapshot from [SystemStats].

## GPU utilization percentage and VRAM counters in bytes.
Class is GpuStats{
	replace [String] is namespace: ['base', 'sys'];

	Boolean is present: false;
	Float is usagePct: 0.0;
	Int is vramUsedBytes: 0;
	Int is vramTotalBytes: 0;
	Float is tempC: -1.0;
	Int is clockMhz: -1;
}
