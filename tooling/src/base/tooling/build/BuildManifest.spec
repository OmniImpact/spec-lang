#! Package base:tooling:build
#! Parsed representation of a `specbuild` project JSON manifest.

Class of JsonModel is BuildManifest{
	replace [String] is namespace: ['base', 'tooling', 'build'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', [JsonError, JsonMapOptions, JsonMapper, JsonModel]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['base', 'sys', as Uri()]
	];

	Boolean is ok: false;
	String is errorMessage: '';
	String is configPath: '';
	String is configDir: '';
	String is name: 'app';
	String is displayName: '';
	String is version: '0.1.0';
	String is description: '';
	String is icon: '';
	String is category: '';
	String is source: '';
	String is output: '';
	Boolean is physicalPixelDimensions: false;
	Array of String is sourceDirs: Array();
	Array of String is libDirs: Array();
	Array of String is libraries: Array();
	Array of String is flags: Array();
	Array of String is plugins: Array();
	Map of Any is sourcePlugins: Map();
	Boolean is includeDefaultPlugins: false;
	String is backend: '';
	Array of String is backends: Array();
	Array is bundled: Array();
	String is compiler: '';
	String is linter: '';

	replace Function of [String] is jsonIgnored(){
		return ['ok', 'errorMessage', 'configPath', 'configDir'];
	}

	replace Function of Boolean is jsonStrict(){
		return false;
	}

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
		local Result[Boolean, JsonError] is res: JsonMapper():deserializeInto(
			text: raw,
			target: :,
			options: JsonMapOptions(strict: false)
		);
		local String is errMsg: '';
		match res when [
			Result:Ok: local Function of Void(Boolean is _v){},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				errMsg: e:description;
			}
		]
		if { errMsg != '' } then {
			errorMessage: "Manifest '{{path}}': {{errMsg}}";
			ok: false;
			return :;
		}
		if { output == '' } then { output: "bin/{{name}}"; }
		ok: source != '';
		if { !ok } then { errorMessage: "Manifest '{{path}}' is missing 'source'"; }
		return :;
	}
}
