#! Package specifide:util
#! Persistent [IRecentStore] implementation backed by `Uri:appConfigDir` and [Json].

## Persists recent Spec project paths in the user's `specifide/recent.json` config file.
Class of IRecentStore is RecentStoreAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', [Json, JsonBool]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Uri()]],
		['specifide', 'coordinator', 'interfaces', IRecentStore],
		['specifide', 'util', IdeConstants]
	];

	local Function of String is configPath(){
		local String is dir: Uri:appConfigDir(appName: IdeConstants:CONFIG_APP_NAME);
		Dir:makeDirAll(path: dir);
		return "{{dir}}/{{IdeConstants:RECENT_CONFIG_FILE}}";
	}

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

	local Function is writeLayoutMap(String is toolbarLayout, Boolean is projPropsVisible){
		local Json is j: ();
		local Map of Any is tools: [:];
		tools['project_properties']: JsonBool(value: projPropsVisible);
		local Map of Any is root: [:];
		root['toolbarLayout']: toolbarLayout;
		root['tools']: tools;
		File:fileWriteResult(path: layoutConfigPath(), content: "{{j:format(value: root)}}\n"):isOk();
	}

	replace Function of Array of String is loadRecent(){
		local Array of String is out: Array();
		local String is path: configPath();
		if { !File:fileExists(path: path) } then { return out; }
		local String is raw: File:fileReadResult(path: path):unwrapOr(default: '');
		if { raw:trim() == '' } then { return out; }
		local Json is j: ();
		try {
			local Map of Any is root: j:parseObjectText(text: raw);
			local Array is arr: j:getArray(obj: root, key: 'recent');
			times arr:length() { (Int is i)
				local String is p: j:getStringAt(arr: arr, index: i);
				if { p != '' } then { out:add(item: p); }
			}
		} guard { (SpecError is _err) of Any
			return out;
		}
		return out;
	}

	replace Function is saveRecent(Array of String is paths){
		local Json is j: ();
		local Array of String is parts: Array();
		times paths:length() { (Int is i)
			parts:add(item: j:stringify(value: paths:get(index: i)));
		}
		local String is body: "{\"recent\":[{{parts:join(separator: ',')}}]}\n";
		File:fileWriteResult(path: configPath(), content: body):isOk();
	}

	replace Function of String is loadToolbarLayout(){
		local Json is j: ();
		local Map of Any is root: readLayoutMap();
		return j:getString(obj: root, key: 'toolbarLayout');
	}

	replace Function is saveToolbarLayout(String is json){
		writeLayoutMap(toolbarLayout: json, projPropsVisible: loadProjectPropsVisible());
	}

	replace Function of Boolean is loadProjectPropsVisible(){
		local Json is j: ();
		local Map of Any is root: readLayoutMap();
		local Map of Any is tools: j:getObject(obj: root, key: 'tools');
		if { tools:length() == 0 } then { return true; }
		return j:getBool(obj: tools, key: 'project_properties', default: true);
	}

	replace Function is saveProjectPropsVisible(Boolean is visible){
		writeLayoutMap(toolbarLayout: loadToolbarLayout(), projPropsVisible: visible);
	}
}
