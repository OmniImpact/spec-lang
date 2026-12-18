#! Package specifide:util
#! Persistent [IAppConfigStore] implementation backed by `Uri:appConfigDir` and atomic JSON writes.

## Persists dockable toolbar layout JSON and per-tool visibility flags in `specifide/layout.json`.
Class of IAppConfigStore is AppConfigStoreAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', [Json, JsonBool]],
		['base', 'struct', Map],
		['base', 'sys', [as Dir(), as File(), as Uri()]],
		['specifide', 'coordinator', 'interfaces', IAppConfigStore],
		['specifide', 'util', [IdeConstants, IdePaths]]
	];

	local Function of String is layoutConfigPath(){
		local String is dir: Uri:appConfigDir(appName: IdeConstants:CONFIG_APP_NAME);
		Dir:makeDirAll(path: dir);
		return "{{dir}}/{{IdeConstants:LAYOUT_CONFIG_FILE}}";
	}

	local Function of Map of Any is readLayoutMap(){
		local String is path: layoutConfigPath();
		if { !File:fileExists(path: path) } then { return Map(); }
		local String is raw: File:fileReadResult(path: path):unwrapOr(default: '');
		if { raw:trim() == '' } then { return Map(); }
		local Json is j: ();
		try {
			return j:parseObjectText(text: raw);
		} guard { (SpecError is _err) of Any
			return Map();
		}
	}

	local Function is writeLayoutMap(Map of Any is root){
		local Json is j: ();
		IdePaths:writeFileAtomic(path: layoutConfigPath(), content: "{{j:format(value: root)}}\n");
	}

	replace Function of String is loadToolbarLayout(){
		local Json is j: ();
		return j:getString(obj: readLayoutMap(), key: 'toolbarLayout');
	}

	replace Function is saveToolbarLayout(String is json){
		local Map of Any is root: readLayoutMap();
		root['toolbarLayout']: json;
		writeLayoutMap(root: root);
	}

	replace Function of Boolean is loadToolVisible(String is toolId, Boolean is defaultVisible: true){
		local Json is j: ();
		local Map of Any is tools: j:getObject(obj: readLayoutMap(), key: 'tools');
		if { tools:length() == 0 } then { return defaultVisible; }
		return j:getBool(obj: tools, key: toolId, default: defaultVisible);
	}

	replace Function is saveToolVisible(String is toolId, Boolean is visible){
		local Json is j: ();
		local Map of Any is root: readLayoutMap();
		local Map of Any is tools: j:getObject(obj: root, key: 'tools');
		tools[toolId]: JsonBool(value: visible);
		root['tools']: tools;
		writeLayoutMap(root: root);
	}
}
