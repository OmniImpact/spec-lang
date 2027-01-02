#! Package base:data
#! Manifest, environment (`SPEC_HOME`), and installed toolchain path resolver.

## Resolves Spec toolchain directories (`stdlibDir`, `specunitDir`, `compilerDir`, `binDir`)
## in deterministic order: project manifest `sourceDirs` -> `SPEC_HOME` -> `~/.config/spec/toolchain.json`.
Class is ToolchainConfig{
	replace [String] is namespace: ['base', 'data'];

	replace [[String]] is using: [
		['base', 'core', Result],
		['base', 'data', [AppConfig, as Json()]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Path(), as Process()]]
	];

	String is binDir: '';
	String is stdlibDir: '';
	String is specunitDir: '';
	String is compilerDir: '';
	String is toolingDir: '';
	String is pluginlibDir: '';
	String is agenticDir: '';

	## Returns the path to the installed `toolchain.json` config file.
	held Function of String is configPath(){
		return AppConfig(appName: 'spec', fileName: 'toolchain.json'):path();
	}

	## Returns `true` when [dir] contains the Spec standard library root.
	held Function of Boolean is isStdlibDir(String is dir){
		return dir != '' && File:fileExists(path: "{{dir}}/base/core/Any.spec");
	}

	## Returns `true` when [dir] contains the `SpecUnit` test framework sources.
	held Function of Boolean is isSpecUnitDir(String is dir){
		return dir != '' && File:fileExists(path: "{{dir}}/SpecUnitTest.spec");
	}

	## Returns `true` when [dir] contains the Spec compiler sources.
	held Function of Boolean is isCompilerDir(String is dir){
		return dir != '' && File:fileExists(path: "{{dir}}/base/compiler/driver/Driver.spec");
	}

	## Returns `true` when [dir] contains the `base:tooling` sources.
	held Function of Boolean is isToolingDir(String is dir){
		return dir != '' && File:fileExists(path: "{{dir}}/base/tooling/unit/SpecUnitProtocol.spec");
	}

	## Returns `true` when [dir] contains the `pluginlib/` root directory.
	held Function of Boolean is isPluginlibDir(String is dir){
		return dir != '' && Dir:isDir(path: dir) &&
			(Dir:isDir(path: "{{dir}}/stb_image/src") || Dir:isDir(path: "{{dir}}/ffmpeg/src"));
	}

	## Returns `true` when [dir] contains the Spec agentic reference documents (`AGENTS.md`, `KNOWLEDGE-SPEC.md`).
	held Function of Boolean is isAgenticDir(String is dir){
		return dir != '' && File:fileExists(path: "{{dir}}/AGENTS.md") && File:fileExists(path: "{{dir}}/KNOWLEDGE-SPEC.md");
	}

	## Returns `true` when [sourceDirs] already includes a `stdlib/src` directory.
	held Function of Boolean is hasStdlibDir(Array of String is sourceDirs){
		local Boolean is found: false;
		each sourceDirs { (String is d)
			if { ToolchainConfig:isStdlibDir(dir: d) } then { found: true; }
		}
		return found;
	}

	## Returns `true` when [sourceDirs] already includes a `specunit` source directory.
	held Function of Boolean is hasSpecUnitDir(Array of String is sourceDirs){
		local Boolean is found: false;
		each sourceDirs { (String is d)
			if { ToolchainConfig:isSpecUnitDir(dir: d) } then { found: true; }
		}
		return found;
	}

	## Loads toolchain paths from `SPEC_HOME` (if set) and `toolchain.json`.
	held Function of ToolchainConfig is load(){
		local ToolchainConfig is cfg: ();
		local Map of Any is raw: AppConfig(appName: 'spec', fileName: 'toolchain.json'):loadMap();
		cfg:binDir: raw:getString(key: 'binDir');
		cfg:stdlibDir: raw:getString(key: 'stdlibDir');
		cfg:specunitDir: raw:getString(key: 'specunitDir');
		cfg:compilerDir: raw:getString(key: 'compilerDir');
		cfg:toolingDir: raw:getString(key: 'toolingDir');
		cfg:pluginlibDir: raw:getString(key: 'pluginlibDir');
		cfg:agenticDir: raw:getString(key: 'agenticDir');

		local String is specHome: Process:getEnv(key: 'SPEC_HOME', default: ''):trim();
		if { specHome != '' } then {
			local String is envStdlib: Path:join(a: specHome, b: 'stdlib/src');
			if { ToolchainConfig:isStdlibDir(dir: envStdlib) } then { cfg:stdlibDir: envStdlib; }

			local String is envUnitA: Path:join(a: specHome, b: 'specunit/src');
			local String is envUnitB: Path:join(a: specHome, b: 'utilities/specunit/src');
			if { ToolchainConfig:isSpecUnitDir(dir: envUnitA) } then {
				cfg:specunitDir: envUnitA;
			} else if { ToolchainConfig:isSpecUnitDir(dir: envUnitB) } then {
				cfg:specunitDir: envUnitB;
			}

			local String is envComp: Path:join(a: specHome, b: 'compiler/src');
			if { ToolchainConfig:isCompilerDir(dir: envComp) } then { cfg:compilerDir: envComp; }

			local String is envTool: Path:join(a: specHome, b: 'tooling/src');
			if { ToolchainConfig:isToolingDir(dir: envTool) } then { cfg:toolingDir: envTool; }

			local String is envPlugin: Path:join(a: specHome, b: 'pluginlib');
			if { ToolchainConfig:isPluginlibDir(dir: envPlugin) } then { cfg:pluginlibDir: envPlugin; }

			local String is envAgentic: Path:join(a: specHome, b: 'agentic');
			if { ToolchainConfig:isAgenticDir(dir: envAgentic) } then {
				cfg:agenticDir: envAgentic;
			} else if { ToolchainConfig:isAgenticDir(dir: specHome) } then {
				cfg:agenticDir: specHome;
			}

			local String is envBin: Path:join(a: specHome, b: 'bin');
			if { Dir:isDir(path: envBin) } then { cfg:binDir: envBin; }
		}
		return cfg;
	}

	## Persists this configuration to `toolchain.json`.
	Function is save(){
		local Map of Any is obj: Map();
		obj['binDir']: binDir;
		obj['stdlibDir']: stdlibDir;
		obj['specunitDir']: specunitDir;
		obj['compilerDir']: compilerDir;
		obj['toolingDir']: toolingDir;
		obj['pluginlibDir']: pluginlibDir;
		obj['agenticDir']: agenticDir;
		AppConfig(appName: 'spec', fileName: 'toolchain.json'):saveMap(obj: obj);
	}

	local held Function of String is resolveRelative(String is baseDir, String is relPath){
		if { relPath == '' } then { return ''; }
		if { Path:isAbsolute(path: relPath) || baseDir == '' } then { return relPath; }
		return Path:normalize(path: Path:join(a: baseDir, b: relPath));
	}

	## Finds the build manifest JSON path inside [projectDir] (checking `specbuild.json`,
	## `<dirName>.json`, or the first `*.json` containing `"source"` or `"sourceDirs"`).
	held Function of String is findManifestInDir(String is projectDir){
		if { projectDir == '' || !Dir:isDir(path: projectDir) } then { return ''; }
		local String is sb: Path:join(a: projectDir, b: 'specbuild.json');
		if { File:fileExists(path: sb) } then { return sb; }
		local String is baseName: Path:basename(path: projectDir);
		if { baseName != '' && baseName != '.' } then {
			local String is named: Path:join(a: projectDir, b: "{{baseName}}.json");
			if { File:fileExists(path: named) } then { return named; }
		}
		local String is found: '';
		local Array of String is entries: Dir:dirList(path: projectDir);
		each entries { (String is name)
			if { found == '' && name:endsWith(suffix: '.json') } then {
				local String is cand: Path:join(a: projectDir, b: name);
				local String is raw: File:fileReadResult(path: cand):unwrapOr(default: '');
				if { raw:contains(needle: '"sourceDirs"') || raw:contains(needle: '"source"') } then {
					found: cand;
				}
			}
		}
		return found;
	}

	## Extracts resolved `sourceDirs` from the manifest in [projectDir], if present.
	held Function of Array of String is manifestSourceDirs(String is projectDir){
		local Array of String is out: Array();
		local String is manifestPath: ToolchainConfig:findManifestInDir(projectDir: projectDir);
		if { manifestPath == '' } then { return out; }
		local String is raw: File:fileReadResult(path: manifestPath):unwrapOr(default: '');
		if { raw == '' } then { return out; }
		local String is baseDir: Path:dirname(path: manifestPath);
		match Json:parseMapResult(text: raw) when [
			Result:Ok: local Function(Map of Any is m){
				local [String] is dirKeys: ['sourceDirs', 'libDirs'];
				each dirKeys { (String is dk)
					local Any is dirsRaw: m[dk];
					if { dirsRaw is Array } then {
						local Array of Any is arr: dirsRaw as Array;
						each arr { (Any is item)
							local String is s: (item as String):trim();
							if { s != '' } then {
								out:add(item: ToolchainConfig:resolveRelative(baseDir: baseDir, relPath: s));
							}
						}
					}
				}
			}
		] default {}
		return out;
	}

	## Resolves the `stdlib/src` directory for [projectDir] (manifest -> `SPEC_HOME` -> `toolchain.json`).
	held Function of String is resolveStdlibDir(String is projectDir: ''){
		local Array of String is mDirs: ToolchainConfig:manifestSourceDirs(projectDir: projectDir);
		local String is found: '';
		each mDirs { (String is d)
			if { found == '' && ToolchainConfig:isStdlibDir(dir: d) } then { found: d; }
		}
		if { found != '' } then { return found; }
		local ToolchainConfig is cfg: ToolchainConfig:load();
		if { ToolchainConfig:isStdlibDir(dir: cfg:stdlibDir) } then { return cfg:stdlibDir; }
		return '';
	}

	## Resolves the `specunit` source directory for [projectDir] (manifest -> `SPEC_HOME` -> `toolchain.json`).
	held Function of String is resolveSpecUnitDir(String is projectDir: ''){
		local Array of String is mDirs: ToolchainConfig:manifestSourceDirs(projectDir: projectDir);
		local String is found: '';
		each mDirs { (String is d)
			if { found == '' && ToolchainConfig:isSpecUnitDir(dir: d) } then { found: d; }
		}
		if { found != '' } then { return found; }
		local ToolchainConfig is cfg: ToolchainConfig:load();
		if { ToolchainConfig:isSpecUnitDir(dir: cfg:specunitDir) } then { return cfg:specunitDir; }
		return '';
	}

	## Resolves the `compiler/src` directory for [projectDir] (manifest -> `SPEC_HOME` -> `toolchain.json`).
	held Function of String is resolveCompilerDir(String is projectDir: ''){
		local Array of String is mDirs: ToolchainConfig:manifestSourceDirs(projectDir: projectDir);
		local String is found: '';
		each mDirs { (String is d)
			if { found == '' && ToolchainConfig:isCompilerDir(dir: d) } then { found: d; }
		}
		if { found != '' } then { return found; }
		local ToolchainConfig is cfg: ToolchainConfig:load();
		if { ToolchainConfig:isCompilerDir(dir: cfg:compilerDir) } then { return cfg:compilerDir; }
		return '';
	}

	## Resolves the `tooling/src` directory for [projectDir] (manifest -> `SPEC_HOME` -> `toolchain.json`).
	held Function of String is resolveToolingDir(String is projectDir: ''){
		local Array of String is mDirs: ToolchainConfig:manifestSourceDirs(projectDir: projectDir);
		local String is found: '';
		each mDirs { (String is d)
			if { found == '' && ToolchainConfig:isToolingDir(dir: d) } then { found: d; }
		}
		if { found != '' } then { return found; }
		local ToolchainConfig is cfg: ToolchainConfig:load();
		if { ToolchainConfig:isToolingDir(dir: cfg:toolingDir) } then { return cfg:toolingDir; }
		return '';
	}

	## Resolves the `pluginlib` root directory (`SPEC_HOME` -> `toolchain.json`).
	held Function of String is resolvePluginlibDir(){
		local ToolchainConfig is cfg: ToolchainConfig:load();
		if { ToolchainConfig:isPluginlibDir(dir: cfg:pluginlibDir) } then { return cfg:pluginlibDir; }
		return '';
	}

	## Resolves the agentic reference documents directory (`SPEC_HOME` -> `toolchain.json`).
	held Function of String is resolveAgenticDir(){
		local ToolchainConfig is cfg: ToolchainConfig:load();
		if { ToolchainConfig:isAgenticDir(dir: cfg:agenticDir) } then { return cfg:agenticDir; }
		return '';
	}
}
