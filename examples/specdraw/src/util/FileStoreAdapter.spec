#! Package specdraw:util
#! Filesystem adapter implementing [IDrawFileStore] and [IRecentStore].

## Persists `.sdraw` files and `~/.config/specdraw/recent.json`.
Class of IDrawFileStore, IRecentStore is FileStoreAdapter{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [as Dir(), as File(), as Path(), as Process()]],
		['base', 'struct', Array],
		['specdraw', 'model', [DrawDoc, DrawJsonCodec]],
		['specdraw', 'coordinator', 'interfaces', [IDrawFileStore, IRecentStore]]
	];

	## Returns `true` if [path] exists as a file.
	replace Function of Boolean is exists(String is path){
		if { path:length() == 0 } then { return false; }
		return fileExists(path: path);
	}

	## Reads and decodes a [DrawDoc] from [path].
	replace Function of DrawDoc is readDoc(String is path){
		local String is raw: fileRead(path: path, default: '');
		local String is fallback: basename(path: path);
		if { fallback:length() == 0 } then { fallback: 'Untitled'; }
		return DrawJsonCodec():decodeDoc(jsonText: raw, fallbackTitle: fallback, filePath: path);
	}

	## Encodes and writes [doc] to [path].
	replace Function of Boolean is writeDoc(String is path, DrawDoc is doc){
		local String is parent: dirname(path: path);
		if { parent:length() > 0 && !isDir(path: parent) } then {
			makeDirAll(path: parent);
		}
		local String is content: DrawJsonCodec():encodeDoc(doc: doc);
		return fileWrite(path: path, content: content);
	}

	## Loads saved recent file paths from `~/.config/specdraw/recent.json`, pruning missing files.
	replace Function of Array of String is loadRecent(){
		local String is path: recentFilePath();
		if { path:length() == 0 || !fileExists(path: path) } then {
			return Array();
		}
		local String is raw: fileRead(path: path, default: '');
		local Array of String is decoded: DrawJsonCodec():decodeRecent(jsonText: raw);
		local Array of String is existing: Array();
		decoded:each(action: local Function(String is p){
			if { p:length() > 0 && fileExists(path: p) } then {
				existing:add(item: p);
			}
		});
		if { existing:length() != decoded:length() } then {
			saveRecent(paths: existing);
		}
		return existing;
	}

	## Saves [paths] to `~/.config/specdraw/recent.json`.
	replace Function is saveRecent(Array of String is paths){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return; }
		if { !isDir(path: dir) } then {
			makeDirAll(path: dir);
		}
		local String is content: DrawJsonCodec():encodeRecent(paths: paths);
		fileWrite(path: recentFilePath(), content: content);
	}

	local Function of String is configDirPath(){
		local String is home: getEnv(key: 'HOME', default: '');
		if { home:length() == 0 } then { return ''; }
		return "{{home}}/.config/specdraw";
	}

	local Function of String is recentFilePath(){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return ''; }
		return "{{dir}}/recent.json";
	}
}
