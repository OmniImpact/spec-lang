#! Package specdocbrowser:util
#! Persistent user preferences store (theme preset) backed by [AppConfig].

Class is SettingsStore{
	replace [String] is namespace: ['specdocbrowser', 'util'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'struct', Map],
		['base', 'core', Result],
		['base', 'data', [AppConfig, Json]],
		['base', 'fabric', ThemePreset]
	];

	local AppConfig is config: AppConfig(appName: 'specdocbrowser', fileName: 'settings.json');
	String is overridePath: '';
	String is themeName: 'light';

	replace Function is init(
		String is appName: 'specdocbrowser',
		String is fileName: 'settings.json',
		String is overridePath: ''
	){
		:config: AppConfig(appName: appName, fileName: fileName);
		:overridePath: overridePath;
	}

	## Loads saved settings from [AppConfig] (or [overridePath]) and returns the configured [ThemePreset].
	Function of ThemePreset is loadThemePreset(){
		local Map of String to Any is obj: [:];
		if({ :overridePath != '' }, {
			if({ fileExists(path: :overridePath) }, {
				local String is raw: fileRead(path: :overridePath, default: '', onSuccess: {}, onError: {});
				if({ raw:trim() != '' }, {
					match(on: Json():parseMapResult(text: raw), when: [
						Result:Ok: local Function(Map of String to Any is m){ obj: m; }
					], default: {});
				});
			});
		}, {
			obj: :config:loadMap();
		});
		local String is t: obj:getString(key: 'theme', default: 'light'):trim():toLower();
		:themeName: if({ t == 'dark' }, { 'dark' }, { 'light' });
		if({ :themeName == 'dark' }, { return ThemePreset:DARK; });
		return ThemePreset:LIGHT;
	}

	## Persists [preset] (`LIGHT` or `DARK`) to `settings.json` (or [overridePath]).
	Function is saveThemePreset(ThemePreset is preset){
		:themeName: if({ preset == ThemePreset:DARK }, { 'dark' }, { 'light' });
		local Map of String to Any is obj: ['theme': :themeName];
		if({ :overridePath != '' }, {
			fileWrite(path: :overridePath, content: Json():stringify(value: obj), onSuccess: {}, onError: {});
		}, {
			:config:saveMap(obj: obj);
		});
	}
}
