#! Package base:sys
#! Cumulative I/O counters for a block storage device.

## Describes cumulative I/O counters reported by [Disk:listDiskIo].
Class is DiskIoStats{
	replace [String] is namespace: ['base', 'sys'];

	String is device: '';
	Int is reads: 0;
	Int is writes: 0;
	Int is readBytes: 0;
	Int is writeBytes: 0;
	Int is ioMs: 0;
}
