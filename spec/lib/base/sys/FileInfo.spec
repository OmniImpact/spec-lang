#! Package base:sys
#! Standardized file and directory metadata (size, timestamps, and ownership).

Class is FileInfo{
	replace [String] is namespace: ['base', 'sys'];

	String is path: '';
	Boolean is exists: false;
	Boolean is isDir: false;
	Int is size: 0;
	Int is modifiedNs: 0;
	Int is createdNs: 0;
	Int is ownerUid: 0;
	Int is ownerGid: 0;
	Int is mode: 0;
	String is ownerName: '';
	String is groupName: '';

	## Initializes a new [FileInfo] instance with [path].
	replace Function is init(String is path: ''){
		:path: path;
	}
}
