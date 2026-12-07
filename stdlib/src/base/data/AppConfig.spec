#! Package base:data
#! Per-app JSON configuration persistence helper rooted under [Uri:appConfigDir].

Class is AppConfig{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'sys', Dir],
		['base', 'sys', Uri],
		['base', 'struct', Array],
		['base', 'core', Result],
		['base', 'data', Json]
	];

	String is appName: '';
	String is fileName: 'settings.json';
	Array of String is legacyPaths: Array();

	## Initializes a new [AppConfig] instance with [appName], [fileName], [legacyPaths].
	replace Function is init(
		String is appName: '',
		String is fileName: 'settings.json',
		Array of String is legacyPaths: Array()
	){
		:appName: appName;
		:fileName: if({ fileName != '' }, { fileName }, { 'settings.json' });
		:legacyPaths: legacyPaths;
	}

	## Returns the per-app configuration directory without trailing slash.
	Function of String is dir(){
		if({ appName == '' }, { return Uri():configDir(); });
		return Uri():appConfigDir(appName: appName);
	}

	## Returns the full path to the configuration file.
	Function of String is path(){
		return dir() . '/' . fileName;
	}

	## Reads raw text from [path], falling back to [legacyPaths] if empty.
	Function of String is loadText(){
		local String is raw: fileRead(
			path: :path(),
			onSuccess: local Function(String is _s){},
			onError: local Function(Any is _err){},
			default: ''
		);
		if({ raw != '' }, { return raw; });
		local Int is i: 0;
		while({ i < legacyPaths:length() }, {
			raw: fileRead(
				path: legacyPaths:get(index: i),
				onSuccess: local Function(String is _s){},
				onError: local Function(Any is _err){},
				default: ''
			);
			if({ raw != '' }, { return raw; });
			i: i + 1;
		});
		return '';
	}

	## Loads and parses the JSON config object, returning an empty map if absent or invalid.
	Function of Map of String to Any is loadMap(){
		local String is raw: loadText();
		local Map of String to Any is obj: Map();
		if({ raw == '' }, { return obj; });
		match(on: Json():parseMapResult(text: raw), when: [
			Result:Ok: local Function(Map of String to Any is m){ obj: m; }
		], default: {});
		return obj;
	}

	## Ensures the app config directory exists and writes [content] to [path].
	Function is saveText(String is content){
		local String is d: dir();
		if({ !Dir():isDir(path: d) }, {
			Dir():makeDirAll(path: d);
		});
		if({ !fileWrite(
			path: :path(),
			content: content,
			onSuccess: local Function(Int is _n){},
			onError: local Function(Any is _err){}
		) }, {
			return;
		});
	}

	## Formats [obj] as indented JSON and saves it via [saveText].
	Function is saveMap(Map of String to Any is obj){
		saveText(content: Json():format(value: obj, indent: 2) . "\n");
	}
}
