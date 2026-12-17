#! Package theoedit:coordinator:interfaces
#! Outbound file and directory persistence port interface for [EditorCoordinator] and [FileManagerCoordinator].

## Port interface decoupling coordinators from concrete filesystem I/O ([FileStorage], [DirectoryScanner]).
Interface is IFileStore{
	replace [String] is namespace: ['theoedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'sys', FileError],
		['theoedit', 'model', DirectoryListing]
	];

	## Reads text from [path], returning `''` when missing or unreadable.
	Function of String is readText(String is path);

	## Writes [content] to [path], returning bytes written or [FileError].
	Function of Result[Int, FileError] is writeText(String is path, String is content);

	## Scans [dir] and returns a sorted [DirectoryListing].
	Function of DirectoryListing is scan(String is dir);

	## Returns `true` when [path] is an accessible directory.
	Function of Boolean is isDirectory(String is path);
}
