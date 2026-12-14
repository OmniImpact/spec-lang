#! Package specbuild:util
#! Path, manifest, and toolchain binary resolution utilities for [SpecBuild].

Class is BuildPaths{
	replace [String] is namespace: ['specbuild', 'util'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', [JsonError, JsonMapOptions, JsonMapper, ToolchainConfig]],
		['base', 'struct', Array],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Uri()],
		['specbuild', 'model', BuildManifest]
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

	local Function of String is resolveToolBin(String is custom, String is envKey, String is toolName){
		if { custom != '' && fileExists(path: custom) } then { return custom; }
		if { envKey != '' } then {
			local String is envBin: Process:getEnv(key: envKey, default: '');
			if { envBin != '' && fileExists(path: envBin) } then { return envBin; }
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: "{{exeDir}}/{{toolName}}") } then { return "{{exeDir}}/{{toolName}}"; }
		if { exeDir != '' && fileExists(path: "{{exeDir}}/{{toolName}}.exe") } then { return "{{exeDir}}/{{toolName}}.exe"; }
		if { fileExists(path: "bin/{{toolName}}") } then { return "bin/{{toolName}}"; }
		if { fileExists(path: "bin/{{toolName}}.exe") } then { return "bin/{{toolName}}.exe"; }
		local String is cfgBin: ToolchainConfig:load():binDir;
		if { cfgBin != '' && fileExists(path: "{{cfgBin}}/{{toolName}}") } then { return "{{cfgBin}}/{{toolName}}"; }
		if { cfgBin != '' && fileExists(path: "{{cfgBin}}/{{toolName}}.exe") } then { return "{{cfgBin}}/{{toolName}}.exe"; }
		return toolName;
	}

	## Resolves the `spec` compiler binary path.
	Function of String is resolveCompiler(String is custom){
		return resolveToolBin(custom: custom, envKey: 'SPEC_BIN', toolName: 'spec');
	}

	## Resolves the `specunit` test runner binary path.
	Function of String is resolveRunner(String is custom){
		return resolveToolBin(custom: custom, envKey: '', toolName: 'specunit');
	}

	## Resolves the `speclint` linter binary path.
	Function of String is resolveLinter(String is custom){
		return resolveToolBin(custom: custom, envKey: '', toolName: 'speclint');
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
			if { entry:endsWith(suffix: '.json') && !entry:startsWith(prefix: '.') && entry != 'cli.json' } then {
				local String is cand: if({ dir == '.' }, { entry }, { "{{dir}}/{{entry}}" });
				local String is raw: File:fileReadResult(path: cand):unwrapOr(default: '');
				if { raw:contains(needle: '"source"') } then {
					found: cand;
					count: count + 1;
				}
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

	## Deterministically deserializes the JSON build manifest at [configPath] into [BuildManifest],
	## surfacing strict unknown-key warnings and exiting with status 1 on syntax or type errors.
	Function of BuildManifest is loadManifest(String is configPath){
		local String is rawText: fileRead(path: configPath, default: '');
		local BuildManifest is manifest: ();
		local JsonMapOptions is opts: (
			strict: true,
			failOnStrictViolation: false,
			onStrictViolation: local Function(String is _path, String is _key, String is msg){
				Stderr:line("[specbuild] Warning ({{configPath}}): {{msg}}");
			}
		);
		local Result[Boolean, JsonError] is res: JsonMapper():deserializeInto(text: rawText, target: manifest, options: opts);
		local String is errMsg: '';
		match res when [
			Result:Ok: local Function of Void(Boolean is _ok){},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				errMsg: e:description;
			}
		]
		if { errMsg != '' } then {
			Stderr:line("[specbuild] Error: Invalid manifest {{configPath}}: {{errMsg}}");
			Process:exit(status: 1);
		}
		return manifest;
	}
}
