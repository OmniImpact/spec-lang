#! Package base:tooling:build
#! Parsed representation of a `specbuild` project JSON manifest.

Class is BuildManifest{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['base', 'sys', as Uri()]
	];

	Boolean is ok: false;
	String is errorMessage: '';
	String is configPath: '';
	String is configDir: '';
	String is name: 'app';
	String is version: '0.1.0';
	String is description: '';
	String is icon: '';
	String is category: '';
	String is source: '';
	String is output: '';
	Boolean is physicalPixelDimensions: false;
	Array of String is sourceDirs: Array();
	Array of String is flags: Array();
	Array of String is plugins: Array();
	Boolean is includeDefaultPlugins: true;
	Array is bundled: Array();
	String is compiler: '';
	String is linter: '';

	local Function of String is dirOf(String is path){
		local Int is lastSep: -1;
		times path:length() { (Int is i)
			local String is ch: path:substring(start: i, end: i + 1);
			if { ch == '/' || ch == '\\' } then { lastSep: i; }
		}
		if { lastSep < 0 } then { return '.'; }
		if { lastSep == 0 } then { return '/'; }
		return path:substring(start: 0, end: lastSep);
	}

	## Resolves [relPath] relative to this manifest's [configDir].
	Function of String is resolvePath(String is relPath){
		if { relPath == '' } then { return ''; }
		if { relPath:startsWith(prefix: '/') || (relPath:length() >= 2 && relPath:substring(start: 1, end: 2) == ':') } then {
			return relPath;
		}
		if { configDir == '' || configDir == '.' } then {
			return Uri:fromFilePath(filePath: relPath):toFilePath();
		}
		return Uri:fromFilePath(filePath: "{{configDir}}/dummy"):resolve(relativePath: relPath):toFilePath();
	}

	## Loads and parses a `specbuild` JSON manifest from [path].
	Function of BuildManifest is load(String is path){
		configPath: path;
		configDir: dirOf(path: path);
		if { !File:fileExists(path: path) } then {
			errorMessage: "Manifest not found: '{{path}}'";
			ok: false;
			return :;
		}
		local String is raw: File:fileReadResult(path: path):unwrapOr(default: '');
		if { !raw:trim():startsWith(prefix: '{') } then {
			errorMessage: "Manifest root in '{{path}}' must be a JSON object";
			ok: false;
			return :;
		}
		local Map of Any is cfg: match(on: Json:parseMapResult(text: raw), when: [
			Result:Ok: local Function(Map of Any is m){ m },
			Result:Err: local Function(Any is _e){ Map() }
		]);
		name: Json:getString(obj: cfg, key: 'name', default: 'app');
		version: Json:getString(obj: cfg, key: 'version', default: '0.1.0');
		description: Json:getString(obj: cfg, key: 'description');
		icon: Json:getString(obj: cfg, key: 'icon');
		category: Json:getString(obj: cfg, key: 'category');
		source: Json:getString(obj: cfg, key: 'source', default: Json:getString(obj: cfg, key: 'entry'));
		output: Json:getString(obj: cfg, key: 'output', default: "bin/{{name}}");
		physicalPixelDimensions: Json:getBool(obj: cfg, key: 'physicalPixelDimensions', default: false);
		compiler: Json:getString(obj: cfg, key: 'compiler');
		linter: Json:getString(obj: cfg, key: 'linter');
		includeDefaultPlugins: Json:getBool(obj: cfg, key: 'includeDefaultPlugins', default: true);
		bundled: Json:getArray(obj: cfg, key: 'bundled');

		local Array is plRaw: Json:getArray(obj: cfg, key: 'plugins');
		plugins: Array();
		times plRaw:length() { (Int is pi)
			local String is pl: Json:getStringAt(arr: plRaw, index: pi, default: '');
			if { pl != '' } then { plugins:add(item: pl); }
		}

		local Array is sdRaw: Json:getArray(obj: cfg, key: 'sourceDirs');
		if { sdRaw:length() == 0 } then { sdRaw: Json:getArray(obj: cfg, key: 'source_dirs'); }
		sourceDirs: Array();
		times sdRaw:length() { (Int is i)
			local String is sd: Json:getStringAt(arr: sdRaw, index: i, default: '');
			if { sd != '' } then { sourceDirs:add(item: sd); }
		}

		local Array is flRaw: Json:getArray(obj: cfg, key: 'flags');
		flags: Array();
		times flRaw:length() { (Int is i)
			local String is fl: Json:getStringAt(arr: flRaw, index: i, default: '');
			if { fl != '' } then { flags:add(item: fl); }
		}

		ok: source != '';
		if { !ok } then { errorMessage: "Manifest '{{path}}' is missing 'source'"; }
		return :;
	}
}
