#! Package specifide:util
#! Shared path manipulation, manifest lookup, and atomic file-write helpers for `specifide`.

## Pure filesystem/path utilities shared across `specifide` adapters.
Class is IdePaths{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Process()]],
		['base', 'tooling', 'build', BuildManifest],
		['specifide', 'model', IdeState]
	];

	## Joins [dirPath] and [entry] with a forward slash unless [dirPath] is empty or `.`.
	held Function of String is joinPath(String is dirPath, String is entry){
		if { dirPath == '' || dirPath == '.' } then { return entry; }
		if { dirPath:endsWith(suffix: '/') || dirPath:endsWith(suffix: '\\') } then {
			return "{{dirPath}}{{entry}}";
		}
		return "{{dirPath}}/{{entry}}";
	}

	## Extracts the trailing file or directory name from [path] (stripping trailing separators).
	held Function of String is baseName(String is path){
		return IdeState:dirDisplayName(dirPath: path);
	}

	## Returns the path to the first compliant `specbuild` JSON manifest in [dirPath], or `''`.
	held Function of String is findManifestPath(String is dirPath){
		local Array of String is entries: Dir:dirList(path: dirPath);
		local String is found: '';
		times entries:length() { (Int is i)
			if { found == '' } then {
				local String is name: entries:get(index: i);
				local String is low: name:toLower();
				if { low:endsWith(suffix: '.json') && low != 'cli.json' } then {
					local String is full: IdePaths:joinPath(dirPath: dirPath, entry: name);
					local BuildManifest is mf: BuildManifest():load(path: full);
					if { mf:ok } then { found: full; }
				}
			}
		}
		return found;
	}

	## Writes [content] to [path] atomically via a temporary sibling file and rename.
	held Function of Boolean is writeFileAtomic(String is path, String is content){
		local String is tmp: "{{path}}.tmp.{{Process:getPid()}}_{{Process:clockMs()}}";
		if { !File:fileWriteResult(path: tmp, content: content):isOk() } then {
			File:fileRemove(path: tmp);
			return false;
		}
		if { File:fileRename(src: tmp, dst: path) } then {
			return true;
		}
		File:fileRemove(path: tmp);
		return false;
	}
}
