#! Package specifide:util
#! Filesystem-backed [IFileStore] using [File] reads and atomic writes via [IdePaths].

## Real filesystem implementation of [IFileStore].
Class of IFileStore is FileStoreAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['specifide', 'coordinator', 'interfaces', IFileStore],
		['specifide', 'util', IdePaths]
	];

	replace Function of Boolean is exists(String is path){
		return path != '' && File:fileExists(path: path);
	}

	replace Function of String is readText(String is path){
		if { path == '' || !File:fileExists(path: path) } then { return ''; }
		return File:fileReadResult(path: path):unwrapOr(default: '');
	}

	replace Function of Boolean is writeText(String is path, String is content){
		return IdePaths:writeFileAtomic(path: path, content: content);
	}
}
