#! Package specbuild
#! SpecBuild CLI composition root — manifest-driven project compilation,
#! asset bundling, platform packaging/installation, testing, and linting.

Class is SpecBuild{
	replace [String] is namespace: ['specbuild'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'cli', 'cleo', [Cleo, CleoColor, CleoSection]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'tooling', 'build', PluginDriverBuilder],
		['specbuild', 'coordinator', [AppInstaller, AssetBundler, ThirdPartyLibsBuilder]],
		['specbuild', 'model', [BuildManifest, TestsManifest]],
		['specbuild', 'util', BuildPaths]
	];

	BuildPaths is paths: ();
	AssetBundler is bundler: ();
	AppInstaller is installer: ();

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
			:runCleanCommand(output: output, configDir: configDir, name: manifest:name);
			return;
		}
		if { command == 'lint' } then {
			:runLintCommand(name: manifest:name, configDir: configDir, customLinter: customLinter, sourceDirs: manifest:sourceDirs);
			return;
		}
		if { command == 'test' } then {
			:runTestCommand(name: manifest:name, configDir: configDir, customCompiler: customCompiler, sourceDirs: manifest:sourceDirs, testsCfg: manifest:tests);
			return;
		}

		:runBuildFlow(
			cli: cli,
			args: args,
			command: command,
			verbose: verbose,
			configPath: configPath,
			configDir: configDir,
			manifest: manifest,
			output: output,
			customCompiler: customCompiler
		);
	}

	local Function of Boolean is isKnownCommand(String is cmd){
		return cmd == 'build' || cmd == 'run' || cmd == 'bundle' || cmd == 'install'
			|| cmd == 'test' || cmd == 'clean' || cmd == 'lint' || cmd == 'help';
	}

	local Function is runCleanCommand(String is output, String is configDir, String is name){
		local String is target: if({ output != '' }, { output }, { paths:resolvePath(baseDir: configDir, relPath: 'bin/' . name) });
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

	local Function is runLintCommand(String is name, String is configDir, String is customLinter, Array of String is sourceDirs){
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
		Output:line("[specbuild] Linting {{name}} via {{linter}}");
		Process:exit(status: Process:execute(command: linter, args: lintArgs));
	}

	local Function is runTestCommand(String is name, String is configDir, String is customCompiler, Array of String is sourceDirs, TestsManifest is testsCfg){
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
		Output:line("[specbuild] Running tests for {{name}} via {{runner}}");
		Process:exit(status: Process:execute(command: runner, args: testArgs));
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
		String is name,
		String is version,
		String is resolvedSource,
		String is output,
		String is winResObj,
		Boolean is verbose
	){
		local Cleo is prepUi: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is prepSec: prepUi:addToolSection(title: " Building · {{name}} v{{version}} ");
		prepSec:addLine(text: 'Source: ' . resolvedSource, color: CleoColor:ansi(code: 250), rightText: 'Output: ' . output);
		if { verbose } then {
			local Array of String is cmdParts: Array([compiler]);
			times specArgs:length() { (Int is ai)
				cmdParts:add(item: specArgs:get(index: ai, default: ''));
			}
			prepSec:addLine(text: "Command: {{cmdParts:join(separator: ' ')}}", color: CleoColor:ansi(code: 245));
		}
		prepUi:render();

		local Int is exitCode: Process:execute(command: compiler, args: specArgs);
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
		String is configPath,
		String is configDir,
		BuildManifest is manifest,
		String is output,
		String is customCompiler
	){
		local String is resolvedSource: paths:resolvePath(baseDir: configDir, relPath: manifest:source);
		if { resolvedSource == '' } then {
			Stderr:line('[specbuild] Error: Missing required property \"source\" in ' . configPath);
			Process:exit(status: 1);
		}
		if { !fileExists(path: resolvedSource) } then {
			Stderr:line('[specbuild] Error: Source file not found: ' . resolvedSource);
			Process:exit(status: 1);
		}

		local String is targetOut: if({ output != '' }, { output }, { paths:resolvePath(baseDir: configDir, relPath: 'bin/' . manifest:name) });
		if { Process:osName() == 'windows' && !targetOut:toLower():endsWith(suffix: '.exe') } then {
			targetOut: targetOut . '.exe';
		}
		local String is outParent: paths:dirOf(path: targetOut);
		if { outParent != '' && !fileExists(path: outParent) } then {
			Process:execute(command: 'mkdir', args: Array(['-p', outParent]));
		}

		local String is compiler: paths:resolveCompiler(custom: customCompiler);
		if { manifest:plugins:length() > 0 } then {
			local PluginDriverBuilder is pdb: ();
			local String is customBin: pdb:buildForPlugins(
				configDir: configDir,
				plugins: manifest:plugins,
				includeDefaultPlugins: manifest:includeDefaultPlugins,
				baseCompiler: compiler
			);
			if { customBin == '' } then {
				Stderr:line("[specbuild] Error: {{pdb:errorMessage}}");
				Process:exit(status: 1);
			}
			compiler: customBin;
		}
		local ThirdPartyLibsBuilder is libsBuilder: ();
		if { !libsBuilder:prepare(configDir: configDir, libs: manifest:libs) } then {
			Stderr:line("[specbuild] Error: {{libsBuilder:errorMessage}}");
			Process:exit(status: 1);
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
			compiler: compiler, specArgs: specArgs, name: manifest:name, version: manifest:version,
			resolvedSource: resolvedSource, output: targetOut, winResObj: winResObj, verbose: verbose
		);

		local Cleo is ui: Cleo:toolUi(title: ' specbuild ');
		local CleoSection is bSec: ui:addToolSection(title: " Build · {{manifest:name}} v{{manifest:version}} ");
		bSec:addLine(text: 'Source: ' . resolvedSource, color: CleoColor:ansi(code: 250), rightText: 'Output: ' . targetOut);
		if { exitCode != 0 } then {
			bSec:addLine(text: "Build failed (exit {{exitCode}})", color: CleoColor:ansi(code: 203), rightText: '✖ FAILED');
			ui:render();
			Process:exit(status: exitCode);
		}
		local String is bundleBlob: bundler:buildBundleBlob(
			configDir: configDir, bundledCfg: manifest:bundled, appName: manifest:name, appVersion: manifest:version,
			appDescription: manifest:description, physicalPixelDimensions: manifest:physicalPixelDimensions, bSec: bSec
		);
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
				bSec:addLine(text: 'App bundle -> ' . appBundlePath, color: CleoColor:ansi(code: 250), rightText: 'APP');
			}
		}
		local String is cleanMacExe: if({ builtAppBundle != '' }, { builtAppBundle . '/Contents/MacOS/' . manifest:name }, { targetOut });
		bundler:appendBundleBlob(output: targetOut, blob: bundleBlob, bSec: bSec);
		if { wantBundle && Process:osName() == 'macos' && builtAppBundle != '' } then {
			installer:packageMacosArchive(bundleFmt: bundleFmt, builtAppBundle: builtAppBundle, output: targetOut, name: manifest:name, ui: ui, bSec: bSec);
		}
		bSec:addLine(text: 'Build succeeded -> ' . targetOut, color: CleoColor:ansi(code: 252), rightText: '✔ BUILT');
		ui:render();

		if { command == 'run' } then {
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
