#! Package specwidgets:util
#! Filesystem adapter implementing [IWidgetFileStore] and [IRecentStore].

## Persists widget `.json` files and `~/.config/specwidgets/recent.json`.
Class of IWidgetFileStore, IRecentStore is FileStoreAdapter{
	replace [String] is namespace: ['specwidgets', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [as Dir(), as File(), as Path(), as Process()]],
		['base', 'struct', Array],
		['specwidgets', 'model', [WidgetDoc, WidgetJsonCodec]],
		['specwidgets', 'coordinator', 'interfaces', [IRecentStore, IWidgetFileStore]]
	];

	## Reads and decodes a [WidgetDoc] from [path].
	replace Function of WidgetDoc is readDoc(String is path){
		local String is raw: fileRead(path: path, default: '');
		return WidgetJsonCodec():decodeDoc(jsonText: raw);
	}

	## Encodes and writes [doc] to [path].
	replace Function of Boolean is writeDoc(String is path, WidgetDoc is doc){
		local String is parent: dirname(path: path);
		if { parent:length() > 0 && !isDir(path: parent) } then {
			makeDirAll(path: parent);
		}
		local String is content: WidgetJsonCodec():encodeDoc(doc: doc);
		return fileWrite(path: path, content: content);
	}

	## Loads saved recent file paths from `~/.config/specwidgets/recent.json`, pruning missing files.
	replace Function of Array of String is loadRecent(){
		local String is path: recentFilePath();
		if { path:length() == 0 || !fileExists(path: path) } then {
			return Array();
		}
		local String is raw: fileRead(path: path, default: '');
		local Array of String is decoded: WidgetJsonCodec():decodeRecent(jsonText: raw);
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

	## Saves [paths] to `~/.config/specwidgets/recent.json`.
	replace Function is saveRecent(Array of String is paths){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return; }
		if { !isDir(path: dir) } then {
			makeDirAll(path: dir);
		}
		local String is content: WidgetJsonCodec():encodeRecent(paths: paths);
		fileWrite(path: recentFilePath(), content: content);
	}

	local Function of String is configDirPath(){
		local String is home: getEnv(key: 'HOME', default: '');
		if { home:length() == 0 } then { return ''; }
		return "{{home}}/.config/specwidgets";
	}

	local Function of String is recentFilePath(){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return ''; }
		return "{{dir}}/recent.json";
	}
}
