#! Package specifide:coordinator:interfaces
#! Outbound port for reading and atomically writing text files in `specifide`.

## Filesystem text I/O port injected into [EditorCoordinator].
Interface is IFileStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	## Returns `true` if a file exists at [path].
	Function of Boolean is exists(String is path);

	## Reads UTF-8 text from [path] (returns `''` if missing or unreadable).
	Function of String is readText(String is path);

	## Writes [content] atomically to [path], returning `true` on success.
	Function of Boolean is writeText(String is path, String is content);
}

## In-memory [IFileStore] for headless unit tests.
Class of IFileStore is InMemoryFileStore{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['specifide', 'coordinator', 'interfaces', IFileStore]
	];

	Map of String is files: Map();
	Boolean is failWrites: false;

	## Seeds [content] at [path].
	Function is put(String is path, String is content){
		files:set(key: path, value: content);
	}

	replace Function of Boolean is exists(String is path){
		return files:has(key: path);
	}

	replace Function of String is readText(String is path){
		return files:get(key: path, default: '');
	}

	replace Function of Boolean is writeText(String is path, String is content){
		if { failWrites } then { return false; }
		files:set(key: path, value: content);
		return true;
	}
}
