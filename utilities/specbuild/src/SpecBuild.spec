#! Package specbuild
#! The SpecBuild orchestrator: manifest-driven project compilation and management.
##
## Reads a specbuild.json manifest, validates source directories, entrypoint source,
## and build flags, and coordinates compiler invocations, test execution, and
## linting. All paths (source, sourceDirs, output) are resolved relative to the
## build configuration file.
##
## Usage:
##   specbuild [manifest.json] [command] [options]
##   specbuild [command] [-c <manifest.json>]
##
## Commands:
##   build    Compile target binary (default)
##   run      Compile target binary and execute it
##   install  Compile target binary and install to user desktop/bin
##   test     Execute project unit tests via runner
##   lint     Run speclint over project source directories
##   clean    Remove compiled output binary
##   help     Display usage instructions

Class is SpecBuild{
	replace [String] is namespace: ['specbuild'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoColor]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'core', Result],
		['base', 'core', SpecError],
		['base', 'data', JsonError],
		['base', 'sys', [Bundle]],
		['base', 'data', as Json()],
		['base', 'struct', [Array, List, Map]],
		['base', 'fabric', 'svg', [SvgRenderer, SvgBitmap]],
		['base', 'sys', as Mem()],
		['base', 'sys', as Output()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Introspection()],
		['base', 'sys', as Uri()],
		['base', 'iterator']
	];

	## Directory portion of a file path ('' when the path has no slash).
	Function of String is dirOf(String is path){
		local String is dp: Uri:fromFilePath(filePath: path):dirPath();
		return Uri:fromFilePath(filePath: dp):toFilePath();
	}

	## Resolves a path relative to the configuration file's directory.
	Function of String is resolvePath(String is baseDir, String is relPath){
		if { relPath == '' } then {
			return '';
		}
		local Uri is relUri: Uri:fromFilePath(filePath: relPath);
		if { relUri:isAbsolute() } then {
			return relUri:toFilePath();
		}
		if { baseDir == '' || baseDir == '.' } then {
			return relUri:toFilePath();
		}
		local Uri is baseUri: Uri:fromFilePath(filePath: baseDir . '/dummy');
		return baseUri:resolve(relativePath: relPath):toFilePath();
	}
	Function of String is resolveCompiler(String is custom){
		if { custom != '' && fileExists(path: custom) } then {
			return custom;
		}
		local String is envBin: Process:getEnv(key: 'SPEC_BIN', default: '');
		if { envBin != '' && fileExists(path: envBin) } then {
			return envBin;
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/spec') } then {
			return exeDir . '/spec';
		}
		if { exeDir != '' && fileExists(path: exeDir . '/spec.exe') } then {
			return exeDir . '/spec.exe';
		}
		if { fileExists(path: 'bin/spec') } then {
			return 'bin/spec';
		}
		if { fileExists(path: 'bin/spec.exe') } then {
			return 'bin/spec.exe';
		}
		return 'spec';
	}

	Function of String is resolveRunner(String is custom){
		if { custom != '' && fileExists(path: custom) } then {
			return custom;
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/specunit') } then {
			return exeDir . '/specunit';
		}
		if { exeDir != '' && fileExists(path: exeDir . '/specunit.exe') } then {
			return exeDir . '/specunit.exe';
		}
		if { fileExists(path: 'bin/specunit') } then {
			return 'bin/specunit';
		}
		if { fileExists(path: 'bin/specunit.exe') } then {
			return 'bin/specunit.exe';
		}
		return 'specunit';
	}

	Function of String is resolveLinter(String is custom){
		if { custom != '' && fileExists(path: custom) } then {
			return custom;
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/speclint') } then {
			return exeDir . '/speclint';
		}
		if { exeDir != '' && fileExists(path: exeDir . '/speclint.exe') } then {
			return exeDir . '/speclint.exe';
		}
		if { fileExists(path: 'bin/speclint') } then {
			return 'bin/speclint';
		}
		if { fileExists(path: 'bin/speclint.exe') } then {
			return 'bin/speclint.exe';
		}
		return 'speclint';
	}

	local Function is collectBundleEntry(String is srcPath, String is destPath, Array of String is dests, Array of String is payloads){
		if { !Dir:isDir(path: srcPath) && fileExists(path: srcPath) } then {
			dests:add(item: destPath);
			payloads:add(item: File:fileReadResult(path: srcPath):unwrapOr(default: ''));
			return;
		}
		local Array of String is children: Dir:dirList(path: srcPath);
		local Int is i: 0;
		while { i < children:length() } {
			local String is childName: children:get(index: i);
			local String is childSrc: "{{srcPath}}/{{childName}}";
			local String is childDest: if({ destPath == '' }, { childName }, { "{{destPath}}/{{childName}}" });
			collectBundleEntry(srcPath: childSrc, destPath: childDest, dests: dests, payloads: payloads);
			i: i + 1;
		}
	}

	local Function of String is injectCliMetadata(String is rawJson, String is appName, String is appVersion, String is appDescription){
		if { rawJson:trim() == '' } then { return rawJson; }
		local Map of Any is root: Json:parseObjectText(text: rawJson);
		local String is finalName: if({ appName != '' }, { appName }, { Json:getString(obj: root, key: 'name') });
		local String is finalVer: if({ appVersion != '' }, { appVersion }, { Json:getString(obj: root, key: 'version') });
		local String is finalDesc: if({ appDescription != '' }, { appDescription }, { Json:getString(obj: root, key: 'description') });
		local String is usage: Json:getString(obj: root, key: 'usage');
		local Array of Any is optsArr: Json:getArray(obj: root, key: 'options');

		local String is out: '{"name":"' . Json:escapeString(str: finalName) . '"'
			. ',"version":"' . Json:escapeString(str: finalVer) . '"'
			. ',"description":"' . Json:escapeString(str: finalDesc) . '"';
		if { usage != '' } then {
			out: out . ',"usage":"' . Json:escapeString(str: usage) . '"';
		}
		out: out . ',"options":[';
		local Array of String is optParts: Array();
		local Int is oi: 0;
		while { oi < optsArr:length() } {
			if { oi > 0 } then { optParts:add(item: ','); }
			local Map of Any is o: Json:getObjectAt(arr: optsArr, index: oi);
			local String is oShort: Json:getString(obj: o, key: 'short');
			local String is oLong: Json:getString(obj: o, key: 'long');
			local String is oType: Json:getString(obj: o, key: 'type', default: 'string');
			local String is oDef: Json:getString(obj: o, key: 'default');
			local String is oArg: Json:getString(obj: o, key: 'arg');
			local String is oDesc: Json:getString(obj: o, key: 'description');
			local Boolean is oReq: Json:getBool(obj: o, key: 'required', default: false);
			optParts:add(item: '{"short":"' . Json:escapeString(str: oShort) . '"'
				. ',"long":"' . Json:escapeString(str: oLong) . '"'
				. ',"type":"' . Json:escapeString(str: oType) . '"'
				. ',"default":"' . Json:escapeString(str: oDef) . '"'
				. ',"arg":"' . Json:escapeString(str: oArg) . '"'
				. ',"description":"' . Json:escapeString(str: oDesc) . '"'
				. ',"required":' . if({ oReq }, { 'true' }, { 'false' }) . '}');
			oi: oi + 1;
		}
		out: out . optParts:join(separator: '') . ']}';
		return out;
	}

	local Function of String is buildBundleBlob(
		String is configDir,
		Array is bundledCfg,
		String is appName,
		String is appVersion,
		String is appDescription,
		Boolean is physicalPixelDimensions,
		CleoSection is bSec
	){
		local Array of String is dests: Array();
		local Array of String is payloads: Array();
		local Boolean is hasCliJson: false;
		local Int is i: 0;
		while { i < bundledCfg:length() } {
			local Map is entry: Json:getObjectAt(arr: bundledCfg, index: i);
			local String is src: Json:getString(obj: entry, key: 'src', default: Json:getString(obj: entry, key: 'source'));
			local String is dest: Json:getString(obj: entry, key: 'dest', default: Json:getString(obj: entry, key: 'destination', default: src));
			if { src != '' } then {
				local String is resolvedSrc: :resolvePath(baseDir: configDir, relPath: src);
				local Int is before: dests:length();
				collectBundleEntry(srcPath: resolvedSrc, destPath: dest, dests: dests, payloads: payloads);
				if { dests:length() == before } then {
					bSec:addLine(text: "Bundle path not found: {{resolvedSrc}}", color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
					Process:exit(status: 1);
				}
				if { dest == 'cli.json' || dest:endsWith(suffix: '/cli.json') } then {
					hasCliJson: true;
				}
			}
			i: i + 1;
		}
		if { !hasCliJson } then {
			local String is autoCli: :resolvePath(baseDir: configDir, relPath: 'cli.json');
			if { fileExists(path: autoCli) } then {
				collectBundleEntry(srcPath: autoCli, destPath: 'cli.json', dests: dests, payloads: payloads);
			}
		}
		if { physicalPixelDimensions } then {
			dests:add(item: '.specbuild/config.json');
			payloads:add(item: '{"physicalPixelDimensions":true}');
		}
		if { dests:length() == 0 } then { return ''; }
		local Int is pi: 0;
		while { pi < dests:length() } {
			local String is dPath: dests:get(index: pi, default: '');
			if { dPath == 'cli.json' || dPath:endsWith(suffix: '/cli.json') } then {
				local String is updated: injectCliMetadata(
					rawJson: payloads:get(index: pi, default: ''),
					appName: appName,
					appVersion: appVersion,
					appDescription: appDescription
				);
				payloads:set(index: pi, item: updated);
			}
			pi: pi + 1;
		}
		local String is blob: Bundle(autoLoad: false):pack(destPaths: dests, payloads: payloads);
		bSec:addLine(text: "Bundled {{dests:length()}} asset(s)", color: CleoColor:ansi(code: 250), rightText: 'SPECBNDL');
		return blob;
	}

	local Function is appendBundleBlob(String is output, String is blob, CleoSection is bSec){
		if { blob == '' } then { return; }
		local Boolean is ok: File:fileAppendResult(path: output, content: blob):isOk();
		if { !ok } then {
			bSec:addLine(text: "Failed to append bundle to {{output}}", color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
			Process:exit(status: 1);
		}
	}

	Function is printHelp() {
		Output:line('SpecBuild - Project Build Orchestrator (Spec 0.1 Alpha)');
		Output:line('');
		Output:line('Usage:');
		Output:line('  specbuild [manifest.json] [command] [options]');
		Output:line('  specbuild [command] [-c <manifest.json>]');
		Output:line('');
		Output:line('Commands:');
		Output:line('  build    Compile target binary (default)');
		Output:line('  run      Compile target binary and execute it');
		Output:line('  bundle   Compile and package distributable macOS .dmg (or --zip)');
		Output:line('  install  Compile target binary and install to user desktop/bin');
		Output:line('  test     Execute project unit tests via runner');
		Output:line('  lint     Run speclint over project source directories');
		Output:line('  clean    Remove compiled output binary');
		Output:line('  help     Display usage instructions');
		Output:line('');
		Output:line('Options:');
		Output:line('  -c, --config <file.json>   Path to build manifest (default: <project>.json or specbuild.json)');
		Output:line('  --bundle [dmg|zip]         Package macOS .app into a distributable .dmg (default) or .zip');
		Output:line('  --dmg / --zip              Shorthand for --bundle dmg / --bundle zip');
		Output:line('  --release, --prod          Build with -O2 optimization for production (default: debug -O0)');
		Output:line('  --debug                    Force debug -O0 build');
		Output:line('  -v, --verbose              Display detailed compiler commands');
		Output:line('  -h, --help                 Display this help message');
	}

	## Resolves the project manifest inside [dir]: checks `<dirname>.json`,
	## then a single `*.json` file in [dir], falling back to `specbuild.json`.
	Function of String is resolveDirManifest(String is dir){
		if { dir != '.' } then {
			local String is cleanDir: dir;
			if { cleanDir:endsWith(suffix: '/') && cleanDir:length() > 1 } then {
				cleanDir: cleanDir:substring(start: 0, end: cleanDir:length() - 1);
			}
			local Array of String is parts: cleanDir:split(delimiter: '/');
			local String is baseName: parts:get(index: parts:length() - 1, default: '');
			local String is named: "{{cleanDir}}/{{baseName}}.json";
			if { baseName != '' && fileExists(path: named) } then {
				return named;
			}
		}
		local String is fallback: if({ dir == '.' }, { 'specbuild.json' }, { "{{dir}}/specbuild.json" });
		if { fileExists(path: fallback) } then {
			return fallback;
		}
		local String is found: '';
		local Int is count: 0;
		Dir:dirList(path: dir):each(action: local Function(String is entry){
			if { entry:endsWith(suffix: '.json') && !entry:startsWith(prefix: '.') } then {
				found: if({ dir == '.' }, { entry }, { "{{dir}}/{{entry}}" });
				count: count + 1;
			}
		});
		if { count == 1 } then {
			return found;
		}
		return fallback;
	}

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();

		local String is configPath: cli:getString(name: 'config');
		local String is command: 'build';
		local Boolean is verbose: cli:getBool(name: 'verbose');

		local Array of String is pos: cli:positionals();
		local String is pos0: pos:get(index: 0, default: '');
		local String is pos1: pos:get(index: 1, default: '');

		if { pos0 != '' } then {
			if { pos0:endsWith(suffix: '.json') } then {
				if { configPath == '' } then {
					configPath: pos0;
				}
				if { pos1 != '' } then {
					command: pos1;
				}
			} else {
				if { :isKnownCommand(cmd: pos0) } then {
					command: pos0;
					if { pos1 != '' && pos1:endsWith(suffix: '.json') && configPath == '' } then {
						configPath: pos1;
					}
				} else {
					if { configPath == '' } then {
						configPath: pos0;
					}
					if { pos1 != '' } then {
						command: pos1;
					}
				}
			}
		}

		if { command == 'help' } then {
			:printHelp();
			Process:exit(status: 0);
		}

		configPath: :resolveConfigPath(rawConfigPath: configPath);
		local Map of Any is cfg: :loadConfig(configPath: configPath);

		local String is name: Json:getString(obj: cfg, key: 'name', default: 'app');
		local String is rawOutput: Json:getString(obj: cfg, key: 'output');
		local Array is sourceDirs: Json:getArray(obj: cfg, key: 'sourceDirs');
		if { sourceDirs:length() == 0 } then {
			sourceDirs: Json:getArray(obj: cfg, key: 'source_dirs');
		}
		local Map is testsCfg: Json:getObject(obj: cfg, key: 'tests');

		local String is configDir: :dirOf(path: configPath);
		local String is output: :resolvePath(baseDir: configDir, relPath: rawOutput);

		local String is rawCompiler: Json:getString(obj: cfg, key: 'compiler');
		local String is customCompiler: '';
		if { rawCompiler != '' } then {
			customCompiler: :resolvePath(baseDir: configDir, relPath: rawCompiler);
		}
		local String is rawLinter: Json:getString(obj: cfg, key: 'linter');
		local String is customLinter: '';
		if { rawLinter != '' } then {
			customLinter: :resolvePath(baseDir: configDir, relPath: rawLinter);
		}

		if { command == 'clean' } then {
			:runCleanCommand(output: output, configDir: configDir, name: name);
			return;
		}
		if { command == 'lint' } then {
			:runLintCommand(name: name, configDir: configDir, customLinter: customLinter, sourceDirs: sourceDirs);
			return;
		}
		if { command == 'test' } then {
			:runTestCommand(name: name, configDir: configDir, customCompiler: customCompiler, sourceDirs: sourceDirs, testsCfg: testsCfg);
			return;
		}

		:runBuildFlow(
			cli: cli,
			args: args,
			command: command,
			verbose: verbose,
			configPath: configPath,
			configDir: configDir,
			cfg: cfg,
			name: name,
			output: output,
			sourceDirs: sourceDirs,
			customCompiler: customCompiler
		);
	}

	local Function of Boolean is isKnownCommand(String is cmd){
		return cmd == 'build' || cmd == 'run' || cmd == 'bundle' || cmd == 'install'
			|| cmd == 'test' || cmd == 'clean' || cmd == 'lint' || cmd == 'help';
	}

	local Function of String is resolveConfigPath(String is rawConfigPath){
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

	local Function of Map of Any is loadConfig(String is configPath){
		local String is rawText: fileRead(path: configPath, default: '');
		local Result[Map of Any, JsonError] is cfgR: Json:parseMapResult(text: rawText);
		local String is parseMsg: '';
		match cfgR when [
			Result:Ok: local Function of Void(Map of Any is v){
			},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				parseMsg: e:description;
			}
		]
		if { parseMsg != '' } then {
			Stderr:line("[specbuild] Error: Failed to parse {{configPath}}: {{parseMsg}}");
			Process:exit(status: 1);
		}
		local Map of Any is cfg: Map();
		match cfgR when [
			Result:Ok: local Function of Void(Map of Any is v){
				cfg: v;
			},
			Result:Err: local Function of Void(SpecError of JsonError is e){
			}
		]

		if { !rawText:trim():startsWith(prefix: '{') } then {
			Stderr:line("[specbuild] Error: Configuration root in {{configPath}} must be a JSON object");
			Process:exit(status: 1);
		}
		return cfg;
	}

	local Function is runCleanCommand(String is output, String is configDir, String is name){
		local String is target: output;
		if { target == '' } then {
			target: :resolvePath(baseDir: configDir, relPath: 'bin/' . name);
		}
		local Boolean is cleanedAny: false;
		if { fileExists(path: target) } then {
			File:fileRemove(path: target);
			Output:line('[specbuild] Removed: ' . target);
			cleanedAny: true;
		}
		if { fileExists(path: target . '.exe') } then {
			File:fileRemove(path: target . '.exe');
			Output:line("[specbuild] Removed: {{target}}.exe");
			cleanedAny: true;
		}
		if { Process:osName() == 'macos' && fileExists(path: target . '.app/Contents/Info.plist') } then {
			Process:execute(command: 'rm', args: Array(['-rf', target . '.app']));
			Output:line("[specbuild] Removed: {{target}}.app");
			cleanedAny: true;
		}
		if { !cleanedAny } then {
			Output:line("[specbuild] Clean: target {{target}} does not exist.");
		}
		Process:exit(status: 0);
	}

	local Function is runLintCommand(String is name, String is configDir, String is customLinter, Array is sourceDirs){
		local String is linter: :resolveLinter(custom: customLinter);
		local Array of String is lintArgs: Array();
		local Int is dirCount: sourceDirs:length();
		if { dirCount == 0 } then {
			lintArgs:add(item: '-t');
			if { configDir != '' } then {
				lintArgs:add(item: configDir);
			} else {
				lintArgs:add(item: '.');
			}
		} else {
			times dirCount { (Int is di)
				local String is sd: Json:getStringAt(arr: sourceDirs, index: di, default: '');
				if { sd != '' } then {
					lintArgs:add(item: '-t');
					lintArgs:add(item: :resolvePath(baseDir: configDir, relPath: sd));
				}
			}
		}
		Output:line("[specbuild] Linting {{name}} via {{linter}}");
		local Int is lintCode: Process:execute(command: linter, args: lintArgs);
		Process:exit(status: lintCode);
	}

	local Function is runTestCommand(String is name, String is configDir, String is customCompiler, Array is sourceDirs, Map is testsCfg){
		local String is runnerName: Json:getString(obj: testsCfg, key: 'runner', default: 'specunit');
		local String is resolvedRunner: runnerName;
		if { runnerName != '' && runnerName != 'specunit' } then {
			resolvedRunner: :resolvePath(baseDir: configDir, relPath: runnerName);
		}
		local String is runner: :resolveRunner(custom: resolvedRunner);
		local String is testCompiler: :resolveCompiler(custom: customCompiler);
		local Array is testDirs: Json:getArray(obj: testsCfg, key: 'dirs');
		local Array of String is testArgs: Array(['-s', testCompiler]);
		local Int is sdCount: sourceDirs:length();
		times sdCount { (Int is si)
			local String is sd: Json:getStringAt(arr: sourceDirs, index: si, default: '');
			if { sd != '' } then {
				testArgs:add(item: '-S');
				testArgs:add(item: :resolvePath(baseDir: configDir, relPath: sd));
			}
		}
		local Int is tdCount: testDirs:length();
		if { tdCount == 0 } then {
			testArgs:add(item: '-t');
			testArgs:add(item: :resolvePath(baseDir: configDir, relPath: 'tests'));
		} else {
			times tdCount { (Int is ti)
				local String is td: Json:getStringAt(arr: testDirs, index: ti, default: '');
				if { td != '' } then {
					testArgs:add(item: '-t');
					testArgs:add(item: :resolvePath(baseDir: configDir, relPath: td));
				}
			}
		}
		Output:line("[specbuild] Running tests for {{name}} via {{runner}}");
		local Int is testCode: Process:execute(command: runner, args: testArgs);
		Process:exit(status: testCode);
	}

	local Function of Array of String is buildCompilerArgs(
		Map of String is args,
		String is resolvedSource,
		String is output,
		String is configDir,
		Array is sourceDirs,
		Array is flags,
		String is winResObj
	){
		local Array of String is specArgs: Array(['-i', resolvedSource, '-o', output]);
		if { (args:has(key: 'release') || args:has(key: 'prod')) && !args:has(key: 'debug') } then {
			specArgs:add(item: '--release');
		}
		if { args:has(key: 'debug') } then {
			specArgs:add(item: '--debug');
		}
		local Int is sLen: sourceDirs:length();
		times sLen { (Int is si)
			local String is sd: Json:getStringAt(arr: sourceDirs, index: si, default: '');
			if { sd != '' } then {
				specArgs:add(item: '-s');
				specArgs:add(item: :resolvePath(baseDir: configDir, relPath: sd));
			}
		}
		local Int is fLen: flags:length();
		times fLen { (Int is fi)
			local String is flg: Json:getStringAt(arr: flags, index: fi, default: '');
			if { flg != '' } then {
				specArgs:add(item: flg);
			}
		}
		if { winResObj != '' } then {
			specArgs:add(item: '--link-arg');
			specArgs:add(item: winResObj);
		}
		return specArgs;
	}

	local Function of Int is compileTarget(
		String is compiler,
		Array of String is specArgs,
		String is name,
		String is version,
		String is resolvedSource,
		String is output,
		String is winResObj,
		Boolean is verbose
	){
		local Cleo is prepUi: Cleo:toolUi(title: ' specbuild ', directOutput: true);
		local CleoSection is prepSec: prepUi:addToolSection(title: " Building · {{name}} v{{version}} ");
		prepSec:addLine(text: 'Source: ' . resolvedSource, color: CleoColor:ansi(code: 250), rightText: 'Output: ' . output);
		if { verbose } then {
			local Array of String is cmdParts: Array([compiler]);
			local Int is aiLen: specArgs:length();
			times aiLen { (Int is ai)
				cmdParts:add(item: specArgs:get(index: ai, default: ''));
			}
			prepSec:addLine(text: "Command: {{cmdParts:join(separator: ' ')}}", color: CleoColor:ansi(code: 245));
		}
		prepUi:startDirect();
		prepUi:finish();

		local Int is exitCode: Process:execute(command: compiler, args: specArgs);
		if { winResObj != '' } then {
			fileRemove(path: winResObj);
		}
		return exitCode;
	}

	local Function of String is resolveBundleFormat(Cli is cli, String is command){
		local String is bundleFmt: cli:getString(name: 'bundle'):toLower();
		if { cli:getBool(name: 'zip') } then {
			return 'zip';
		}
		if { bundleFmt == '' && (command == 'bundle' || cli:getBool(name: 'dmg') || cli:getBool(name: 'bundle')) } then {
			return 'dmg';
		}
		return bundleFmt;
	}

	local Function is packageMacosArchive(
		String is bundleFmt,
		String is builtAppBundle,
		String is output,
		String is name,
		Cleo is ui,
		CleoSection is bSec
	){
		if { bundleFmt == 'zip' } then {
			local String is zipPath: output . '.zip';
			local Int is zRc: Process:execute(command: '/bin/sh', args: Array([
				'-c',
				'rm -f "$2" && ditto -c -k --sequesterRsrc --keepParent "$1" "$2"',
				'_', builtAppBundle, zipPath
			]));
			if { zRc == 0 } then {
				bSec:addLine(text: 'ZIP bundle -> ' . zipPath, color: CleoColor:ansi(code: 250), rightText: 'ZIP');
			} else {
				bSec:addLine(text: 'ZIP bundle failed -> ' . zipPath, color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
				ui:render();
				Process:exit(status: 1);
			}
			return;
		}
		local String is dmgPath: output . '.dmg';
		local String is stageDir: "{{Uri:systemTempDir()}}/specbuild_dmg_{{Process:getPid()}}";
		local String is icnsPath: "{{builtAppBundle}}/Contents/Resources/{{name}}.icns";
		local String is dmgCmd: 'rm -rf "$3" "$3.mnt" "$2" "$2.rw.dmg" && mkdir -p "$3" && cp -R "$1" "$3/" && ln -s /Applications "$3/Applications"; '
			. 'if [ -f "$5" ]; then '
			. 'cp -f "$5" "$3/.VolumeIcon.icns" && '
			. 'hdiutil create -volname "$4" -srcfolder "$3" -ov -format UDRW "$2.rw.dmg" >/dev/null && '
			. 'mkdir -p "$3.mnt" && '
			. 'hdiutil attach -nobrowse -noautoopen -mountpoint "$3.mnt" "$2.rw.dmg" >/dev/null && '
			. '(/usr/bin/SetFile -a C "$3.mnt" >/dev/null 2>&1 || true) && '
			. '(hdiutil detach "$3.mnt" >/dev/null 2>&1 || hdiutil detach -force "$3.mnt" >/dev/null 2>&1 || true) && '
			. 'hdiutil convert "$2.rw.dmg" -format UDZO -imagekey zlib-level=9 -o "$2" >/dev/null; '
			. 'rc=$?; '
			. 'else '
			. 'hdiutil create -volname "$4" -srcfolder "$3" -ov -format UDZO "$2" >/dev/null; '
			. 'rc=$?; '
			. 'fi; '
			. 'rm -rf "$3" "$3.mnt" "$2.rw.dmg"; exit $rc';
		local Int is dRc: Process:execute(command: '/bin/sh', args: Array([
			'-c', dmgCmd, '_', builtAppBundle, dmgPath, stageDir, name, icnsPath
		]));
		if { dRc == 0 && fileExists(path: icnsPath) } then {
			Process:execute(command: '/usr/bin/osascript', args: Array([
				'-l', 'JavaScript', '-e',
				'function run(argv){ObjC.import("AppKit");var img=$.NSImage.alloc.initWithContentsOfFile(argv[0]);if(img){$.NSWorkspace.sharedWorkspace.setIconForFileOptions(img,argv[1],0);}}',
				icnsPath, dmgPath
			]));
		}
		if { dRc == 0 } then {
			bSec:addLine(text: 'DMG bundle -> ' . dmgPath, color: CleoColor:ansi(code: 250), rightText: 'DMG');
		} else {
			bSec:addLine(text: 'DMG bundle failed -> ' . dmgPath, color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
			ui:render();
			Process:exit(status: 1);
		}
	}

	local Function is runBuildFlow(
		Cli is cli,
		Map of String is args,
		String is command,
		Boolean is verbose,
		String is configPath,
		String is configDir,
		Map of Any is cfg,
		String is name,
		String is output,
		Array is sourceDirs,
		String is customCompiler
	){
		local String is version: Json:getString(obj: cfg, key: 'version', default: '0.1.0');
		local String is description: Json:getString(obj: cfg, key: 'description');
		local String is rawIcon: Json:getString(obj: cfg, key: 'icon');
		local String is category: Json:getString(obj: cfg, key: 'category');
		local Array is fileExtsCfg: Json:getArray(obj: cfg, key: 'fileExtensions');
		if { fileExtsCfg:length() == 0 } then {
			fileExtsCfg: Json:getArray(obj: cfg, key: 'file_extensions');
		}
		if { fileExtsCfg:length() == 0 } then {
			fileExtsCfg: Json:getArray(obj: cfg, key: 'extensions');
		}
		local Array is defaultExtsCfg: Json:getArray(obj: cfg, key: 'defaultExtensions');
		if { defaultExtsCfg:length() == 0 } then {
			defaultExtsCfg: Json:getArray(obj: cfg, key: 'default_extensions');
		}
		local String is source: Json:getString(obj: cfg, key: 'source');
		if { source == '' } then {
			source: Json:getString(obj: cfg, key: 'entry');
		}
		local Array is flags: Json:getArray(obj: cfg, key: 'flags');
		local Array is bundledCfg: Json:getArray(obj: cfg, key: 'bundled');
		local Boolean is physicalPixelDimensions: Json:getBool(obj: cfg, key: 'physicalPixelDimensions', default: false);
		local String is resolvedSource: :resolvePath(baseDir: configDir, relPath: source);

		if { resolvedSource == '' } then {
			Stderr:line('[specbuild] Error: Missing required property \"source\" in ' . configPath);
			Process:exit(status: 1);
		}
		if { !fileExists(path: resolvedSource) } then {
			Stderr:line('[specbuild] Error: Source file not found: ' . resolvedSource);
			Process:exit(status: 1);
		}

		local String is targetOut: output;
		if { targetOut == '' } then {
			targetOut: :resolvePath(baseDir: configDir, relPath: 'bin/' . name);
		}
		if { Process:osName() == 'windows' && !targetOut:toLower():endsWith(suffix: '.exe') } then {
			targetOut: targetOut . '.exe';
		}
		local String is outParent: :dirOf(path: targetOut);
		if { outParent != '' && !fileExists(path: outParent) } then {
			Process:execute(command: 'mkdir', args: Array(['-p', outParent]));
		}

		local String is compiler: :resolveCompiler(custom: customCompiler);
		local String is resolvedIcon: if({ rawIcon != '' }, { :resolvePath(baseDir: configDir, relPath: rawIcon) }, { '' });
		local String is winResObj: :buildWindowsIconResource(iconPath: resolvedIcon);
		local Array of String is specArgs: :buildCompilerArgs(
			args: args, resolvedSource: resolvedSource, output: targetOut,
			configDir: configDir, sourceDirs: sourceDirs, flags: flags, winResObj: winResObj
		);
		local Int is exitCode: :compileTarget(
			compiler: compiler, specArgs: specArgs, name: name, version: version,
			resolvedSource: resolvedSource, output: targetOut, winResObj: winResObj, verbose: verbose
		);

		local Cleo is ui: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is bSec: ui:addToolSection(title: " Build · {{name}} v{{version}} ");
		bSec:addLine(text: 'Source: ' . resolvedSource, color: CleoColor:ansi(code: 250), rightText: 'Output: ' . targetOut);
		if { exitCode != 0 } then {
			bSec:addLine(text: "Build failed (exit {{exitCode}})", color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
			ui:render();
			Process:exit(status: exitCode);
		}
		local String is bundleBlob: :buildBundleBlob(
			configDir: configDir, bundledCfg: bundledCfg, appName: name, appVersion: version,
			appDescription: description, physicalPixelDimensions: physicalPixelDimensions, bSec: bSec
		);
		local String is bundleFmt: :resolveBundleFormat(cli: cli, command: command);
		local Boolean is wantBundle: bundleFmt != '';

		local String is builtAppBundle: '';
		if { Process:osName() == 'macos' && (resolvedIcon != '' || category != '' || fileExtsCfg:length() > 0 || wantBundle) } then {
			local String is appBundlePath: targetOut . '.app';
			local Boolean is bundledApp: :packageMacosAppBundle(
				bundlePath: appBundlePath, name: name, version: version, description: description,
				cleanExe: targetOut, bundleBlob: bundleBlob, iconPath: resolvedIcon, fileExtsCfg: fileExtsCfg
			);
			if { bundledApp } then {
				builtAppBundle: appBundlePath;
				bSec:addLine(text: 'App bundle -> ' . appBundlePath, color: CleoColor:ansi(code: 250), rightText: 'APP');
			}
		}
		local String is cleanMacExe: if({ builtAppBundle != '' }, { builtAppBundle . '/Contents/MacOS/' . name }, { targetOut });
		:appendBundleBlob(output: targetOut, blob: bundleBlob, bSec: bSec);
		if { wantBundle && Process:osName() == 'macos' && builtAppBundle != '' } then {
			:packageMacosArchive(bundleFmt: bundleFmt, builtAppBundle: builtAppBundle, output: targetOut, name: name, ui: ui, bSec: bSec);
		}
		bSec:addLine(text: 'Build succeeded -> ' . targetOut, color: CleoColor:ansi(code: 252), rightText: '✔ BUILT');
		ui:render();

		if { command == 'run' } then {
			local Int is runCode: Process:execute(command: targetOut, args: Array());
			Process:exit(status: runCode);
		}
		if { command == 'install' } then {
			:installApp(
				name: name, version: version, description: description, output: targetOut,
				cleanMacExe: cleanMacExe, bundleBlob: bundleBlob, iconPath: resolvedIcon,
				category: category, fileExtsCfg: fileExtsCfg, defaultExtsCfg: defaultExtsCfg
			);
		}
	}

	local Function of String is normalizeExt(String is ext){
		local String is e: ext:trim():toLower();
		if { e == '' } then { return ''; }
		if { !e:startsWith(prefix: '.') } then { return '.' . e; }
		return e;
	}

	local Function of String is mimeTypeForExt(String is ext){
		local String is e: :normalizeExt(ext: ext);
		if { e == '.spec' } then { return 'text/x-spec'; }
		if { e == '.txt' } then { return 'text/plain'; }
		if { e == '.md' || e == '.markdown' } then { return 'text/markdown'; }
		if { e == '.json' } then { return 'application/json'; }
		if { e == '.c' } then { return 'text/x-csrc'; }
		if { e == '.h' } then { return 'text/x-chdr'; }
		if { e == '.cpp' || e == '.cc' || e == '.cxx' } then { return 'text/x-c++src'; }
		if { e == '.hpp' || e == '.hh' || e == '.hxx' } then { return 'text/x-c++hdr'; }
		if { e == '.py' } then { return 'text/x-python'; }
		if { e == '.java' } then { return 'text/x-java'; }
		if { e == '.rs' } then { return 'text/rust'; }
		if { e == '.rb' } then { return 'application/x-ruby'; }
		if { e == '.js' || e == '.mjs' || e == '.cjs' || e == '.jsx' } then { return 'text/javascript'; }
		if { e == '.kt' || e == '.kts' } then { return 'text/x-kotlin'; }
		if { e == '.css' } then { return 'text/css'; }
		if { e == '.cs' } then { return 'text/x-csharp'; }
		if { e == '.php' || e == '.phtml' } then { return 'application/x-php'; }
		if { e == '.sql' } then { return 'application/sql'; }
		if { e == '.html' || e == '.htm' || e == '.xhtml' } then { return 'text/html'; }
		if { e == '.xml' } then { return 'application/xml'; }
		if { e == '.svg' } then { return 'image/svg+xml'; }
		if { e:length() > 1 } then {
			return 'text/x-' . e:substring(start: 1, end: e:length());
		}
		return 'text/plain';
	}

	local Function of Boolean is needsCustomMimeDef(String is ext){
		local String is e: :normalizeExt(ext: ext);
		return e == '.spec' || e == '.kt' || e == '.kts';
	}

	local Function of String is normalizeCategory(String is cat){
		local String is c: cat:trim();
		if { c == '' } then { return 'Utility'; }
		local String is low: c:toLower();
		if { low == 'utility' || low == 'utilities' || low == 'accessories' } then { return 'Utility'; }
		if { low == 'development' || low == 'dev' || low == 'ide' } then { return 'Development'; }
		if { low == 'graphics' } then { return 'Graphics'; }
		if { low == 'office' } then { return 'Office'; }
		if { low == 'network' || low == 'internet' } then { return 'Network'; }
		if { low == 'system' } then { return 'System'; }
		if { low == 'settings' } then { return 'Settings'; }
		if { low == 'game' || low == 'games' } then { return 'Game'; }
		return c;
	}

	local Function is appendUniqueStr(Array of String is list, String is val){
		if { val == '' } then { return; }
		local Int is i: 0;
		while { i < list:length() } {
			if { list:get(index: i, default: '') == val } then { return; }
			i: i + 1;
		}
		list:add(item: val);
	}

	local Function of Boolean is arrayContainsStr(Array of String is list, String is val){
		local Int is i: 0;
		while { i < list:length() } {
			if { list:get(index: i, default: '') == val } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function is pushIcoU16(List of Byte is buf, Int is val){
		buf:push(item: (val & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
	}

	local Function is pushIcoU32(List of Byte is buf, Int is val){
		buf:push(item: (val & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
		buf:push(item: ((val >> 16) & 255) as Byte);
		buf:push(item: ((val >> 24) & 255) as Byte);
	}

	local Function of String is buildWindowsIconResource(String is iconPath){
		if { Process:osName() != 'windows' || iconPath == '' || !fileExists(path: iconPath) } then {
			return '';
		}
		local String is low: iconPath:toLower();
		local String is tmpDir: Uri:systemTempDir();
		local String is pidStr: Process:getPid() as String;
		local String is icoPath: '';
		local Boolean is tempIco: false;

		if { low:endsWith(suffix: '.ico') } then {
			icoPath: iconPath;
		} else {
			if { !low:endsWith(suffix: '.svg') } then {
				return '';
			}
			local String is svgText: fileRead(path: iconPath, default: '');
			if { svgText == '' } then { return ''; }

			local Array of Int is sizes: Array([16, 32, 48, 256]);
			local Array of String is dibBlobs: Array();
			local Array of Int is validSizes: Array();
			local Int is si: 0;
			while { si < sizes:length() } {
				local Int is sz: sizes:get(index: si);
				local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: svgText, widthPx: sz, heightPx: sz);
				if { bmp:argbAddr != 0 && bmp:width == sz && bmp:height == sz } then {
					local Int is maskRow: ((sz + 31) / 32) * 4;
					local Int is imgBytes: sz * sz * 4 + maskRow * sz;
					local List of Byte is dib: List(byteMode: true);
					:pushIcoU32(buf: dib, val: 40);
					:pushIcoU32(buf: dib, val: sz);
					:pushIcoU32(buf: dib, val: sz * 2);
					:pushIcoU16(buf: dib, val: 1);
					:pushIcoU16(buf: dib, val: 32);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: imgBytes);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: 0);
					:pushIcoU32(buf: dib, val: 0);

					local Int is y: sz - 1;
					while { y >= 0 } {
						local Int is rowOff: y * sz * 4;
						local Int is x: 0;
						while { x < sz * 4 } {
							dib:push(item: (Mem:loadByte(ptr: bmp:argbAddr, byteOffset: rowOff + x) & 255) as Byte);
							x: x + 1;
						}
						y: y - 1;
					}
					local Int is mBytes: maskRow * sz;
					local Int is mi: 0;
					while { mi < mBytes } {
						dib:push(item: 0 as Byte);
						mi: mi + 1;
					}
					dibBlobs:add(item: dib:toString());
					validSizes:add(item: sz);
				}
				si: si + 1;
			}
			if { dibBlobs:length() == 0 } then { return ''; }

			local List of Byte is ico: List(byteMode: true);
			local Int is cnt: dibBlobs:length();
			:pushIcoU16(buf: ico, val: 0);
			:pushIcoU16(buf: ico, val: 1);
			:pushIcoU16(buf: ico, val: cnt);
			local Int is dataOff: 6 + cnt * 16;
			local Int is di: 0;
			while { di < cnt } {
				local Int is s: validSizes:get(index: di);
				local Int is dLen: dibBlobs:get(index: di):byteLength();
				local Int is dimVal: if({ s >= 256 }, { 0 }, { s });
				ico:push(item: (dimVal & 255) as Byte);
				ico:push(item: (dimVal & 255) as Byte);
				ico:push(item: 0 as Byte);
				ico:push(item: 0 as Byte);
				:pushIcoU16(buf: ico, val: 1);
				:pushIcoU16(buf: ico, val: 32);
				:pushIcoU32(buf: ico, val: dLen);
				:pushIcoU32(buf: ico, val: dataOff);
				dataOff: dataOff + dLen;
				di: di + 1;
			}
			di: 0;
			while { di < cnt } {
				ico:appendString(value: dibBlobs:get(index: di));
				di: di + 1;
			}
			icoPath: "{{tmpDir}}/spec_icon_{{pidStr}}.ico";
			if { !fileWrite(path: icoPath, content: ico:toString()) } then { return ''; }
			tempIco: true;
		}

		local String is rcPath: "{{tmpDir}}/spec_icon_{{pidStr}}.rc";
		local String is resPath: "{{tmpDir}}/spec_icon_{{pidStr}}.res.o";
		local String is icoEsc: icoPath:replaceAll(search: '\\', replacement: '/');
		if { !fileWrite(path: rcPath, content: '1 ICON "' . icoEsc . '"' . "\n") } then {
			if { tempIco } then { fileRemove(path: icoPath); }
			return '';
		}
		local Int is wrCode: Process:execute(command: 'windres', args: Array(['-i', rcPath, '-O', 'coff', '-o', resPath]));
		fileRemove(path: rcPath);
		if { tempIco } then { fileRemove(path: icoPath); }
		if { wrCode != 0 } then {
			fileRemove(path: resPath);
			return '';
		}
		return resPath;
	}

	local Function of String is escapeXml(String is s){
		return s:replaceAll(search: '&', replacement: '&amp;'):replaceAll(search: '<', replacement: '&lt;'):replaceAll(search: '>', replacement: '&gt;');
	}

	local Function of Boolean is writeTgaFromBitmap(SvgBitmap is bmp, String is tgaPath){
		if { bmp:argbAddr == 0 || bmp:width <= 0 || bmp:height <= 0 } then { return false; }
		local Int is w: bmp:width;
		local Int is h: bmp:height;
		local List of Byte is tga: List(byteMode: true);
		tga:push(item: 0 as Byte);
		tga:push(item: 0 as Byte);
		tga:push(item: 2 as Byte);
		local Int is zi: 0;
		while { zi < 9 } {
			tga:push(item: 0 as Byte);
			zi: zi + 1;
		}
		:pushIcoU16(buf: tga, val: w);
		:pushIcoU16(buf: tga, val: h);
		tga:push(item: 32 as Byte);
		tga:push(item: 40 as Byte);
		local Int is totalBytes: w * h * 4;
		local Int is bi: 0;
		while { bi < totalBytes } {
			tga:push(item: (Mem:loadByte(ptr: bmp:argbAddr, byteOffset: bi) & 255) as Byte);
			bi: bi + 1;
		}
		return fileWrite(path: tgaPath, content: tga:toString());
	}

	local Function is pushBeU32(List of Byte is buf, Int is val){
		buf:push(item: ((val >> 24) & 255) as Byte);
		buf:push(item: ((val >> 16) & 255) as Byte);
		buf:push(item: ((val >> 8) & 255) as Byte);
		buf:push(item: (val & 255) as Byte);
	}

	local Function of Boolean is buildMacosIcns(String is iconPath, String is destIcns){
		if { iconPath == '' || !fileExists(path: iconPath) } then { return false; }
		local String is low: iconPath:toLower();
		if { low:endsWith(suffix: '.icns') } then {
			return Process:execute(command: 'cp', args: Array(['-f', iconPath, destIcns])) == 0;
		}
		if { !low:endsWith(suffix: '.svg') && !low:endsWith(suffix: '.png') } then {
			return false;
		}

		local String is tmpDir: Uri:systemTempDir();
		local String is pidStr: Process:getPid() as String;
		local Array of Int is sizes: Array([16, 32, 32, 64, 128, 256, 512]);
		local Array of String is tags: Array(['icp4', 'icp5', 'ic11', 'ic12', 'ic07', 'ic08', 'ic09']);
		local Array of String is chunkTags: Array();
		local Array of String is chunkData: Array();

		local String is svgText: '';
		if { low:endsWith(suffix: '.svg') } then {
			svgText: fileRead(path: iconPath, default: '');
			if { svgText == '' } then { return false; }
		}

		local Int is si: 0;
		while { si < sizes:length() } {
			local Int is sz: sizes:get(index: si, default: 0);
			local String is tag: tags:get(index: si, default: '');
			local String is szStr: sz as String;
			local String is pngPath: "{{tmpDir}}/spec_icon_{{pidStr}}_{{szStr}}.png";
			local Boolean is madePng: false;
			if { svgText != '' } then {
				local SvgBitmap is bmp: SvgRenderer:shared:rasterize(svgSrc: svgText, widthPx: sz, heightPx: sz);
				local String is tgaPath: "{{tmpDir}}/spec_icon_{{pidStr}}_{{szStr}}.tga";
				if { :writeTgaFromBitmap(bmp: bmp, tgaPath: tgaPath) } then {
					local Int is sc: Process:execute(command: '/bin/sh', args: Array(['-c', 'sips -s format png "$1" --out "$2" >/dev/null 2>&1', '_', tgaPath, pngPath]));
					fileRemove(path: tgaPath);
					madePng: (sc == 0 && fileExists(path: pngPath));
				}
				bmp:destroy();
			} else {
				local Int is sc: Process:execute(command: '/bin/sh', args: Array(['-c', 'sips -z "$1" "$1" "$2" --out "$3" >/dev/null 2>&1', '_', szStr, iconPath, pngPath]));
				madePng: (sc == 0 && fileExists(path: pngPath));
			}
			if { madePng } then {
				local String is pngBytes: fileRead(path: pngPath, default: '');
				fileRemove(path: pngPath);
				if { pngBytes:byteLength() > 0 } then {
					chunkTags:add(item: tag);
					chunkData:add(item: pngBytes);
					if { sz == 256 } then {
						chunkTags:add(item: 'ic13');
						chunkData:add(item: pngBytes);
					}
					if { sz == 512 } then {
						chunkTags:add(item: 'ic14');
						chunkData:add(item: pngBytes);
					}
				}
			}
			si: si + 1;
		}

		if { chunkTags:length() == 0 } then { return false; }
		local Int is totalLen: 8;
		local Int is ci: 0;
		while { ci < chunkData:length() } {
			totalLen: totalLen + 8 + chunkData:get(index: ci, default: ''):byteLength();
			ci: ci + 1;
		}

		local List of Byte is icns: List(byteMode: true);
		icns:appendString(value: 'icns');
		:pushBeU32(buf: icns, val: totalLen);
		ci: 0;
		while { ci < chunkTags:length() } {
			local String is cTag: chunkTags:get(index: ci, default: '');
			local String is cDat: chunkData:get(index: ci, default: '');
			icns:appendString(value: cTag);
			:pushBeU32(buf: icns, val: 8 + cDat:byteLength());
			icns:appendString(value: cDat);
			ci: ci + 1;
		}
		return fileWrite(path: destIcns, content: icns:toString());
	}

	local Function of Boolean is packageMacosAppBundle(
		String is bundlePath,
		String is name,
		String is version,
		String is description,
		String is cleanExe,
		String is bundleBlob,
		String is iconPath,
		Array is fileExtsCfg
	){
		local String is contentsDir: bundlePath . '/Contents';
		local String is macosDir: contentsDir . '/MacOS';
		local String is resDir: contentsDir . '/Resources';
		Process:execute(command: 'rm', args: Array(['-rf', bundlePath]));
		if { Process:execute(command: 'mkdir', args: Array(['-p', macosDir, resDir])) != 0 } then {
			return false;
		}

		local String is destBin: macosDir . '/' . name;
		if { Process:execute(command: 'cp', args: Array(['-f', cleanExe, destBin])) != 0 } then {
			return false;
		}
		Process:execute(command: 'chmod', args: Array(['755', destBin]));

		if { bundleBlob != '' } then {
			if { !fileWrite(path: resDir . '/spec.bundle', content: bundleBlob) } then {
				return false;
			}
		}
		fileWrite(path: contentsDir . '/PkgInfo', content: 'APPL????');

		local Boolean is hasIcon: false;
		if { iconPath != '' && fileExists(path: iconPath) } then {
			local String is destIcns: "{{resDir}}/{{name}}.icns";
			hasIcon: :buildMacosIcns(iconPath: iconPath, destIcns: destIcns);
		}

		local String is plist: :buildMacosInfoPlist(
			name: name, version: version, description: description, hasIcon: hasIcon, fileExtsCfg: fileExtsCfg
		);
		local String is plistPath: contentsDir . '/Info.plist';
		if { !fileWrite(path: plistPath, content: plist) } then {
			return false;
		}
		Process:execute(command: '/bin/sh', args: Array(['-c', 'codesign --force --deep -s - "$1" >/dev/null 2>&1; touch "$1"; /System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -f "$1" >/dev/null 2>&1 || true', '_', bundlePath]));
		return true;
	}

	local Function of String is buildMacosInfoPlist(
		String is name,
		String is version,
		String is description,
		Boolean is hasIcon,
		Array is fileExtsCfg
	){
		local String is safeName: :escapeXml(s: name);
		local String is safeVer: :escapeXml(s: if({ version != '' }, { version }, { '0.1.0' }));
		local String is bundleId: 'org.speclang.' . name:toLower():replaceAll(search: ' ', replacement: '-');
		local String is plist: "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
			. "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">\n"
			. "<plist version=\"1.0\">\n"
			. "<dict>\n"
			. "  <key>CFBundleDevelopmentRegion</key>\n"
			. "  <string>en</string>\n"
			. "  <key>CFBundleExecutable</key>\n"
			. "  <string>" . safeName . "</string>\n"
			. "  <key>CFBundleIdentifier</key>\n"
			. "  <string>" . :escapeXml(s: bundleId) . "</string>\n"
			. "  <key>CFBundleInfoDictionaryVersion</key>\n"
			. "  <string>6.0</string>\n"
			. "  <key>CFBundleName</key>\n"
			. "  <string>" . safeName . "</string>\n"
			. "  <key>CFBundleDisplayName</key>\n"
			. "  <string>" . safeName . "</string>\n"
			. "  <key>CFBundlePackageType</key>\n"
			. "  <string>APPL</string>\n"
			. "  <key>CFBundleShortVersionString</key>\n"
			. "  <string>" . safeVer . "</string>\n"
			. "  <key>CFBundleVersion</key>\n"
			. "  <string>" . safeVer . "</string>\n"
			. "  <key>LSMinimumSystemVersion</key>\n"
			. "  <string>11.0</string>\n"
			. "  <key>NSHighResolutionCapable</key>\n"
			. "  <true/>\n"
			. "  <key>NSSupportsAutomaticGraphicsSwitching</key>\n"
			. "  <true/>\n";
		if { hasIcon } then {
			plist: "{{plist}}  <key>CFBundleIconFile</key>\n  <string>{{safeName}}.icns</string>\n";
		}

		local Array of String is bareExts: Array();
		local Int is ei: 0;
		while { ei < fileExtsCfg:length() } {
			local String is rawExt: Json:getStringAt(arr: fileExtsCfg, index: ei, default: '');
			local String is ext: '';
			if { rawExt != '' } then {
				ext: :normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: fileExtsCfg, index: ei);
				ext: :normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
			}
			if { ext:startsWith(prefix: '.') && ext:length() > 1 } then {
				:appendUniqueStr(list: bareExts, val: ext:substring(start: 1, end: ext:length()));
			}
			ei: ei + 1;
		}
		if { bareExts:length() > 0 } then {
			local String is roleName: if({ description != '' }, { :escapeXml(s: description) }, { safeName . ' Document' });
			local Array of String is docParts: Array([
				plist,
				"  <key>CFBundleDocumentTypes</key>\n",
				"  <array>\n",
				"    <dict>\n",
				"      <key>CFBundleTypeName</key>\n",
				"      <string>{{roleName}}</string>\n",
				"      <key>CFBundleTypeRole</key>\n",
				"      <string>Editor</string>\n",
				"      <key>CFBundleTypeExtensions</key>\n",
				"      <array>\n"
			]);
			local Int is bi: 0;
			while { bi < bareExts:length() } {
				docParts:add(item: "        <string>{{:escapeXml(s: bareExts:get(index: bi, default: ''))}}</string>\n");
				bi: bi + 1;
			}
			docParts:add(item: "      </array>\n    </dict>\n  </array>\n");
			plist: docParts:join(separator: '');
		}

		return plist . "</dict>\n</plist>\n";
	}

	local Function is installApp(
		String is name,
		String is version,
		String is description,
		String is output,
		String is cleanMacExe,
		String is bundleBlob,
		String is iconPath,
		String is category,
		Array is fileExtsCfg,
		Array is defaultExtsCfg
	){
		local String is os: Process:osName();
		if { os == 'macos' } then {
			:installMacos(
				name: name,
				version: version,
				description: description,
				cleanExe: cleanMacExe,
				bundleBlob: bundleBlob,
				iconPath: iconPath,
				fileExtsCfg: fileExtsCfg
			);
			return;
		}
		if { os == 'windows' } then {
			:installWindows(
				name: name,
				description: description,
				output: output,
				fileExtsCfg: fileExtsCfg,
				defaultExtsCfg: defaultExtsCfg
			);
			return;
		}
		:installLinux(
			name: name,
			description: description,
			output: output,
			iconPath: iconPath,
			category: category,
			fileExtsCfg: fileExtsCfg,
			defaultExtsCfg: defaultExtsCfg
		);
	}

	local Function is installMacos(
		String is name,
		String is version,
		String is description,
		String is cleanExe,
		String is bundleBlob,
		String is iconPath,
		Array is fileExtsCfg
	){
		local String is home: Uri:homeDir();
		if { home == '' } then {
			Stderr:line('[specbuild] Error: Could not determine user home directory for macOS install.');
			Process:exit(status: 1);
		}
		local String is appsDir: home . '/Applications';
		Process:execute(command: 'mkdir', args: Array(['-p', appsDir]));
		local String is bundlePath: "{{appsDir}}/{{name}}.app";
		if { !:packageMacosAppBundle(
			bundlePath: bundlePath,
			name: name,
			version: version,
			description: description,
			cleanExe: cleanExe,
			bundleBlob: bundleBlob,
			iconPath: iconPath,
			fileExtsCfg: fileExtsCfg
		) } then {
			Stderr:line('[specbuild] Error: Failed to package macOS app bundle at ' . bundlePath);
			Process:exit(status: 1);
		}
		local Cleo is instUi: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is iSec: instUi:addToolSection(title: " Install · {{name}} (macOS) ");
		iSec:addLine(text: 'App bundle -> ' . bundlePath, color: CleoColor:ansi(code: 250), rightText: '✔ APP');
		instUi:render();
	}

	local Function is installWindows(
		String is name,
		String is description,
		String is output,
		Array is fileExtsCfg,
		Array is defaultExtsCfg
	){
		local String is localApp: Process:getEnv(key: 'LOCALAPPDATA', default: '');
		if { localApp == '' } then {
			local String is home: Uri:homeDir();
			if { home == '' } then {
				Stderr:line('[specbuild] Error: Could not determine LOCALAPPDATA or home directory for Windows install.');
				Process:exit(status: 1);
			}
			localApp: home . '/AppData/Local';
		}
		local String is localAppUnix: localApp:replaceAll(search: '\\', replacement: '/');
		local String is installDir: localAppUnix . '/Programs/' . name;
		Process:execute(command: 'mkdir', args: Array(['-p', installDir]));

		local String is exeName: if({ name:toLower():endsWith(suffix: '.exe') }, { name }, { name . '.exe' });
		local String is destBin: installDir . '/' . exeName;
		local Int is cpBin: Process:execute(command: 'cp', args: Array(['-f', output, destBin]));
		if { cpBin != 0 } then {
			Stderr:line('[specbuild] Error: Failed to copy executable to ' . destBin);
			Process:exit(status: 1);
		}

		local String is destBinWin: destBin:replaceAll(search: '/', replacement: '\\');
		local String is installDirWin: installDir:replaceAll(search: '/', replacement: '\\');
		local String is descStr: if({ description != '' }, { description }, { name });

		## Create Start Menu shortcut
		local String is appData: Process:getEnv(key: 'APPDATA', default: '');
		if { appData != '' } then {
			local String is startMenuDir: appData:replaceAll(search: '\\', replacement: '/') . '/Microsoft/Windows/Start Menu/Programs';
			Process:execute(command: 'mkdir', args: Array(['-p', startMenuDir]));
			local String is rawLnk: "{{startMenuDir}}/{{name}}.lnk";
			local String is lnkPath: rawLnk:replaceAll(search: '/', replacement: '\\');
			local String is safeDesc: descStr:replaceAll(search: "'", replacement: "''");
			local String is psCmd: Array([
				'$ws = New-Object -ComObject WScript.Shell',
				"$s = $ws.CreateShortcut('{{lnkPath}}')",
				"$s.TargetPath = '{{destBinWin}}'",
				"$s.WorkingDirectory = '{{installDirWin}}'",
				"$s.Description = '{{safeDesc}}'",
				"$s.IconLocation = '{{destBinWin}},0'",
				'$s.Save()'
			]):join(separator: '; ');
			Process:execute(command: 'powershell', args: Array(['-NoProfile', '-NonInteractive', '-Command', psCmd]));
			Process:execute(command: 'ie4uinit.exe', args: Array(['-show']));
		}

		## Register ProgID and per-user file associations in HKCU\Software\Classes
		local String is progId: 'SpecBuild.' . name;
		local String is openCmd: '"' . destBinWin . '" "%1"';
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . progId, '/ve', '/d', descStr, '/f']));
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . progId . '\\DefaultIcon', '/ve', '/d', destBinWin . ',0', '/f']));
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . progId . '\\shell\\open\\command', '/ve', '/d', openCmd, '/f']));
		Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\Applications\\' . exeName . '\\shell\\open\\command', '/ve', '/d', openCmd, '/f']));

		local Array of String is defaultExts: Array();
		local Int is di: 0;
		while { di < defaultExtsCfg:length() } {
			local String is de: :normalizeExt(ext: Json:getStringAt(arr: defaultExtsCfg, index: di, default: ''));
			:appendUniqueStr(list: defaultExts, val: de);
			di: di + 1;
		}

		local Int is extCount: 0;
		local Int is ei: 0;
		while { ei < fileExtsCfg:length() } {
			local String is rawExt: Json:getStringAt(arr: fileExtsCfg, index: ei, default: '');
			local String is ext: '';
			local Boolean is isDefault: false;
			if { rawExt != '' } then {
				ext: :normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: fileExtsCfg, index: ei);
				ext: :normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
				isDefault: Json:getBool(obj: obj, key: 'default', default: false);
			}
			if { ext != '' } then {
				extCount: extCount + 1;
				Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . ext . '\\OpenWithProgids', '/v', progId, '/t', 'REG_NONE', '/f']));
				if { isDefault || :arrayContainsStr(list: defaultExts, val: ext) } then {
					Process:execute(command: 'reg', args: Array(['add', 'HKCU\\Software\\Classes\\' . ext, '/ve', '/d', progId, '/f']));
				}
			}
			ei: ei + 1;
		}

		Output:line('[specbuild] Installed binary:  ' . destBinWin);
		if { appData != '' } then {
			Output:line('[specbuild] Start Menu link:   ' . (appData:replaceAll(search: '/', replacement: '\\')) . '\\Microsoft\\Windows\\Start Menu\\Programs\\' . name . '.lnk');
		}
		if { extCount > 0 } then {
			Output:line('[specbuild] File associations: ' . (extCount as String) . ' extension(s) registered under HKCU\\Software\\Classes');
		}
	}

	local Function is installLinux(
		String is name,
		String is description,
		String is output,
		String is iconPath,
		String is category,
		Array is fileExtsCfg,
		Array is defaultExtsCfg
	){
		local String is home: Uri:homeDir();
		if { home == '' } then {
			Stderr:line('[specbuild] Error: Could not determine user home directory for install.');
			Process:exit(status: 1);
		}

		local String is binDir: home . '/.local/bin';
		local String is appDir: home . '/.local/share/applications';
		local String is mimePkgDir: home . '/.local/share/mime/packages';
		local String is mimeRootDir: home . '/.local/share/mime';
		local String is iconRootDir: home . '/.local/share/icons/hicolor';

		Process:execute(command: 'mkdir', args: Array(['-p', binDir, appDir, mimePkgDir]));

		## 1. Install executable into ~/.local/bin/<name>
		local String is destBin: binDir . '/' . name;
		local Int is cpBin: Process:execute(command: 'cp', args: Array(['-f', output, destBin]));
		if { cpBin != 0 } then {
			Stderr:line('[specbuild] Error: Failed to copy executable to ' . destBin);
			Process:exit(status: 1);
		}
		Process:execute(command: 'chmod', args: Array(['755', destBin]));

		## 2. Install icon into ~/.local/share/icons/hicolor/...
		local String is iconEntry: :installLinuxIcon(name: name, iconPath: iconPath, iconRootDir: iconRootDir);

		## 3. Collect file extensions, MIME types, and defaults
		local Array of String is defaultExts: Array();
		local Int is di: 0;
		while { di < defaultExtsCfg:length() } {
			local String is de: :normalizeExt(ext: Json:getStringAt(arr: defaultExtsCfg, index: di, default: ''));
			:appendUniqueStr(list: defaultExts, val: de);
			di: di + 1;
		}

		local Array of String is mimeTypes: Array();
		local Array of String is defaultMimes: Array();
		local Array of String is customMimes: Array();
		local Array of String is customExts: Array();

		local Int is ei: 0;
		while { ei < fileExtsCfg:length() } {
			local String is rawExt: Json:getStringAt(arr: fileExtsCfg, index: ei, default: '');
			local String is ext: '';
			local String is explicitMime: '';
			local Boolean is isDefault: false;
			if { rawExt != '' } then {
				ext: :normalizeExt(ext: rawExt);
			} else {
				local Map is obj: Json:getObjectAt(arr: fileExtsCfg, index: ei);
				ext: :normalizeExt(ext: Json:getString(obj: obj, key: 'ext'));
				explicitMime: Json:getString(obj: obj, key: 'mime');
				isDefault: Json:getBool(obj: obj, key: 'default', default: false);
			}
			if { ext != '' } then {
				local String is mime: if({ explicitMime != '' }, { explicitMime }, { :mimeTypeForExt(ext: ext) });
				:appendUniqueStr(list: mimeTypes, val: mime);
				if { isDefault || :arrayContainsStr(list: defaultExts, val: ext) } then {
					:appendUniqueStr(list: defaultMimes, val: mime);
				}
				if { explicitMime != '' || :needsCustomMimeDef(ext: ext) } then {
					customMimes:add(item: mime);
					customExts:add(item: ext);
				}
			}
			ei: ei + 1;
		}

		## 4. Write custom MIME XML if any custom extensions exist
		if { customMimes:length() > 0 } then {
			:writeLinuxCustomMimeXml(
				name: name, mimePkgDir: mimePkgDir, mimeRootDir: mimeRootDir,
				customMimes: customMimes, customExts: customExts
			);
		}

		## 5. Write ~/.local/share/applications/<name>.desktop
		local String is desktopFile: name . '.desktop';
		local String is desktopPath: :writeLinuxDesktopEntry(
			name: name, description: description, destBin: destBin, iconEntry: iconEntry,
			category: category, appDir: appDir, desktopFile: desktopFile, mimeTypes: mimeTypes
		);

		## 6. Register default MIME associations and refresh Linux desktop menu caches
		:refreshLinuxDesktopCaches(
			home: home, appDir: appDir, iconRootDir: iconRootDir,
			iconEntry: iconEntry, desktopFile: desktopFile, defaultMimes: defaultMimes
		);

		local Cleo is instUi: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is iSec: instUi:addToolSection(title: " Install · {{name}} (Linux) ");
		iSec:addLine(text: 'Binary -> ' . destBin, color: CleoColor:ansi(code: 250), rightText: '✔ BIN');
		if { iconEntry != '' } then {
			iSec:addLine(text: 'Icon -> ' . iconEntry, color: CleoColor:ansi(code: 250), rightText: '✔ ICON');
		}
		iSec:addLine(text: 'Desktop -> ' . desktopPath, color: CleoColor:ansi(code: 250), rightText: '✔ DESKTOP');
		if { defaultMimes:length() > 0 } then {
			iSec:addLine(text: "Default MIME count: {{defaultMimes:length()}}", color: CleoColor:ansi(code: 250), rightText: '✔ XDG');
		}
		instUi:render();
	}

	local Function of String is installLinuxIcon(String is name, String is iconPath, String is iconRootDir){
		if { iconPath == '' || !fileExists(path: iconPath) } then {
			return '';
		}
		local String is lowIcon: iconPath:toLower();
		local Boolean is isSvg: lowIcon:endsWith(suffix: '.svg');
		local String is iconSubDir: if({ isSvg }, { iconRootDir . '/scalable/apps' }, { iconRootDir . '/256x256/apps' });
		local String is iconExt: if({ isSvg }, { '.svg' }, { '.png' });
		Process:execute(command: 'mkdir', args: Array(['-p', iconSubDir]));
		local String is destIcon: "{{iconSubDir}}/{{name}}{{iconExt}}";
		Process:execute(command: 'cp', args: Array(['-f', iconPath, destIcon]));
		return destIcon;
	}

	local Function is writeLinuxCustomMimeXml(
		String is name,
		String is mimePkgDir,
		String is mimeRootDir,
		Array of String is customMimes,
		Array of String is customExts
	){
		local Array of String is xmlParts: Array(["<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<mime-info xmlns=\"http://www.freedesktop.org/standards/shared-mime-info\">\n"]);
		local Int is ci: 0;
		while { ci < customMimes:length() } {
			local String is cm: customMimes:get(index: ci, default: '');
			local String is ce: customExts:get(index: ci, default: '');
			xmlParts:add(item: "  <mime-type type=\"" . cm . "\">\n"
				. "    <comment>" . name . " file (" . ce . ")</comment>\n"
				. "    <glob pattern=\"*" . ce . "\"/>\n"
				. "  </mime-type>\n");
			ci: ci + 1;
		}
		xmlParts:add(item: "</mime-info>\n");
		local String is mimeXmlPath: "{{mimePkgDir}}/{{name}}.xml";
		local Boolean is _mw: File:fileWriteResult(path: mimeXmlPath, content: xmlParts:join(separator: '')):isOk();
		Process:execute(command: 'update-mime-database', args: Array([mimeRootDir]));
	}

	local Function of String is writeLinuxDesktopEntry(
		String is name,
		String is description,
		String is destBin,
		String is iconEntry,
		String is category,
		String is appDir,
		String is desktopFile,
		Array of String is mimeTypes
	){
		local String is normCat: :normalizeCategory(cat: category);
		local Array of String is mimeParts: Array();
		local Int is mi: 0;
		while { mi < mimeTypes:length() } {
			mimeParts:add(item: "{{mimeTypes:get(index: mi, default: '')}};");
			mi: mi + 1;
		}
		local String is mimeLine: mimeParts:join(separator: '');

		local Array of String is desktopParts: Array([
			"[Desktop Entry]\n",
			"Type=Application\n",
			"Name={{name}}\n"
		]);
		if { description != '' } then {
			desktopParts:add(item: "Comment={{description}}\n");
		}
		desktopParts:add(item: "Exec={{destBin}} %F\n");
		if { iconEntry != '' } then {
			desktopParts:add(item: "Icon={{iconEntry}}\n");
		}
		desktopParts:add(item: "Terminal=false\nCategories={{normCat}};\n");
		if { mimeLine != '' } then {
			desktopParts:add(item: "MimeType={{mimeLine}}\n");
		}
		local String is desktop: desktopParts:join(separator: '');

		local String is desktopPath: appDir . '/' . desktopFile;
		File:fileWriteResult(path: desktopPath, content: desktop):isOk();
		return desktopPath;
	}

	local Function is refreshLinuxDesktopCaches(
		String is home,
		String is appDir,
		String is iconRootDir,
		String is iconEntry,
		String is desktopFile,
		Array of String is defaultMimes
	){
		local Int is dmi: 0;
		while { dmi < defaultMimes:length() } {
			local String is dm: defaultMimes:get(index: dmi, default: '');
			Process:execute(command: 'xdg-mime', args: Array(['default', desktopFile, dm]));
			dmi: dmi + 1;
		}
		Process:execute(command: 'update-desktop-database', args: Array([appDir]));
		if { iconEntry != '' } then {
			Process:execute(command: 'gtk-update-icon-cache', args: Array(['-f', '-t', iconRootDir]));
			local String is kdeIconCache: home . '/.cache/icon-cache.kcache';
			if { fileExists(path: kdeIconCache) } then {
				File:fileRemove(path: kdeIconCache);
			}
		}
		if { fileExists(path: '/usr/bin/kbuildsycoca6') } then {
			Process:execute(command: 'kbuildsycoca6', args: Array(['--noincremental']));
		} else {
			if { fileExists(path: '/usr/bin/kbuildsycoca5') } then {
				Process:execute(command: 'kbuildsycoca5', args: Array(['--noincremental']));
			}
		}
	}
}
