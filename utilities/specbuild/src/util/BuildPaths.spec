#! Package specbuild:util
#! Path, manifest, and toolchain binary resolution utilities for [SpecBuild].

Class is BuildPaths{
	replace [String] is namespace: ['specbuild', 'util'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', JsonError],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Uri()]
	];

	## Directory portion of a file path ('' when the path has no slash).
	Function of String is dirOf(String is path){
		local String is dp: Uri:fromFilePath(filePath: path):dirPath();
		return Uri:fromFilePath(filePath: dp):toFilePath();
	}

	## Resolves [relPath] relative to [baseDir].
	Function of String is resolvePath(String is baseDir, String is relPath){
		if { relPath == '' } then { return ''; }
		local Uri is relUri: Uri:fromFilePath(filePath: relPath);
		if { relUri:isAbsolute() } then { return relUri:toFilePath(); }
		if { baseDir == '' || baseDir == '.' } then { return relUri:toFilePath(); }
		local Uri is baseUri: Uri:fromFilePath(filePath: baseDir . '/dummy');
		return baseUri:resolve(relativePath: relPath):toFilePath();
	}

	## Resolves the `spec` compiler binary path.
	Function of String is resolveCompiler(String is custom){
		if { custom != '' && fileExists(path: custom) } then { return custom; }
		local String is envBin: Process:getEnv(key: 'SPEC_BIN', default: '');
		if { envBin != '' && fileExists(path: envBin) } then { return envBin; }
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/spec') } then { return exeDir . '/spec'; }
		if { exeDir != '' && fileExists(path: exeDir . '/spec.exe') } then { return exeDir . '/spec.exe'; }
		if { fileExists(path: 'bin/spec') } then { return 'bin/spec'; }
		if { fileExists(path: 'bin/spec.exe') } then { return 'bin/spec.exe'; }
		return 'spec';
	}

	## Resolves the `specunit` test runner binary path.
	Function of String is resolveRunner(String is custom){
		if { custom != '' && fileExists(path: custom) } then { return custom; }
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/specunit') } then { return exeDir . '/specunit'; }
		if { exeDir != '' && fileExists(path: exeDir . '/specunit.exe') } then { return exeDir . '/specunit.exe'; }
		if { fileExists(path: 'bin/specunit') } then { return 'bin/specunit'; }
		if { fileExists(path: 'bin/specunit.exe') } then { return 'bin/specunit.exe'; }
		return 'specunit';
	}

	## Resolves the `speclint` linter binary path.
	Function of String is resolveLinter(String is custom){
		if { custom != '' && fileExists(path: custom) } then { return custom; }
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/speclint') } then { return exeDir . '/speclint'; }
		if { exeDir != '' && fileExists(path: exeDir . '/speclint.exe') } then { return exeDir . '/speclint.exe'; }
		if { fileExists(path: 'bin/speclint') } then { return 'bin/speclint'; }
		if { fileExists(path: 'bin/speclint.exe') } then { return 'bin/speclint.exe'; }
		return 'speclint';
	}

	## Resolves the project manifest inside [dir]: `<dirname>.json`, single `*.json`, or `specbuild.json`.
	Function of String is resolveDirManifest(String is dir){
		if { dir != '.' } then {
			local String is cleanDir: dir;
			if { cleanDir:endsWith(suffix: '/') && cleanDir:length() > 1 } then {
				cleanDir: cleanDir:substring(start: 0, end: cleanDir:length() - 1);
			}
			local Array of String is parts: cleanDir:split(delimiter: '/');
			local String is baseName: parts:get(index: parts:length() - 1, default: '');
			local String is named: "{{cleanDir}}/{{baseName}}.json";
			if { baseName != '' && fileExists(path: named) } then { return named; }
		}
		local String is fallback: if({ dir == '.' }, { 'specbuild.json' }, { "{{dir}}/specbuild.json" });
		if { fileExists(path: fallback) } then { return fallback; }
		local String is found: '';
		local Int is count: 0;
		Dir:dirList(path: dir):each(action: local Function(String is entry){
			if { entry:endsWith(suffix: '.json') && !entry:startsWith(prefix: '.') } then {
				found: if({ dir == '.' }, { entry }, { "{{dir}}/{{entry}}" });
				count: count + 1;
			}
		});
		if { count == 1 } then { return found; }
		return fallback;
	}

	## Resolves [rawConfigPath] (file, directory, or default) or exits with status 1 if not found.
	Function of String is resolveConfigPath(String is rawConfigPath){
		local String is configPath: rawConfigPath;
		if { configPath == '' } then {
			configPath: resolveDirManifest(dir: '.');
		} else {
			if { Dir:dirList(path: configPath):length() > 0 } then {
				configPath: resolveDirManifest(dir: configPath);
			}
		}
		if { !fileExists(path: configPath) } then {
			if { fileExists(path: "{{configPath}}.json") } then {
				configPath: "{{configPath}}.json";
			} else {
				Stderr:line("[specbuild] Error: Configuration file not found: {{configPath}}");
				Process:exit(status: 1);
			}
		}
		return configPath;
	}

	## Parses the JSON build manifest at [configPath], exiting with status 1 on parse error.
	Function of Map of Any is loadConfig(String is configPath){
		local String is rawText: fileRead(path: configPath, default: '');
		local Result[Map of Any, JsonError] is cfgR: Json:parseMapResult(text: rawText);
		local String is parseMsg: '';
		local Map of Any is cfg: Map();
		match cfgR when [
			Result:Ok: local Function of Void(Map of Any is v){
				cfg: v;
			},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				parseMsg: e:description;
			}
		]
		if { parseMsg != '' } then {
			Stderr:line("[specbuild] Error: Failed to parse {{configPath}}: {{parseMsg}}");
			Process:exit(status: 1);
		}
		if { !rawText:trim():startsWith(prefix: '{') } then {
			Stderr:line("[specbuild] Error: Configuration root in {{configPath}} must be a JSON object");
			Process:exit(status: 1);
		}
		return cfg;
	}
}
