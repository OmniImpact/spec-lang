#! Package theoedit:util
#! File persistence utility used by coordinators to read and write document text.

Class is FileStorage{
	replace [String] is namespace: ['theoedit', 'util'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'sys', FileError],
		['base', 'sys', as File()]
	];

	Function of String is readText(String is path){
		if { path != '' && fileExists(path: path) } then {
			return fileReadResult(path: path):unwrapOr(default: '');
		}
		return '';
	}

	Function of Result[Int, FileError] is writeText(String is path, String is content){
		return fileWriteResult(path: path, content: content);
	}
}
