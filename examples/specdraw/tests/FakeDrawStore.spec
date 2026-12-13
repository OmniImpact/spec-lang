#! Package specdraw:tests
#! In-memory [IDrawFileStore] and [IRecentStore] double for headless SpecDraw tests.

Class of IDrawFileStore, IRecentStore, ISettingsStore is FakeDrawStore{
	replace [String] is namespace: ['specdraw', 'tests'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'fabric', ThemePreset],
		['specdraw', 'model', DrawDoc],
		['specdraw', 'coordinator', 'interfaces', [IDrawFileStore, IRecentStore, ISettingsStore]]
	];

	Map of DrawDoc is files: Map();
	Array of String is recent: Array();
	ThemePreset is savedTheme: ThemePreset:DARK;
	String is savedToolbarLayout: '';
	String is savedPalettesJson: '';
	Int is saveCount: 0;

	replace Function of Boolean is exists(String is path){
		return files:has(key: path);
	}

	replace Function of DrawDoc is readDoc(String is path){
		return files:get(key: path, default: DrawDoc());
	}

	replace Function of Boolean is writeDoc(String is path, DrawDoc is doc){
		files:set(key: path, value: doc);
		return true;
	}

	replace Function of Array of String is loadRecent(){
		local Array of String is out: Array();
		recent:each(action: local Function(String is p){
			if { files:has(key: p) } then {
				out:add(item: p);
			}
		});
		if { out:length() != recent:length() } then {
			recent: out;
			saveCount: saveCount + 1;
		}
		return out;
	}

	replace Function is saveRecent(Array of String is paths){
		recent: paths;
		saveCount: saveCount + 1;
	}

	replace Function of ThemePreset is loadThemePreset(){
		return savedTheme;
	}

	replace Function is saveThemePreset(ThemePreset is preset){
		savedTheme: preset;
	}

	replace Function of String is loadToolbarLayout(){
		return savedToolbarLayout;
	}

	replace Function is saveToolbarLayout(String is layoutJson){
		savedToolbarLayout: layoutJson;
	}

	replace Function of String is loadPalettesJson(){
		return savedPalettesJson;
	}

	replace Function is savePalettesJson(String is palettesJson){
		savedPalettesJson: palettesJson;
	}
}
