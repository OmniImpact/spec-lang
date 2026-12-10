#! Package spectoolkit:util
#! Persistent user preferences store (theme preset and UI scale) backed by [AppConfig]
#! and serialized/deserialized deterministically via [JsonMapper].

Class is SettingsStore{
	replace [String] is namespace: ['spectoolkit', 'util'];

	merge [[String]] is using: [
		['base', 'data', [AppConfig, JsonMapOptions, JsonMapper]],
		['base', 'fabric', ThemePreset],
		['base', 'sys', as File()]
	];

	local AppConfig is config: (appName: 'spectoolkit', fileName: 'settings.json');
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

	local Function of ToolkitSettingsData is readSettings(){
		local ToolkitSettingsData is data: ();
		local String is raw: if(
			{ overridePath != '' },
			{ if({ fileExists(path: overridePath) }, { fileReadResult(path: overridePath):unwrapOr(default: '') }, { '' }) },
			{ config:loadText(default: '') }
		);
		if { raw:trim() != '' } then {
			JsonMapper():deserializeInto(text: raw, target: data, options: JsonMapOptions(strict: false));
		}
		return data;
	}

	local Function is writeSettings(){
		local ToolkitSettingsData is data: (theme: themeName, scale: uiScale);
		local String is raw: JsonMapper():serialize(source: data);
		if { overridePath != '' } then {
			fileWriteResult(path: overridePath, content: raw):isOk();
		} else {
			config:saveText(content: raw);
		}
	}

	## Loads saved settings from [AppConfig] (or [overridePath]) and returns the configured [ThemePreset].
	Function of ThemePreset is loadThemePreset(){
		local ToolkitSettingsData is data: readSettings();
		local String is t: data:theme:trim():toLower();
		themeName: if({ t == 'dark' }, { 'dark' }, { 'light' });
		uiScale: if({ data:scale >= 0.5 && data:scale <= 2.5 }, { data:scale }, { 1.0 });
		if { themeName == 'dark' } then { return ThemePreset:DARK; }
		return ThemePreset:LIGHT;
	}

	## Loads saved UI scale multiplier from [AppConfig] (or [overridePath]), defaulting to `1.0`.
	Function of Float is loadUiScale(){
		local ToolkitSettingsData is data: readSettings();
		uiScale: if({ data:scale >= 0.5 && data:scale <= 2.5 }, { data:scale }, { 1.0 });
		return uiScale;
	}

	## Persists [preset] (`LIGHT` or `DARK`) to `settings.json` (or [overridePath]).
	Function is saveThemePreset(ThemePreset is preset){
		themeName: if({ preset == ThemePreset:DARK }, { 'dark' }, { 'light' });
		writeSettings();
	}

	## Persists [scale] UI scale multiplier to `settings.json` (or [overridePath]).
	Function is saveUiScale(Float is scale){
		uiScale: if({ scale >= 0.5 && scale <= 2.5 }, { scale }, { 1.0 });
		writeSettings();
	}
}

Class is ToolkitSettingsData{
	replace [String] is namespace: ['spectoolkit', 'util'];

	String is theme: 'light';
	Float is scale: 1.0;
}
