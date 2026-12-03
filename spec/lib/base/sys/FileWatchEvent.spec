#! Package base:sys
#! Standardized filesystem change event emitted by [FileWatcher] after debouncing/coalescing.

Class is FileWatchEvent{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', FileWatchBackend],
		['base', 'sys', FileChangeKind],
		['base', 'sys', FileInfo]
	];

	String is path: '';
	FileChangeKind is kind: FileChangeKind:MODIFIED;
	FileWatchBackend is backend: FileWatchBackend:FALLBACK;
	FileInfo is info: FileInfo();
	Int is timestampNs: 0;

	## Initializes a new [FileWatchEvent] instance with [path], [kind], [backend], [info].
	replace Function is init(
		String is path: '',
		FileChangeKind is kind: FileChangeKind:MODIFIED,
		FileWatchBackend is backend: FileWatchBackend:FALLBACK,
		FileInfo is info: FileInfo(),
		Int is timestampNs: 0
	){
		:path: path;
		:kind: kind;
		:backend: backend;
		:info: info;
		:timestampNs: timestampNs;
	}
}
