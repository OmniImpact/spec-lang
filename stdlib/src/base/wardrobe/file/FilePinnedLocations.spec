#! Package base:wardrobe
#! Shared JSON persistence for pinned directories (`pinned.json` / `spec_pinned.json`) used by [FileDialog] and [FileTree].

Class is FilePinnedLocations{
	replace [String] is namespace: ['base', 'wardrobe', 'file'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'sys', [Dir, Process, Uri]],
		['base', 'struct', [Array, Map]],
		['base', 'core', Result],
		['base', 'data', Json]
	];

	Array of String is names: Array();
	Array of String is paths: Array();
	Array of Boolean is isDefault: Array();

	## Initializes a new [FilePinnedLocations] instance.
	replace Function is init(){
		names: Array();
		paths: Array();
		isDefault: Array();
	}

	## Computes/returns config path (`String`).
	Function of String is configPath(){
		local Uri is u: Uri();
		local String is appDir: u:appConfigDir(appName: 'spec');
		if { Dir():isDir(path: appDir) } then {
			return appDir . '/pinned.json';
		}
		return u:configDir() . '/spec_pinned.json';
	}

	local Function of Boolean is isDefaultPath(String is path){
		if { path == '/' } then { return true; }
		local String is home: Process():getEnv(key: 'HOME', default: '');
		if { home == '' } then {
			home: Process():getEnv(key: 'USERPROFILE', default: '');
		}
		if { home == '' } then { return false; }
		if { path == home } then { return true; }
		local String is docs: if({ home:endsWith(suffix: '/') }, { home . 'Documents' }, { home . '/Documents' });
		local String is dl: if({ home:endsWith(suffix: '/') }, { home . 'Downloads' }, { home . '/Downloads' });
		return path == docs || path == dl;
	}

	## Returns `true` when is default at ([index]).
	Function of Boolean is isDefaultAt(Int is index){
		if { index < 0 || index >= isDefault:length() } then { return false; }
		return isDefault:get(index: index);
	}

	## Performs add ([name], [path], [defaultEntry]), returning `true` on success.
	Function of Boolean is add(String is name, String is path, Boolean is defaultEntry: false){
		if { name == '' || path == '' } then { return false; }
		local Int is i: 0;
		while { i < paths:length() } {
			if { paths:get(index: i) == path } then { return false; }
			i: i + 1;
		}
		names:add(item: name);
		paths:add(item: path);
		isDefault:add(item: defaultEntry || isDefaultPath(path: path));
		return true;
	}

	## Performs remove at ([index]), returning `true` on success.
	Function of Boolean is removeAt(Int is index){
		if { index < 0 || index >= paths:length() } then { return false; }
		if { isDefaultAt(index: index) } then { return false; }
		names:removeAt(index: index);
		paths:removeAt(index: index);
		isDefault:removeAt(index: index);
		return true;
	}

	## Performs move ([fromIdx], [toIdx]), returning `true` on success.
	Function of Boolean is move(Int is fromIdx, Int is toIdx){
		local Int is count: paths:length();
		if { fromIdx < 0 || fromIdx >= count || toIdx < 0 || toIdx >= count || fromIdx == toIdx } then { return false; }
		local String is nm: names:get(index: fromIdx);
		local String is pp: paths:get(index: fromIdx);
		local Boolean is def: isDefaultAt(index: fromIdx);
		if { fromIdx < toIdx } then {
			local Int is i: fromIdx;
			while { i < toIdx } {
				names:set(index: i, item: names:get(index: i + 1));
				paths:set(index: i, item: paths:get(index: i + 1));
				isDefault:set(index: i, item: isDefault:get(index: i + 1));
				i: i + 1;
			}
		} else {
			local Int is i: fromIdx;
			while { i > toIdx } {
				names:set(index: i, item: names:get(index: i - 1));
				paths:set(index: i, item: paths:get(index: i - 1));
				isDefault:set(index: i, item: isDefault:get(index: i - 1));
				i: i - 1;
			}
		}
		names:set(index: toIdx, item: nm);
		paths:set(index: toIdx, item: pp);
		isDefault:set(index: toIdx, item: def);
		return true;
	}

	local Function is addDefaults(){
		local String is home: Process():getEnv(key: 'HOME', default: '');
		if { home == '' } then {
			home: Process():getEnv(key: 'USERPROFILE', default: '');
		}
		if { home != '' && Dir():isDir(path: home) } then {
			add(name: 'Home', path: home);
			local Array of String is entries: Dir():dirList(path: home);
			local String is docsPath: '';
			local String is dlPath: '';
			local Int is i: 0;
			while { i < entries:length() } {
				local String is nm: entries:get(index: i);
				local String is low: nm:toLower();
				if { low == 'documents' || low == 'downloads' } then {
					local String is full: if({ home:endsWith(suffix: '/') }, { home . nm }, { home . '/' . nm });
					if { Dir():isDir(path: full) } then {
						if { low == 'documents' && docsPath == '' } then { docsPath: full; }
						if { low == 'downloads' && dlPath == '' } then { dlPath: full; }
					}
				}
				i: i + 1;
			}
			if { docsPath != '' } then { add(name: 'Documents', path: docsPath); }
			if { dlPath != '' } then { add(name: 'Downloads', path: dlPath); }
		}
		add(name: 'Root', path: '/');
	}

	## Executes load.
	Function is load(){
		names: Array();
		paths: Array();
		isDefault: Array();
		local String is raw: fileRead(
			path: :configPath(),
			onSuccess: local Function(String is _s){},
			onError: local Function(Any is _err){},
			default: ''
		);
		if { raw == '' } then {
			addDefaults();
			return;
		}
		local Json is j: Json();
		local Array is arr: Array();
		match(on: j:parseArrayResult(text: raw), when: [
			Result:Ok: local Function(Array is v){ arr: v; }
		], default: {});
		local Int is i: 0;
		while { i < arr:length() } {
			local Map of Any is obj: j:getObjectAt(arr: arr, index: i);
			local String is pname: j:getString(obj: obj, key: 'name');
			local String is ppath: j:getString(obj: obj, key: 'path');
			if { pname != '' && ppath != '' && Dir():isDir(path: ppath) } then {
				add(name: pname, path: ppath);
			}
			i: i + 1;
		}
		if { paths:length() == 0 } then {
			addDefaults();
		}
	}

	## Executes save.
	Function is save(){
		local Json is j: Json();
		local Array of String is entries: Array();
		local Int is i: 0;
		while { i < paths:length() } {
			local String is nm: names:get(index: i);
			local String is pp: paths:get(index: i);
			entries:add(item: "  {\n    \"name\": {{j:stringify(value: nm)}},\n    \"path\": {{j:stringify(value: pp)}}\n  }");
			i: i + 1;
		}
		local String is joined: entries:join(separator: ",\n");
		local String is jsonStr: "[\n{{joined}}\n]\n";
		if { entries:length() == 0 } then {
			jsonStr: "[\n]\n";
		}
		if { !fileWrite(
			path: :configPath(),
			content: jsonStr,
			onSuccess: local Function(Int is _n){},
			onError: local Function(Any is _err){}
		) } then {
			return;
		}
	}
}
