#! Package theoedit:util
#! Concrete [IFileStore] adapter delegating to [FileStorage] and [DirectoryScanner].

## Filesystem-backed [IFileStore] implementation used by [TheoEdit].
Class of IFileStore is DiskFileStore{
	replace [String] is namespace: ['theoedit', 'util'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'sys', FileError],
		['theoedit', 'coordinator', 'interfaces', IFileStore],
		['theoedit', 'model', DirectoryListing],
		['theoedit', 'util', [DirectoryScanner, FileStorage]]
	];

	FileStorage is storage: ();
	DirectoryScanner is scanner: ();

	replace Function of String is readText(String is path){
		storage:readText(path: path)
	}

	replace Function of Result[Int, FileError] is writeText(String is path, String is content){
		storage:writeText(path: path, content: content)
	}

	replace Function of DirectoryListing is scan(String is dir){
		scanner:scan(dir: dir)
	}

	replace Function of Boolean is isDirectory(String is path){
		scanner:isDirectory(path: path)
	}
}
