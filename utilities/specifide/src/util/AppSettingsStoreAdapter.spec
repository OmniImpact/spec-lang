#! Package specifide:util
#! Persistent [IAppSettingsStore] implementation backed by `Uri:appConfigDir` and atomic writes.

## Reads and writes user-level IDE settings at `<appConfigDir>/specifide/settings.json`.
Class of IAppSettingsStore is AppSettingsStoreAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [as Dir(), as File(), as Uri()]],
		['specifide', 'coordinator', 'interfaces', IAppSettingsStore],
		['specifide', 'util', [IdeConstants, IdePaths]]
	];

	local Function of String is settingsPath(){
		local String is dir: Uri:appConfigDir(appName: IdeConstants:CONFIG_APP_NAME);
		Dir:makeDirAll(path: dir);
		return "{{dir}}/settings.json";
	}

	replace Function of String is loadText(){
		local String is path: settingsPath();
		if { !File:fileExists(path: path) } then { return ''; }
		return File:fileReadResult(path: path):unwrapOr(default: '');
	}

	replace Function is saveText(String is content){
		IdePaths:writeFileAtomic(path: settingsPath(), content: content);
	}
}
