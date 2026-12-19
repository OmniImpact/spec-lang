#! Package specbuild
#! SpecBuild CLI composition root — manifest-driven project compilation,
#! asset bundling, platform packaging/installation, testing, and linting.

Class is SpecBuild{
	replace [String] is namespace: ['specbuild'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', ProcessPipe],
		['base', 'sys', as Stderr()],
		['base', 'tooling', 'build', PluginDriverBuilder],
		['specbuild', 'coordinator', [AppInstaller, AssetBundler, ThirdPartyLibsBuilder]],
		['specbuild', 'model', [BuildManifest, TestsManifest]],
		['specbuild', 'util', [BuildPaths, CleoBuildReporter, IBuildReporter, JsonBuildReporter]]
	];

	BuildPaths is paths: ();
	AssetBundler is bundler: ();
	AppInstaller is installer: ();
	local Boolean is buildCancelled: false;

	## Prints SpecBuild CLI usage and subcommand reference.
	Function is printHelp(){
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
		Output:line('  --release, --prod          Build with -Os and ThinLTO for production (default: dev -Og)');
		Output:line('  -O, --opt <level>          Clang optimization level: 0, 1, 2, 3, s, z, g');
		Output:line('  --lto / --no-lto           Enable or disable ThinLTO (-flto=thin)');
		Output:line('  --no-cache                 Disable per-library object caching');
		Output:line('  --debug                    Force debug -Og build with DWARF info');
		Output:line('  -v, --verbose              Display detailed compiler commands');
		Output:line('  -h, --help                 Display this help message');
	}

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();

		local String is configPath: cli:getString(name: 'config');
		local String is command: 'build';
		local Boolean is verbose: cli:getBool(name: 'verbose');
		local Boolean is jsonMode: cli:getString(name: 'output-format'):toLower() == 'json';
		local Boolean is noLaunch: cli:getBool(name: 'no-launch') || jsonMode;
		local IBuildReporter is reporter: if({ jsonMode }, { JsonBuildReporter() as IBuildReporter }, { CleoBuildReporter() as IBuildReporter });
		local Int is t0: Process:clockMs();

		local Array of String is pos: cli:positionals();
		local String is pos0: pos:get(index: 0, default: '');
		local String is pos1: pos:get(index: 1, default: '');

		if { pos0 != '' } then {
			if { pos0:endsWith(suffix: '.json') } then {
				if { configPath == '' } then { configPath: pos0; }
				if { pos1 != '' } then { command: pos1; }
			} else {
				if { :isKnownCommand(cmd: pos0) } then {
					command: pos0;
					if { pos1 != '' && pos1:endsWith(suffix: '.json') && configPath == '' } then {
						configPath: pos1;
					}
				} else {
					if { configPath == '' } then { configPath: pos0; }
					if { pos1 != '' } then { command: pos1; }
				}
			}
		}

		if { command == 'help' } then {
			:printHelp();
			Process:exit(status: 0);
		}

		configPath: paths:resolveConfigPath(rawConfigPath: configPath);
		local BuildManifest is manifest: paths:loadManifest(configPath: configPath);
		local String is configDir: paths:dirOf(path: configPath);
		local String is output: paths:resolvePath(baseDir: configDir, relPath: manifest:output);
		local String is customCompiler: if({ manifest:compiler != '' }, { paths:resolvePath(baseDir: configDir, relPath: manifest:compiler) }, { '' });
		local String is customLinter: if({ manifest:linter != '' }, { paths:resolvePath(baseDir: configDir, relPath: manifest:linter) }, { '' });

		if { command == 'clean' } then {
			:runCleanCommand(output: output, configDir: configDir, name: manifest:name, reporter: reporter, t0: t0);
			return;
		}
		if { command == 'lint' } then {
			:runLintCommand(name: manifest:name, configDir: configDir, customLinter: customLinter, sourceDirs: manifest:sourceDirs, reporter: reporter, t0: t0);
			return;
		}
		if { command == 'test' } then {
			:runTestCommand(name: manifest:name, configDir: configDir, customCompiler: customCompiler, sourceDirs: manifest:sourceDirs, testsCfg: manifest:tests, reporter: reporter, t0: t0);
			return;
		}

		:runBuildFlow(
			cli: cli,
			args: args,
			command: command,
			verbose: verbose,
			noLaunch: noLaunch,
			configPath: configPath,
			configDir: configDir,
			manifest: manifest,
			output: output,
			customCompiler: customCompiler,
			reporter: reporter,
			t0: t0
		);
	}

	local Function of Boolean is isKnownCommand(String is cmd){
		return cmd == 'build' || cmd == 'run' || cmd == 'bundle' || cmd == 'install'
			|| cmd == 'test' || cmd == 'clean' || cmd == 'lint' || cmd == 'help';
	}

	local Function is runCleanCommand(String is output, String is configDir, String is name, IBuildReporter is reporter, Int is t0){
		local String is target: if({ output != '' }, { output }, { paths:resolvePath(baseDir: configDir, relPath: 'bin/' . name) });
		reporter:sessionStart(command: 'clean', manifestPath: '', name: name, version: '', source: '', output: target);
		local Boolean is cleanedAny: false;
		if { fileExists(path: target) } then {
			File:fileRemove(path: target);
			if { reporter:isJsonMode() } then { reporter:substep(label: "Removed: {{target}}", detail: 'clean'); }
			else { Output:line('[specbuild] Removed: ' . target); }
			cleanedAny: true;
		}
		if { fileExists(path: target . '.exe') } then {
			File:fileRemove(path: target . '.exe');
			if { reporter:isJsonMode() } then { reporter:substep(label: "Removed: {{target}}.exe", detail: 'clean'); }
			else { Output:line("[specbuild] Removed: {{target}}.exe"); }
			cleanedAny: true;
		}
		if { Process:osName() == 'macos' && fileExists(path: target . '.app/Contents/Info.plist') } then {
			Process:execute(command: 'rm', args: Array(['-rf', target . '.app']));
			if { reporter:isJsonMode() } then { reporter:substep(label: "Removed: {{target}}.app", detail: 'clean'); }
			else { Output:line("[specbuild] Removed: {{target}}.app"); }
			cleanedAny: true;
		}
		if { !cleanedAny } then {
			if { reporter:isJsonMode() } then { reporter:substep(label: "Clean: target {{target}} does not exist.", detail: 'clean'); }
			else { Output:line("[specbuild] Clean: target {{target}} does not exist."); }
		}
		reporter:finished(ok: true, cancelled: false, exitCode: 0, command: 'clean', output: target, bundlePath: '', error: '', totalMs: Process:clockMs() - t0);
		Process:exit(status: 0);
	}

	local Function is runLintCommand(String is name, String is configDir, String is customLinter, Array of String is sourceDirs, IBuildReporter is reporter, Int is t0){
		local String is linter: paths:resolveLinter(custom: customLinter);
		local Array of String is lintArgs: Array();
		local Int is dirCount: sourceDirs:length();
		if { dirCount == 0 } then {
			lintArgs:add(item: '-t');
			lintArgs:add(item: if({ configDir != '' }, { configDir }, { '.' }));
		} else {
			times dirCount { (Int is di)
				local String is sd: sourceDirs:get(index: di, default: '');
				if { sd != '' } then {
					lintArgs:add(item: '-t');
					lintArgs:add(item: paths:resolvePath(baseDir: configDir, relPath: sd));
				}
			}
		}
		reporter:sessionStart(command: 'lint', manifestPath: '', name: name, version: '', source: '', output: '');
		if { !reporter:isJsonMode() } then { Output:line("[specbuild] Linting {{name}} via {{linter}}"); }
		local Int is rc: :runSubtoolStreaming(cmd: linter, args: lintArgs, phase: 'lint', reporter: reporter);
		reporter:finished(ok: rc == 0, cancelled: buildCancelled, exitCode: rc, command: 'lint', output: '', bundlePath: '', error: '', totalMs: Process:clockMs() - t0);
		Process:exit(status: rc);
	}

	local Function is runTestCommand(String is name, String is configDir, String is customCompiler, Array of String is sourceDirs, TestsManifest is testsCfg, IBuildReporter is reporter, Int is t0){
		local String is runnerName: testsCfg:runner;
		local String is resolvedRunner: if(
			{ runnerName != '' && runnerName != 'specunit' },
			{ paths:resolvePath(baseDir: configDir, relPath: runnerName) },
			{ runnerName }
		);
		local String is runner: paths:resolveRunner(custom: resolvedRunner);
		local String is testCompiler: paths:resolveCompiler(custom: customCompiler);
		local Array of String is testDirs: testsCfg:dirs;
		local Array of String is testArgs: Array(['-s', testCompiler]);
		times sourceDirs:length() { (Int is si)
			local String is sd: sourceDirs:get(index: si, default: '');
			if { sd != '' } then {
				testArgs:add(item: '-S');
				testArgs:add(item: paths:resolvePath(baseDir: configDir, relPath: sd));
			}
		}
		local Int is tdCount: testDirs:length();
		if { tdCount == 0 } then {
			testArgs:add(item: '-t');
			testArgs:add(item: paths:resolvePath(baseDir: configDir, relPath: 'tests'));
		} else {
			times tdCount { (Int is ti)
				local String is td: testDirs:get(index: ti, default: '');
				if { td != '' } then {
					testArgs:add(item: '-t');
					testArgs:add(item: paths:resolvePath(baseDir: configDir, relPath: td));
				}
			}
		}
		reporter:sessionStart(command: 'test', manifestPath: '', name: name, version: '', source: '', output: '');
		if { !reporter:isJsonMode() } then { Output:line("[specbuild] Running tests for {{name}} via {{runner}}"); }
		local Int is rc: :runSubtoolStreaming(cmd: runner, args: testArgs, phase: 'test', reporter: reporter);
		reporter:finished(ok: rc == 0, cancelled: buildCancelled, exitCode: rc, command: 'test', output: '', bundlePath: '', error: '', totalMs: Process:clockMs() - t0);
		Process:exit(status: rc);
	}

	local Function of Int is runSubtoolStreaming(String is cmd, Array of String is args, String is phase, IBuildReporter is reporter){
		if { !reporter:isJsonMode() } then {
			return Process:execute(command: cmd, args: args);
		}
		reporter:stageStart(phase: phase, label: "Running {{phase}}");
		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: cmd, args: args) } then {
			reporter:diagnostic(severity: 'error', source: 'specbuild', message: "Failed to spawn {{cmd}}");
			return 1;
		}
		local String is outBuf: '';
		local String is errBuf: '';
		while { pipe:isAlive() } {
			local String is oc: pipe:readChunk(maxBytes: 4096);
			local String is ec: pipe:readErrChunk(maxBytes: 4096);
			if { oc != '' } then {
				outBuf: "{{outBuf}}{{oc}}";
				outBuf: :drainLines(buf: outBuf, isErr: false, phase: phase, reporter: reporter);
			}
			if { ec != '' } then {
				errBuf: "{{errBuf}}{{ec}}";
				errBuf: :drainLines(buf: errBuf, isErr: true, phase: phase, reporter: reporter);
			}
			if { oc == '' && ec == '' } then { Process:sleep(milliseconds: 10); }
		}
		local String is remOut: pipe:readChunk(maxBytes: 16384);
		if { remOut != '' } then { outBuf: :drainLines(buf: "{{outBuf}}{{remOut}}\n", isErr: false, phase: phase, reporter: reporter); }
		local String is remErr: pipe:readErrChunk(maxBytes: 16384);
		if { remErr != '' } then { errBuf: :drainLines(buf: "{{errBuf}}{{remErr}}\n", isErr: true, phase: phase, reporter: reporter); }
		local Int is rc: pipe:exitCode();
		pipe:close();
		reporter:stageDone(phase: phase, label: "Completed {{phase}}", ms: 0);
		return if({ rc >= 0 }, { rc }, { 1 });
	}

	local Function of String is drainLines(String is buf, Boolean is isErr, String is phase, IBuildReporter is reporter){
		local String is cur: buf;
		local Int is nl: cur:indexOf(search: "\n");
		while { nl >= 0 } {
			local String is ln: cur:substring(start: 0, end: nl):trim();
			cur: cur:substring(start: nl + 1, end: cur:length());
			if { ln != '' } then {
				if { isErr } then { reporter:diagnostic(severity: 'error', source: phase, message: ln); }
				else { reporter:substep(label: ln, detail: phase); }
			}
			nl: cur:indexOf(search: "\n");
		}
		return cur;
	}

	local Function of Boolean is hasThinLtoLinker(){
		local String is os: Process:osName();
		if { os == 'macos' } then { return true; }
		local String is pathEnv: Process:getEnv(key: 'PATH', default: '');
		local String is sep: if({ os == 'windows' }, { ';' }, { ':' });
		local String is binName: if({ os == 'windows' }, { 'ld.lld.exe' }, { 'ld.lld' });
		local Array of String is dirs: pathEnv:split(delimiter: sep);
		local Boolean is found: false;
		each dirs { (String is rawDir)
			local String is d: rawDir:sReplaceAll(search: '"', replacement: '');
			if { !found && d != '' && fileExists(path: "{{d}}/{{binName}}") } then {
				found: true;
			}
		}
		return found;
	}

	local Function of Array of String is buildCompilerArgs(
		Cli is cli,
		String is resolvedSource,
		String is output,
		String is configDir,
		Array of String is sourceDirs,
		Array of String is libDirs,
		Array of String is flags,
		String is winResObj
	){
		local Array of String is specArgs: Array(['-i', resolvedSource, '-o', output]);
		local Boolean is isDebug: cli:getBool(name: 'debug');
		local Boolean is isRelease: (cli:getBool(name: 'release') || cli:getBool(name: 'prod')) && !isDebug;
		if { isDebug } then {
			specArgs:add(item: '--debug');
		}
		local String is optLvl: cli:getString(name: 'opt'):trim();
		if { optLvl != '' } then {
			specArgs:add(item: '--opt');
			specArgs:add(item: optLvl);
		} else if { isRelease } then {
			specArgs:add(item: '--opt');
			specArgs:add(item: 's');
		}
		if { !isDebug && !cli:getBool(name: 'no-lto') } then {
			if { cli:getBool(name: 'lto') } then {
				specArgs:add(item: '--lto');
			} else if { isRelease } then {
				if { :hasThinLtoLinker() } then {
					specArgs:add(item: '--lto');
				} else {
					Stderr:line("[specbuild] Notice: 'ld.lld' not found; building --release without ThinLTO.");
				}
			}
		}
		if { cli:getBool(name: 'no-cache') } then {
			specArgs:add(item: '--no-cache');
		}
		times sourceDirs:length() { (Int is si)
			local String is sd: sourceDirs:get(index: si, default: '');
			if { sd != '' } then {
				specArgs:add(item: '-s');
				specArgs:add(item: paths:resolvePath(baseDir: configDir, relPath: sd));
			}
		}
		times libDirs:length() { (Int is li)
			local String is ld: libDirs:get(index: li, default: '');
			if { ld != '' } then {
				specArgs:add(item: '--lib-dir');
				specArgs:add(item: paths:resolvePath(baseDir: configDir, relPath: ld));
			}
		}
		times flags:length() { (Int is fi)
			local String is flg: flags:get(index: fi, default: '');
			if { flg != '' } then { specArgs:add(item: flg); }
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
		String is winResObj,
		Boolean is verbose,
		IBuildReporter is reporter
	){
		local String is cmdLine: '';
		if { verbose } then {
			local Array of String is cmdParts: Array([compiler]);
			times specArgs:length() { (Int is ai)
				cmdParts:add(item: specArgs:get(index: ai, default: ''));
			}
			cmdLine: cmdParts:join(separator: ' ');
		}
		reporter:showCompileCommand(commandLine: cmdLine);

		local Int is exitCode: 0;
		if { !reporter:isJsonMode() } then {
			exitCode: Process:execute(command: compiler, args: specArgs);
		} else {
			specArgs:add(item: '--output-format');
			specArgs:add(item: 'json');
			local ProcessPipe is pipe: ();
			if { !pipe:spawn(command: compiler, args: specArgs) } then {
				reporter:diagnostic(severity: 'error', source: 'specbuild', message: "Failed to spawn compiler: {{compiler}}");
				if { winResObj != '' } then { fileRemove(path: winResObj); }
				return 1;
			}
			local String is outBuf: '';
			local String is errBuf: '';
			local String is inBuf: '';
			while { pipe:isAlive() } {
				local Int is b: Input:pollByte(timeoutMs: 0);
				while { b >= 0 } {
					if { b == 10 } then {
						local String is req: inBuf:trim();
						inBuf: '';
						if { req:startsWith(prefix: '{') } then {
							local Map of Any is obj: Json:parseObjectText(text: req);
							local String is cmd: Json:getString(obj: obj, key: 'cmd');
							pipe:write(text: "{{req}}\n");
							if { cmd == 'cancel' } then {
								buildCancelled: true;
								Process:sleep(milliseconds: 50);
								pipe:close();
							}
						}
					} else if { b != 13 && inBuf:length() < 4096 } then {
						inBuf: "{{inBuf}}{{String:fromCodePoint(code: b)}}";
					}
					b: Input:pollByte(timeoutMs: 0);
				}
				local String is oc: pipe:readChunk(maxBytes: 8192);
				local String is ec: pipe:readErrChunk(maxBytes: 4096);
				if { oc != '' } then {
					outBuf: "{{outBuf}}{{oc}}";
					local Int is nl: outBuf:indexOf(search: "\n");
					while { nl >= 0 } {
						local String is ln: outBuf:substring(start: 0, end: nl);
						outBuf: outBuf:substring(start: nl + 1, end: outBuf:length());
						reporter:forwardSpecJson(rawLine: ln);
						nl: outBuf:indexOf(search: "\n");
					}
				}
				if { ec != '' } then {
					errBuf: "{{errBuf}}{{ec}}";
					errBuf: :drainLines(buf: errBuf, isErr: true, phase: 'spec', reporter: reporter);
				}
				if { oc == '' && ec == '' } then { Process:sleep(milliseconds: 10); }
			}
			local String is remOut: pipe:readChunk(maxBytes: 16384);
			if { remOut != '' } then {
				outBuf: "{{outBuf}}{{remOut}}\n";
				local Int is nl2: outBuf:indexOf(search: "\n");
				while { nl2 >= 0 } {
					reporter:forwardSpecJson(rawLine: outBuf:substring(start: 0, end: nl2));
					outBuf: outBuf:substring(start: nl2 + 1, end: outBuf:length());
					nl2: outBuf:indexOf(search: "\n");
				}
			}
			local String is remErr: pipe:readErrChunk(maxBytes: 16384);
			if { remErr != '' } then { :drainLines(buf: "{{errBuf}}{{remErr}}\n", isErr: true, phase: 'spec', reporter: reporter); }
			local Int is rc: pipe:exitCode();
			pipe:close();
			exitCode: if({ buildCancelled }, { 130 }, { if({ rc >= 0 }, { rc }, { 1 }) });
		}
		if { winResObj != '' } then { fileRemove(path: winResObj); }
		return exitCode;
	}

	local Function of String is resolveBundleFormat(Cli is cli, String is command){
		local String is bundleFmt: cli:getString(name: 'bundle'):toLower();
		if { cli:getBool(name: 'zip') } then { return 'zip'; }
		if { bundleFmt == '' && (command == 'bundle' || cli:getBool(name: 'dmg') || cli:getBool(name: 'bundle')) } then {
			return 'dmg';
		}
		return bundleFmt;
	}

	local Function is runBuildFlow(
		Cli is cli,
		Map of String is args,
		String is command,
		Boolean is verbose,
		Boolean is noLaunch,
		String is configPath,
		String is configDir,
		BuildManifest is manifest,
		String is output,
		String is customCompiler,
		IBuildReporter is reporter,
		Int is t0
	){
		local String is resolvedSource: paths:resolvePath(baseDir: configDir, relPath: manifest:source);
		if { resolvedSource == '' } then {
			local String is err1: 'Missing required property "source" in ' . configPath;
			reporter:diagnostic(severity: 'error', source: 'specbuild', message: "[specbuild] Error: {{err1}}");
			reporter:finished(ok: false, cancelled: false, exitCode: 1, command: command, output: '', bundlePath: '', error: err1, totalMs: Process:clockMs() - t0);
			Process:exit(status: 1);
		}
		if { !fileExists(path: resolvedSource) } then {
			local String is err2: 'Source file not found: ' . resolvedSource;
			reporter:diagnostic(severity: 'error', source: 'specbuild', message: "[specbuild] Error: {{err2}}");
			reporter:finished(ok: false, cancelled: false, exitCode: 1, command: command, output: '', bundlePath: '', error: err2, totalMs: Process:clockMs() - t0);
			Process:exit(status: 1);
		}

		local String is targetOut: if({ output != '' }, { output }, { paths:resolvePath(baseDir: configDir, relPath: 'bin/' . manifest:name) });
		if { Process:osName() == 'windows' && !targetOut:toLower():endsWith(suffix: '.exe') } then {
			targetOut: targetOut . '.exe';
		}
		reporter:sessionStart(command: command, manifestPath: configPath, name: manifest:name, version: manifest:version, source: resolvedSource, output: targetOut);
		local String is outParent: paths:dirOf(path: targetOut);
		if { outParent != '' && !fileExists(path: outParent) } then {
			Process:execute(command: 'mkdir', args: Array(['-p', outParent]));
		}

		local String is compiler: paths:resolveCompiler(custom: customCompiler);
		if { manifest:plugins:length() > 0 } then {
			reporter:stageStart(phase: 'plugins', label: 'Building compiler plugins');
			local PluginDriverBuilder is pdb: ();
			local String is customBin: pdb:buildForPlugins(
				configDir: configDir,
				plugins: manifest:plugins,
				includeDefaultPlugins: manifest:includeDefaultPlugins,
				baseCompiler: compiler
			);
			if { customBin == '' } then {
				reporter:diagnostic(severity: 'error', source: 'specbuild', message: "[specbuild] Error: {{pdb:errorMessage}}");
				reporter:finished(ok: false, cancelled: false, exitCode: 1, command: command, output: targetOut, bundlePath: '', error: pdb:errorMessage, totalMs: Process:clockMs() - t0);
				Process:exit(status: 1);
			}
			compiler: customBin;
			reporter:stageDone(phase: 'plugins', label: 'Compiler plugins ready');
		}
		local ThirdPartyLibsBuilder is libsBuilder: ();
		if { manifest:libs:length() > 0 } then {
			reporter:stageStart(phase: 'third_party', label: 'Preparing third-party libraries');
			times manifest:libs:length() { (Int is li)
				reporter:libStep(lib: libsBuilder:libNameAt(libs: manifest:libs, index: li), step: 'recipe', status: 'start');
			}
		}
		if { !libsBuilder:prepare(configDir: configDir, libs: manifest:libs) } then {
			reporter:diagnostic(severity: 'error', source: 'specbuild', message: "[specbuild] Error: {{libsBuilder:errorMessage}}");
			reporter:finished(ok: false, cancelled: false, exitCode: 1, command: command, output: targetOut, bundlePath: '', error: libsBuilder:errorMessage, totalMs: Process:clockMs() - t0);
			Process:exit(status: 1);
		}
		if { manifest:libs:length() > 0 } then {
			times manifest:libs:length() { (Int is li)
				reporter:libStep(lib: libsBuilder:libNameAt(libs: manifest:libs, index: li), step: 'recipe', status: 'done');
			}
			reporter:stageDone(phase: 'third_party', label: 'Third-party libraries ready');
		}
		times libsBuilder:bundledAssets:length() { (Int is bi)
			manifest:bundled:add(item: libsBuilder:bundledAssets:get(index: bi));
		}

		local String is resolvedIcon: if({ manifest:icon != '' }, { paths:resolvePath(baseDir: configDir, relPath: manifest:icon) }, { '' });
		local String is winResObj: installer:buildWindowsIconResource(iconPath: resolvedIcon);
		local Array of String is specArgs: :buildCompilerArgs(
			cli: cli, resolvedSource: resolvedSource, output: targetOut,
			configDir: configDir, sourceDirs: manifest:sourceDirs, libDirs: manifest:libDirs, flags: manifest:flags, winResObj: winResObj
		);
		times libsBuilder:linkObjs:length() { (Int is oi)
			specArgs:add(item: '--link-obj');
			specArgs:add(item: libsBuilder:linkObjs:get(index: oi));
		}
		times libsBuilder:linkArgs:length() { (Int is ai)
			specArgs:add(item: "--link-arg={{libsBuilder:linkArgs:get(index: ai)}}");
		}
		local Int is exitCode: :compileTarget(
			compiler: compiler, specArgs: specArgs, winResObj: winResObj, verbose: verbose, reporter: reporter
		);

		if { exitCode != 0 } then {
			reporter:finished(
				ok: false, cancelled: buildCancelled, exitCode: exitCode, command: command,
				output: targetOut, bundlePath: '', error: if({ buildCancelled }, { 'Build cancelled.' }, { "Build failed (exit {{exitCode}})" }),
				totalMs: Process:clockMs() - t0
			);
			Process:exit(status: exitCode);
		}
		if { libsBuilder:externalLibDirs:length() > 0 } then {
			local Int is stagedCount: libsBuilder:stageExternalLibs(targetOut: targetOut);
			reporter:substep(label: "Staged external libs next to {{targetOut}}", detail: "{{stagedCount}} updated");
		}
		reporter:stageStart(phase: 'bundle', label: 'Packing assets');
		local String is bundleBlob: bundler:buildBundleBlob(
			configDir: configDir, bundledCfg: manifest:bundled, appName: manifest:name, appVersion: manifest:version,
			appDescription: manifest:description, physicalPixelDimensions: manifest:physicalPixelDimensions, reporter: reporter
		);
		if { bundler:errorMessage != '' } then {
			reporter:diagnostic(severity: 'error', source: 'specbuild', message: bundler:errorMessage);
			reporter:finished(ok: false, cancelled: false, exitCode: 1, command: command, output: targetOut, bundlePath: '', error: bundler:errorMessage, totalMs: Process:clockMs() - t0);
			Process:exit(status: 1);
		}
		local String is bundleFmt: :resolveBundleFormat(cli: cli, command: command);
		local Boolean is wantBundle: bundleFmt != '';

		local String is builtAppBundle: '';
		if { Process:osName() == 'macos' && (resolvedIcon != '' || manifest:category != '' || manifest:fileExtensions:length() > 0 || wantBundle) } then {
			local String is appBundlePath: targetOut . '.app';
			local Boolean is bundledApp: installer:packageMacosAppBundle(
				bundlePath: appBundlePath, name: manifest:name, version: manifest:version, description: manifest:description,
				cleanExe: targetOut, bundleBlob: bundleBlob, iconPath: resolvedIcon, fileExtsCfg: manifest:fileExtensions
			);
			if { bundledApp } then {
				builtAppBundle: appBundlePath;
				reporter:substep(label: 'App bundle -> ' . appBundlePath, detail: 'APP');
			}
		}
		local String is cleanMacExe: if({ builtAppBundle != '' }, { builtAppBundle . '/Contents/MacOS/' . manifest:name }, { targetOut });
		if { !bundler:appendBundleBlob(output: targetOut, blob: bundleBlob, reporter: reporter) } then {
			reporter:diagnostic(severity: 'error', source: 'specbuild', message: bundler:errorMessage);
			reporter:finished(ok: false, cancelled: false, exitCode: 1, command: command, output: targetOut, bundlePath: builtAppBundle, error: bundler:errorMessage, totalMs: Process:clockMs() - t0);
			Process:exit(status: 1);
		}
		if { wantBundle && Process:osName() == 'macos' && builtAppBundle != '' } then {
			if { !installer:packageMacosArchive(bundleFmt: bundleFmt, builtAppBundle: builtAppBundle, output: targetOut, name: manifest:name, reporter: reporter) } then {
				reporter:diagnostic(severity: 'error', source: 'specbuild', message: installer:errorMessage);
				reporter:finished(ok: false, cancelled: false, exitCode: 1, command: command, output: targetOut, bundlePath: builtAppBundle, error: installer:errorMessage, totalMs: Process:clockMs() - t0);
				Process:exit(status: 1);
			}
		}
		reporter:stageDone(phase: 'bundle', label: 'Assets ready');
		reporter:finished(ok: true, cancelled: false, exitCode: 0, command: command, output: targetOut, bundlePath: builtAppBundle, error: '', totalMs: Process:clockMs() - t0);

		if { command == 'run' && !noLaunch } then {
			Process:exit(status: Process:execute(command: targetOut, args: Array()));
		}
		if { command == 'install' } then {
			installer:installApp(
				name: manifest:name, version: manifest:version, description: manifest:description, output: targetOut,
				cleanMacExe: cleanMacExe, bundleBlob: bundleBlob, iconPath: resolvedIcon,
				category: manifest:category, fileExtsCfg: manifest:fileExtensions, defaultExtsCfg: manifest:defaultExtensions
			);
		}
	}
}
