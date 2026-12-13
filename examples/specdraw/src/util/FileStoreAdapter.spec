#! Package specdraw:util
#! Filesystem adapter implementing [IDrawFileStore] and [IRecentStore].

## Persists `.sdraw` files and OS-standard config (`recent.json`, `settings.json`).
Class of IDrawFileStore, IRecentStore, ISettingsStore is FileStoreAdapter{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [as Dir(), as File(), as Path(), as Process(), Uri]],
		['base', 'struct', Array],
		['base', 'fabric', ThemePreset],
		['specdraw', 'model', [DrawDoc, DrawJsonCodec, DrawSvgCodec]],
		['specdraw', 'coordinator', 'interfaces', [IDrawFileStore, IRecentStore, ISettingsStore]]
	];

	## Returns `true` if [path] exists as a file.
	replace Function of Boolean is exists(String is path){
		if { path:length() == 0 } then { return false; }
		return fileExists(path: path);
	}

	## Reads and decodes a [DrawDoc] (`.sdraw` JSON or `.svg`) from [path].
	replace Function of DrawDoc is readDoc(String is path){
		local String is raw: fileRead(path: path, default: '');
		local String is fallback: basename(path: path);
		if { fallback:length() == 0 } then { fallback: 'Untitled'; }
		if { path:toLower():endsWith(suffix: '.svg') } then {
			return DrawSvgCodec():decodeSvg(svgText: raw, fallbackTitle: fallback, filePath: path);
		}
		return DrawJsonCodec():decodeDoc(jsonText: raw, fallbackTitle: fallback, filePath: path);
	}

	## Encodes and writes [doc] (`.sdraw` JSON or `.svg`) to [path].
	replace Function of Boolean is writeDoc(String is path, DrawDoc is doc){
		local String is parent: dirname(path: path);
		if { parent:length() > 0 && !isDir(path: parent) } then {
			makeDirAll(path: parent);
		}
		local String is content: if({ path:toLower():endsWith(suffix: '.svg') }, {
			DrawSvgCodec():encodeSvg(doc: doc)
		}, {
			DrawJsonCodec():encodeDoc(doc: doc)
		});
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
		local Array of String is normPaths: Array();
		paths:each(action: local Function(String is p){
			local String is np: resolveAbsPath(path: p);
			if { np:length() > 0 } then { normPaths:add(item: np); }
		});
		local String is content: DrawJsonCodec():encodeRecent(paths: normPaths);
		fileWrite(path: recentFilePath(), content: content);
	}

	## Loads the saved [ThemePreset] from `~/.config/specdraw/settings.json`.
	replace Function of ThemePreset is loadThemePreset(){
		local String is path: settingsFilePath();
		if { path:length() == 0 || !fileExists(path: path) } then {
			return ThemePreset:DARK;
		}
		local String is raw: fileRead(path: path, default: '');
		return DrawJsonCodec():decodeTheme(jsonText: raw);
	}

	## Saves [preset] to `~/.config/specdraw/settings.json`.
	replace Function is saveThemePreset(ThemePreset is preset){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return; }
		if { !isDir(path: dir) } then {
			makeDirAll(path: dir);
		}
		local String is content: DrawJsonCodec():encodeTheme(preset: preset);
		fileWrite(path: settingsFilePath(), content: content);
	}

	## Loads the saved toolbar layout JSON from `~/.config/specdraw/toolbar_layout.json`.
	replace Function of String is loadToolbarLayout(){
		local String is path: toolbarLayoutFilePath();
		if { path:length() == 0 || !fileExists(path: path) } then { return ''; }
		return fileRead(path: path, default: '');
	}

	## Saves [layoutJson] to `~/.config/specdraw/toolbar_layout.json`.
	replace Function is saveToolbarLayout(String is layoutJson){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return; }
		if { !isDir(path: dir) } then {
			makeDirAll(path: dir);
		}
		fileWrite(path: toolbarLayoutFilePath(), content: layoutJson);
	}

	## Loads the saved custom palettes JSON from `~/.config/specdraw/palettes.json`.
	replace Function of String is loadPalettesJson(){
		local String is path: palettesFilePath();
		if { path:length() == 0 || !fileExists(path: path) } then { return ''; }
		return fileRead(path: path, default: '');
	}

	## Saves [palettesJson] to `~/.config/specdraw/palettes.json`.
	replace Function is savePalettesJson(String is palettesJson){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return; }
		if { !isDir(path: dir) } then {
			makeDirAll(path: dir);
		}
		fileWrite(path: palettesFilePath(), content: palettesJson);
	}

	local Function of String is resolveAbsPath(String is path){
		if { path:length() == 0 } then { return ''; }
		if { isAbsolute(path: path) } then { return normalize(path: path); }
		local String is curDir: getEnv(key: 'PWD', default: '');
		if { curDir:length() == 0 } then { return normalize(path: path); }
		return normalize(path: join(a: curDir, b: path));
	}

	local Function of String is configDirPath(){
		return Uri():appConfigDir(appName: 'specdraw');
	}

	local Function of String is recentFilePath(){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return ''; }
		return "{{dir}}/recent.json";
	}

	local Function of String is settingsFilePath(){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return ''; }
		return "{{dir}}/settings.json";
	}

	local Function of String is toolbarLayoutFilePath(){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return ''; }
		return "{{dir}}/toolbar_layout.json";
	}

	local Function of String is palettesFilePath(){
		local String is dir: configDirPath();
		if { dir:length() == 0 } then { return ''; }
		return "{{dir}}/palettes.json";
	}
}
