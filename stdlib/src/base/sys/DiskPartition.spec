#! Package base:sys
#! Metadata and capacity snapshot for a mounted storage partition.

## Describes a single mounted filesystem partition reported by [Disk:listPartitions].
Class is DiskPartition{
	replace [String] is namespace: ['base', 'sys'];

	String is device: '';
	String is mount: '';
	String is fsType: '';
	Int is totalBytes: 0;
	Int is usedBytes: 0;
	Int is availBytes: 0;
	String is parentDisk: '';
	String is diskModel: '';
	String is mediaType: '';
	Int is diskTotalBytes: 0;
	Boolean is mounted: true;
	String is devMajorMinor: '';

	## Returns used fraction clamped to `0.0..1.0`.
	Function of Float is usedRatio(){
		if { totalBytes <= 0 } then { return 0.0; }
		local Float is r: (usedBytes as Float) / (totalBytes as Float);
		if { r < 0.0 } then { return 0.0; }
		if { r > 1.0 } then { return 1.0; }
		return r;
	}
}
