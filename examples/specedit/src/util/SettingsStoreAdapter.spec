#! Package specedit:util
#! Concrete [ISettingsStore] adapter persisting SpecEdit settings via [AppConfig] and [Uri].

## Filesystem-backed [ISettingsStore] adapter.
Class of ISettingsStore is SettingsStoreAdapter{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'data', AppConfig],
		['base', 'struct', Array],
		['base', 'sys', Uri],
		['specedit', 'coordinator', 'interfaces', ISettingsStore]
	];

	AppConfig is cfg: (
		appName: 'specedit',
		legacyPaths: Array([
			Uri():appConfigDir(appName: 'spec') . '/specedit.json',
			Uri():configDir() . '/specedit_settings.json'
		])
	);

	replace Function of String is loadText(){
		return cfg:loadText();
	}

	replace Function is saveText(String is content){
		cfg:saveText(content: content);
	}

	replace Function of String is path(){
		return cfg:path();
	}
}
