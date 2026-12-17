#! Package theoedit:coordinator
#! In-memory [IFileStore] implementation for headless testing and default initialization.

## Pure in-memory [IFileStore] backed by [Map]s with zero filesystem I/O.
Class of IFileStore is InMemoryFileStore{
	replace [String] is namespace: ['theoedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'struct', [Array, Map]],
		['base', 'sys', FileError],
		['theoedit', 'coordinator', 'interfaces', IFileStore],
		['theoedit', 'model', DirectoryListing]
	];

	Map of String is files: Map();
	Map of DirectoryListing is listings: Map();

	replace Function of String is readText(String is path){
		files:get(key: path, default: '')
	}

	replace Function of Result[Int, FileError] is writeText(String is path, String is content){
		files:set(key: path, value: content);
		return Result:Ok(value: content:length());
	}

	replace Function of DirectoryListing is scan(String is dir){
		if { listings:has(key: dir) } then {
			return listings:get(key: dir, default: DirectoryListing(dir: dir));
		}
		return DirectoryListing(dir: dir, entries: Array(['..']));
	}

	replace Function of Boolean is isDirectory(String is path){
		listings:has(key: path)
	}
}
