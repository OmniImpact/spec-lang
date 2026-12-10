#! Package specterm:util
#! Persistent user preferences for [SpecTerm] (theme preset, UI scale, terminal font size)
#! serialized and deserialized deterministically via [JsonMapper].

Class is TermSettingsStore{
	replace [String] is namespace: ['specterm', 'util'];

	merge [[String]] is using: [
		['base', 'data', [AppConfig, JsonMapOptions, JsonMapper]],
		['base', 'fabric', ThemePreset],
		['base', 'sys', as File()],
		['specterm', 'util', TermStrings]
	];

	held Float is DEFAULT_SCALE: 1.0;
	held Float is MIN_SCALE: 0.5;
	held Float is MAX_SCALE: 2.5;
	held Float is DEFAULT_FONT_PT: 13.0;
	held Float is MIN_FONT_PT: 8.0;
	held Float is MAX_FONT_PT: 32.0;

	local AppConfig is config: (appName: TermStrings:APP_CONFIG_NAME, fileName: TermStrings:SETTINGS_FILE);
	String is overridePath: '';
	String is themeName: TermStrings:VAL_DARK;
	Float is uiScale: TermSettingsStore:DEFAULT_SCALE;
	Float is fontPt: TermSettingsStore:DEFAULT_FONT_PT;

	replace Function is init(String is overridePath: ''){
		config: AppConfig(appName: TermStrings:APP_CONFIG_NAME, fileName: TermStrings:SETTINGS_FILE);
		:overridePath: overridePath;
	}

	local Function is writeSettings(){
		local TermSettingsData is data: (theme: themeName, scale: uiScale, fontPt: fontPt);
		local String is raw: JsonMapper():serialize(source: data);
		if { overridePath != '' } then {
			fileWriteResult(path: overridePath, content: raw):isOk();
		} else {
			config:saveText(content: raw);
		}
	}

	## Loads all saved preferences from disk.
	Function is loadAll(){
		local TermSettingsData is data: ();
		local String is raw: if(
			{ overridePath != '' },
			{ if({ fileExists(path: overridePath) }, { fileReadResult(path: overridePath):unwrapOr(default: '') }, { '' }) },
			{ config:loadText() }
		);
		if { raw:trim() != '' } then {
			JsonMapper():deserializeInto(text: raw, target: data, options: JsonMapOptions(strict: false));
		}
		local String is t: data:theme:trim():toLower();
		themeName: if({ t == TermStrings:VAL_LIGHT }, { TermStrings:VAL_LIGHT }, { TermStrings:VAL_DARK });
		uiScale: if(
			{ data:scale >= TermSettingsStore:MIN_SCALE && data:scale <= TermSettingsStore:MAX_SCALE },
			{ data:scale },
			{ TermSettingsStore:DEFAULT_SCALE }
		);
		fontPt: if(
			{ data:fontPt >= TermSettingsStore:MIN_FONT_PT && data:fontPt <= TermSettingsStore:MAX_FONT_PT },
			{ data:fontPt },
			{ TermSettingsStore:DEFAULT_FONT_PT }
		);
	}

	## Returns the currently loaded [ThemePreset].
	Function of ThemePreset is currentThemePreset(){
		if { themeName == TermStrings:VAL_LIGHT } then { return ThemePreset:LIGHT; }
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

Class is TermSettingsData{
	replace [String] is namespace: ['specterm', 'util'];

	String is theme: 'dark';
	Float is scale: 1.0;
	Float is fontPt: 13.0;
}
