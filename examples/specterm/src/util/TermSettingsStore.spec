#! Package specterm:util
#! Persistent user preferences for [SpecTerm] (theme preset, UI scale, terminal font size).

Class is TermSettingsStore{
	replace [String] is namespace: ['specterm', 'util'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'struct', Map],
		['base', 'core', Result],
		['base', 'data', [AppConfig, Json, JsonNumber]],
		['base', 'fabric', ThemePreset],
		['specterm', 'util', TermStrings]
	];

	held Float is DEFAULT_SCALE: 1.0;
	held Float is MIN_SCALE: 0.5;
	held Float is MAX_SCALE: 2.5;
	held Float is DEFAULT_FONT_PT: 13.0;
	held Float is MIN_FONT_PT: 8.0;
	held Float is MAX_FONT_PT: 32.0;

	local AppConfig is config: AppConfig(appName: TermStrings:APP_CONFIG_NAME, fileName: TermStrings:SETTINGS_FILE);
	String is overridePath: '';
	String is themeName: TermStrings:VAL_DARK;
	Float is uiScale: TermSettingsStore:DEFAULT_SCALE;
	Float is fontPt: TermSettingsStore:DEFAULT_FONT_PT;

	replace Function is init(String is overridePath: ''){
		config: AppConfig(appName: TermStrings:APP_CONFIG_NAME, fileName: TermStrings:SETTINGS_FILE);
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

	local Function is writeSettings(){
		local Map of String to Any is obj: [:];
		obj:set(key: TermStrings:KEY_THEME, value: themeName);
		obj:set(key: TermStrings:KEY_SCALE, value: JsonNumber(rawText: uiScale as String, isFloating: true));
		obj:set(key: TermStrings:KEY_FONT_PT, value: JsonNumber(rawText: fontPt as String, isFloating: true));
		if({ overridePath != '' }, {
			fileWrite(path: overridePath, content: Json():stringify(value: obj), onSuccess: {}, onError: {});
		}, {
			config:saveMap(obj: obj);
		});
	}

	## Loads all saved preferences from disk.
	Function is loadAll(){
		local Map of String to Any is obj: readSettingsMap();
		local Json is j: Json();
		local String is t: j:getString(obj: obj, key: TermStrings:KEY_THEME, default: TermStrings:VAL_DARK):trim():toLower();
		themeName: if({ t == TermStrings:VAL_LIGHT }, { TermStrings:VAL_LIGHT }, { TermStrings:VAL_DARK });
		local Float is s: j:getFloat(obj: obj, key: TermStrings:KEY_SCALE, default: TermSettingsStore:DEFAULT_SCALE);
		uiScale: if({ s >= TermSettingsStore:MIN_SCALE && s <= TermSettingsStore:MAX_SCALE }, { s }, { TermSettingsStore:DEFAULT_SCALE });
		local Float is f: j:getFloat(obj: obj, key: TermStrings:KEY_FONT_PT, default: TermSettingsStore:DEFAULT_FONT_PT);
		fontPt: if({ f >= TermSettingsStore:MIN_FONT_PT && f <= TermSettingsStore:MAX_FONT_PT }, { f }, { TermSettingsStore:DEFAULT_FONT_PT });
	}

	## Returns the currently loaded [ThemePreset].
	Function of ThemePreset is currentThemePreset(){
		if({ themeName == TermStrings:VAL_LIGHT }, { return ThemePreset:LIGHT; });
		return ThemePreset:DARK;
	}

	## Persists [preset] to disk.
	Function is saveThemePreset(ThemePreset is preset){
		themeName: if({ preset == ThemePreset:LIGHT }, { TermStrings:VAL_LIGHT }, { TermStrings:VAL_DARK });
		writeSettings();
	}

	## Persists [scale] to disk (clamped to `[0.5, 2.5]`).
	Function is saveUiScale(Float is scale){
		uiScale: if({ scale < TermSettingsStore:MIN_SCALE }, { TermSettingsStore:MIN_SCALE }, {
			if({ scale > TermSettingsStore:MAX_SCALE }, { TermSettingsStore:MAX_SCALE }, { scale })
		});
		writeSettings();
	}

	## Persists terminal [pt] font size to disk (clamped to `[8.0, 32.0]`).
	Function is saveFontPt(Float is pt){
		fontPt: if({ pt < TermSettingsStore:MIN_FONT_PT }, { TermSettingsStore:MIN_FONT_PT }, {
			if({ pt > TermSettingsStore:MAX_FONT_PT }, { TermSettingsStore:MAX_FONT_PT }, { pt })
		});
		writeSettings();
	}
}
