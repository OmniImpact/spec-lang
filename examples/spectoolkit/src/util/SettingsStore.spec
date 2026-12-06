#! Package spectoolkit:util
#! Persistent user preferences store (theme preset) backed by [AppConfig].

Class is SettingsStore{
	replace [String] is namespace: ['spectoolkit', 'util'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'struct', Map],
		['base', 'core', Result],
		['base', 'data', [AppConfig, Json, JsonNumber]],
		['base', 'fabric', ThemePreset]
	];

	local AppConfig is config: AppConfig(appName: 'spectoolkit', fileName: 'settings.json');
	String is overridePath: '';
	String is themeName: 'light';
	Float is uiScale: 1.0;

	replace Function is init(
		String is appName: 'spectoolkit',
		String is fileName: 'settings.json',
		String is overridePath: ''
	){
		config: AppConfig(appName: appName, fileName: fileName);
		:overridePath: overridePath;
	}

	local Function of Map of String to Any is readSettingsMap(){
		local Map of String to Any is obj: [:];
		if({ overridePath != '' }, {
			if({ fileExists(path: overridePath) }, {
				local String is raw: fileRead(path: overridePath, default: '', onSuccess: {}, onError: {});
				if({ raw:trim() != '' }, {
					match(on: Json():parseMapResult(text: raw), when: [
						Result:Ok: local Function(Map of String to Any is m){ obj: m; }
					], default: {});
				});
			});
		}, {
			obj: config:loadMap();
		});
		return obj;
	}

	local Function is writeSettingsMap(){
		local Map of String to Any is obj: [
			'theme': themeName,
			'scale': JsonNumber(rawText: uiScale as String, isFloating: true)
		];
		if({ overridePath != '' }, {
			fileWrite(path: overridePath, content: Json():stringify(value: obj), onSuccess: {}, onError: {});
		}, {
			config:saveMap(obj: obj);
		});
	}

	## Loads saved settings from [AppConfig] (or [overridePath]) and returns the configured [ThemePreset].
	Function of ThemePreset is loadThemePreset(){
		local Map of String to Any is obj: readSettingsMap();
		local Json is j: Json();
		local String is t: j:getString(obj: obj, key: 'theme', default: 'light'):trim():toLower();
		themeName: if({ t == 'dark' }, { 'dark' }, { 'light' });
		local Float is s: j:getFloat(obj: obj, key: 'scale', default: 1.0);
		uiScale: if({ s >= 0.5 && s <= 2.5 }, { s }, { 1.0 });
		if({ themeName == 'dark' }, { return ThemePreset:DARK; });
		return ThemePreset:LIGHT;
	}

	## Loads saved UI scale multiplier from [AppConfig] (or [overridePath]), defaulting to `1.0`.
	Function of Float is loadUiScale(){
		local Map of String to Any is obj: readSettingsMap();
		local Float is s: Json():getFloat(obj: obj, key: 'scale', default: 1.0);
		uiScale: if({ s >= 0.5 && s <= 2.5 }, { s }, { 1.0 });
		return uiScale;
	}

	## Persists [preset] (`LIGHT` or `DARK`) to `settings.json` (or [overridePath]).
	Function is saveThemePreset(ThemePreset is preset){
		themeName: if({ preset == ThemePreset:DARK }, { 'dark' }, { 'light' });
		writeSettingsMap();
	}

	## Persists [scale] UI scale multiplier to `settings.json` (or [overridePath]).
	Function is saveUiScale(Float is scale){
		uiScale: if({ scale >= 0.5 && scale <= 2.5 }, { scale }, { 1.0 });
		writeSettingsMap();
	}
}
