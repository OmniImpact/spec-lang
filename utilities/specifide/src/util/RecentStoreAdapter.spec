#! Package specifide:util
#! Persistent [IRecentStore] implementation backed by `Uri:appConfigDir` and atomic JSON writes.

## Persists recent Spec project paths in the user's `specifide/recent.json` config file.
Class of IRecentStore is RecentStoreAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', Json],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Uri()]],
		['specifide', 'coordinator', 'interfaces', IRecentStore],
		['specifide', 'util', [IdeConstants, IdePaths]]
	];

	local Function of String is configPath(){
		local String is dir: Uri:appConfigDir(appName: IdeConstants:CONFIG_APP_NAME);
		Dir:makeDirAll(path: dir);
		return "{{dir}}/{{IdeConstants:RECENT_CONFIG_FILE}}";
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
		IdePaths:writeFileAtomic(path: configPath(), content: body);
	}
}
