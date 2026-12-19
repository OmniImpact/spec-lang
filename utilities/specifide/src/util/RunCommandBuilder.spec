#! Package specifide:util
#! Pure builder converting a [RunConfig] and [EntryPointInfo] into a quoted shell command.

## Builds `specbuild` or direct `spec` commands executed inside the `Terminals` tool window.
Class is RunCommandBuilder{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', Json],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File(), as Process()]],
		['base', 'tooling', 'build', BuildManifest],
		['specifide', 'model', [AppKind, BuildLaunchPlan, EntryPointInfo, RunCommandKind, RunConfig, RunLtoMode]],
		['specifide', 'util', IdePaths]
	];

	## Quotes a single CLI token safely for the active platform shell.
	held Function of String is quoteArg(String is arg){
		if { arg == '' } then {
			return if({ Process:osName() == 'windows' }, { '""' }, { "''" });
		}
		if { Process:osName() == 'windows' } then {
			if { !arg:contains(needle: ' ') && !arg:contains(needle: '"') && !arg:contains(needle: '\t') } then {
				return arg;
			}
			local String is escWin: arg:sReplaceAll(search: '"', replacement: '\\"');
			return "\"{{escWin}}\"";
		}
		local Boolean is safe: true;
		times arg:length() { (Int is i)
			local Int is b: arg:byteAt(index: i) & 255;
			local Boolean is isAlnum: (b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122);
			local Boolean is isSafeSym: b == 45 || b == 95 || b == 46 || b == 47 || b == 58 || b == 61 || b == 43;
			if { !isAlnum && !isSafeSym } then {
				safe: false;
			}
		}
		if { safe } then { return arg; }
		local String is escPosix: arg:sReplaceAll(search: "'", replacement: "'\\''");
		return "'{{escPosix}}'";
	}

	held local Function of String is joinQuoted(Array of String is parts){
		local Array of String is quoted: Array();
		times parts:length() { (Int is i)
			quoted:add(item: RunCommandBuilder:quoteArg(arg: parts:get(index: i)));
		}
		return quoted:join(separator: ' ');
	}

	held local Function is appendWhitespaceTokens(Array of String is dst, String is raw){
		local Array of String is toks: raw:trim():split(delimiter: ' ');
		times toks:length() { (Int is i)
			local String is t: toks:get(index: i):trim();
			if { t != '' } then {
				dst:add(item: t);
			}
		}
	}

	held local Function of Array of String is readManifestLibDirs(String is manifestPath){
		local Array of String is out: Array();
		if { manifestPath == '' || !File:fileExists(path: manifestPath) } then { return out; }
		local String is raw: File:fileReadResult(path: manifestPath):unwrapOr(default: '');
		if { raw:trim() == '' } then { return out; }
		local Json is j: ();
		local Map of Any is root: Map();
		try {
			root: j:parseObjectText(text: raw);
		} guard { (SpecError is _err) of Any
			return out;
		}
		local Array of Any is arr: j:getArray(obj: root, key: 'libDirs');
		times arr:length() { (Int is i)
			local String is val: j:getStringAt(arr: arr, index: i):trim();
			if { val != '' } then {
				out:add(item: val);
			}
		}
		return out;
	}

	held local Function of String is resolveOutputPath(String is projectDir, BuildManifest is mf, EntryPointInfo is entry){
		if { !entry:isManifestSource && entry:filePath != '' } then {
			local String is cls: if({ entry:className != '' }, { entry:className }, { 'app' });
			local String is runDir: IdePaths:joinPath(dirPath: projectDir, entry: '.specifide/run');
			Dir:makeDirAll(path: runDir);
			local String is out: IdePaths:joinPath(dirPath: runDir, entry: cls);
			if { Process:osName() == 'windows' } then { return "{{out}}.exe"; }
			return out;
		}
		local String is rawOut: if({ mf:ok && mf:output != '' }, { mf:output }, { "bin/{{mf:name}}" });
		local String is full: if({ rawOut:startsWith(prefix: '/') || rawOut:contains(needle: ':') }, {
			rawOut
		}, {
			IdePaths:joinPath(dirPath: projectDir, entry: rawOut)
		});
		if { Process:osName() == 'windows' && !full:toLower():endsWith(suffix: '.exe') } then {
			return "{{full}}.exe";
		}
		return full;
	}

	## Builds the effective working directory for [cfg] (defaulting to [projectDir]).
	held Function of String is resolveWorkingDir(String is projectDir, RunConfig is cfg){
		local String is wd: cfg:workingDir:trim();
		if { wd == '' } then { return projectDir; }
		if { wd:startsWith(prefix: '/') || wd:contains(needle: ':') } then { return wd; }
		return IdePaths:joinPath(dirPath: projectDir, entry: wd);
	}

	held local Function of Array of String is buildDirectArgs(
		String is projectDir,
		String is manifestPath,
		BuildManifest is mf,
		EntryPointInfo is entry,
		RunConfig is cfg,
		String is outBin,
		Boolean is jsonOutput,
		Boolean is forceNoCache
	){
		local Array of String is args: Array(['-i', entry:filePath, '-o', outBin]);
		if { jsonOutput } then {
			args:add(item: '--output-format');
			args:add(item: 'json');
		}
		if { cfg:debug } then { args:add(item: '--debug'); }
		if { cfg:optLevel:trim() != '' } then {
			args:add(item: '--opt');
			args:add(item: cfg:optLevel:trim());
		} else if { cfg:release && !cfg:debug } then {
			args:add(item: '--opt');
			args:add(item: 's');
		}
		if { !cfg:debug && cfg:lto == RunLtoMode:ON } then { args:add(item: '--lto'); }
		if { cfg:noCache || forceNoCache } then { args:add(item: '--no-cache'); }
		if { mf:ok } then {
			times mf:sourceDirs:length() { (Int is i)
				local String is sd: mf:sourceDirs:get(index: i):trim();
				if { sd != '' } then {
					args:add(item: '-s');
					args:add(item: if({ sd:startsWith(prefix: '/') }, { sd }, { IdePaths:joinPath(dirPath: projectDir, entry: sd) }));
				}
			}
			local Array of String is libDirs: RunCommandBuilder:readManifestLibDirs(manifestPath: manifestPath);
			times libDirs:length() { (Int is i)
				local String is ld: libDirs:get(index: i);
				args:add(item: '--lib-dir');
				args:add(item: if({ ld:startsWith(prefix: '/') }, { ld }, { IdePaths:joinPath(dirPath: projectDir, entry: ld) }));
			}
			times mf:flags:length() { (Int is i)
				local String is fl: mf:flags:get(index: i):trim();
				if { fl != '' } then { args:add(item: fl); }
			}
		}
		RunCommandBuilder:appendWhitespaceTokens(dst: args, raw: cfg:extraFlags);
		return args;
	}

	held local Function of String is buildDirectCommand(
		String is projectDir,
		String is manifestPath,
		BuildManifest is mf,
		EntryPointInfo is entry,
		RunConfig is cfg,
		RunCommandKind is cmd
	){
		local String is compiler: if({ cfg:customCompiler:trim() != '' }, {
			cfg:customCompiler:trim()
		}, {
			if({ mf:ok && mf:compiler:trim() != '' }, { mf:compiler:trim() }, { 'spec' })
		});
		local String is outBin: RunCommandBuilder:resolveOutputPath(projectDir: projectDir, mf: mf, entry: entry);
		local Array of String is args: Array([compiler]);
		local Array of String is flags: RunCommandBuilder:buildDirectArgs(
			projectDir: projectDir,
			manifestPath: manifestPath,
			mf: mf,
			entry: entry,
			cfg: cfg,
			outBin: outBin,
			jsonOutput: false,
			forceNoCache: false
		);
		times flags:length() { (Int is i) args:add(item: flags:get(index: i)); }
		local String is buildCmd: RunCommandBuilder:joinQuoted(parts: args);
		if { cmd == RunCommandKind:BUILD } then { return buildCmd; }
		local Array of String is execParts: Array([outBin]);
		RunCommandBuilder:appendWhitespaceTokens(dst: execParts, raw: cfg:programArgs);
		return "{{buildCmd}} && {{RunCommandBuilder:joinQuoted(parts: execParts)}}";
	}

	## Resolves [toolName] beside the running `specifide` executable first, falling back to `PATH`.
	held local Function of String is resolveToolBinary(String is toolName){
		if { toolName == '' || toolName:contains(needle: '/') || toolName:contains(needle: '\\') } then {
			return toolName;
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' } then {
			local String is sibling: "{{exeDir}}/{{toolName}}";
			if { File:fileExists(path: sibling) } then { return sibling; }
			local String is siblingExe: "{{exeDir}}/{{toolName}}.exe";
			if { File:fileExists(path: siblingExe) } then { return siblingExe; }
		}
		return toolName;
	}

	## Builds a headless NDJSON [BuildLaunchPlan] for executing [cfg] in the `Build` tab (and optional post-build launch).
	held Function of BuildLaunchPlan is buildHeadlessPlan(
		String is projectDir,
		String is manifestPath,
		EntryPointInfo is entry,
		RunConfig is cfg,
		RunCommandKind is commandOverride: RunCommandKind:RUN,
		Boolean is useOverride: false,
		Boolean is forceNoCache: false
	){
		local RunCommandKind is cmd: if({ useOverride }, { commandOverride }, { cfg:command });
		local BuildManifest is mf: ();
		if { manifestPath != '' } then {
			mf: BuildManifest():load(path: manifestPath);
		}
		local String is wd: RunCommandBuilder:resolveWorkingDir(projectDir: projectDir, cfg: cfg);
		local Array of String is progArgs: Array();
		RunCommandBuilder:appendWhitespaceTokens(dst: progArgs, raw: cfg:programArgs);
		local String is title: if({ entry:className != '' }, { entry:className }, { if({ mf:ok && mf:name != '' }, { mf:name }, { cfg:name }) });
		local AppKind is ak: if({ entry:appKind != AppKind:UNKNOWN }, { entry:appKind }, { AppKind:CLI_TUI });

		local Boolean is runNonManifestEntry: (cmd == RunCommandKind:RUN || cmd == RunCommandKind:BUILD)
			&& entry:filePath != '' && !entry:isManifestSource;
		if { runNonManifestEntry } then {
			local String is rawCompiler: if({ cfg:customCompiler:trim() != '' }, {
				cfg:customCompiler:trim()
			}, {
				if({ mf:ok && mf:compiler:trim() != '' }, { mf:compiler:trim() }, { 'spec' })
			});
			local String is compiler: RunCommandBuilder:resolveToolBinary(toolName: rawCompiler);
			local String is outBin: RunCommandBuilder:resolveOutputPath(projectDir: projectDir, mf: mf, entry: entry);
			local Array of String is sArgs: RunCommandBuilder:buildDirectArgs(
				projectDir: projectDir,
				manifestPath: manifestPath,
				mf: mf,
				entry: entry,
				cfg: cfg,
				outBin: outBin,
				jsonOutput: true,
				forceNoCache: forceNoCache
			);
			return BuildLaunchPlan(
				buildCommand: compiler,
				buildArgs: sArgs,
				workingDir: wd,
				binaryPath: outBin,
				programArgs: progArgs,
				title: title,
				commandKind: cmd,
				appKind: ak,
				launchMode: cfg:launchMode,
				launchAfterBuild: cmd == RunCommandKind:RUN
			);
		}

		if { cmd == RunCommandKind:LINT && cfg:customLinter:trim() != '' } then {
			local Array of String is lintArgs: Array();
			if { mf:ok && mf:sourceDirs:length() > 0 } then {
				times mf:sourceDirs:length() { (Int is i)
					local String is sd: mf:sourceDirs:get(index: i):trim();
					if { sd != '' } then {
						lintArgs:add(item: '-t');
						lintArgs:add(item: if({ sd:startsWith(prefix: '/') }, { sd }, { IdePaths:joinPath(dirPath: projectDir, entry: sd) }));
					}
				}
			} else {
				lintArgs:add(item: '-t');
				lintArgs:add(item: projectDir);
			}
			RunCommandBuilder:appendWhitespaceTokens(dst: lintArgs, raw: cfg:extraFlags);
			return BuildLaunchPlan(
				buildCommand: cfg:customLinter:trim(),
				buildArgs: lintArgs,
				workingDir: wd,
				binaryPath: '',
				programArgs: progArgs,
				title: title,
				commandKind: cmd,
				appKind: ak,
				launchMode: cfg:launchMode,
				launchAfterBuild: false
			);
		}

		local String is subCmd: if({ cmd == RunCommandKind:RUN }, { 'build' }, { RunConfig:commandKey(kind: cmd) });
		local Array of String is sbArgs: Array();
		if { manifestPath != '' } then {
			sbArgs:add(item: '-c');
			sbArgs:add(item: manifestPath);
		}
		sbArgs:add(item: subCmd);
		sbArgs:add(item: '--output-format');
		sbArgs:add(item: 'json');
		sbArgs:add(item: '--no-launch');
		if { cmd == RunCommandKind:RUN || cmd == RunCommandKind:BUILD } then {
			if { cfg:debug } then { sbArgs:add(item: '--debug'); }
			if { cfg:release && !cfg:debug } then { sbArgs:add(item: '--release'); }
			if { cfg:optLevel:trim() != '' } then {
				sbArgs:add(item: '--opt');
				sbArgs:add(item: cfg:optLevel:trim());
			}
			if { cfg:lto == RunLtoMode:ON } then { sbArgs:add(item: '--lto'); }
			if { cfg:lto == RunLtoMode:OFF } then { sbArgs:add(item: '--no-lto'); }
			if { cfg:noCache || forceNoCache } then { sbArgs:add(item: '--no-cache'); }
			if { cfg:verbose } then { sbArgs:add(item: '--verbose'); }
			RunCommandBuilder:appendWhitespaceTokens(dst: sbArgs, raw: cfg:extraFlags);
		}
		local String is binPath: RunCommandBuilder:resolveOutputPath(projectDir: projectDir, mf: mf, entry: EntryPointInfo());
		return BuildLaunchPlan(
			buildCommand: RunCommandBuilder:resolveToolBinary(toolName: 'specbuild'),
			buildArgs: sbArgs,
			workingDir: wd,
			binaryPath: binPath,
			programArgs: progArgs,
			title: title,
			commandKind: cmd,
			appKind: ak,
			launchMode: cfg:launchMode,
			launchAfterBuild: cmd == RunCommandKind:RUN
		);
	}

	## Builds the shell command string for executing [cfg] against [entry] in [projectDir].
	held Function of String is buildCommand(
		String is projectDir,
		String is manifestPath,
		EntryPointInfo is entry,
		RunConfig is cfg,
		RunCommandKind is commandOverride: RunCommandKind:RUN,
		Boolean is useOverride: false
	){
		local RunCommandKind is cmd: if({ useOverride }, { commandOverride }, { cfg:command });
		local BuildManifest is mf: ();
		if { manifestPath != '' } then {
			mf: BuildManifest():load(path: manifestPath);
		}
		local Boolean is runNonManifestEntry: (cmd == RunCommandKind:RUN || cmd == RunCommandKind:BUILD)
			&& entry:filePath != '' && !entry:isManifestSource;
		if { runNonManifestEntry } then {
			return RunCommandBuilder:buildDirectCommand(
				projectDir: projectDir,
				manifestPath: manifestPath,
				mf: mf,
				entry: entry,
				cfg: cfg,
				cmd: cmd
			);
		}
		if { cmd == RunCommandKind:LINT && cfg:customLinter:trim() != '' } then {
			local Array of String is lintArgs: Array([cfg:customLinter:trim()]);
			if { mf:ok && mf:sourceDirs:length() > 0 } then {
				times mf:sourceDirs:length() { (Int is i)
					local String is sd: mf:sourceDirs:get(index: i):trim();
					if { sd != '' } then {
						lintArgs:add(item: '-t');
						lintArgs:add(item: if({ sd:startsWith(prefix: '/') }, { sd }, { IdePaths:joinPath(dirPath: projectDir, entry: sd) }));
					}
				}
			} else {
				lintArgs:add(item: '-t');
				lintArgs:add(item: projectDir);
			}
			RunCommandBuilder:appendWhitespaceTokens(dst: lintArgs, raw: cfg:extraFlags);
			return RunCommandBuilder:joinQuoted(parts: lintArgs);
		}
		local Boolean is hasProgArgs: cmd == RunCommandKind:RUN && cfg:programArgs:trim() != '';
		local String is subCmd: if({ hasProgArgs }, { 'build' }, { RunConfig:commandKey(kind: cmd) });
		local Array of String is sbArgs: Array(['specbuild']);
		if { manifestPath != '' } then {
			sbArgs:add(item: '-c');
			sbArgs:add(item: manifestPath);
		}
		sbArgs:add(item: subCmd);
		if { cmd == RunCommandKind:RUN || cmd == RunCommandKind:BUILD } then {
			if { cfg:debug } then { sbArgs:add(item: '--debug'); }
			if { cfg:release && !cfg:debug } then { sbArgs:add(item: '--release'); }
			if { cfg:optLevel:trim() != '' } then {
				sbArgs:add(item: '--opt');
				sbArgs:add(item: cfg:optLevel:trim());
			}
			if { cfg:lto == RunLtoMode:ON } then { sbArgs:add(item: '--lto'); }
			if { cfg:lto == RunLtoMode:OFF } then { sbArgs:add(item: '--no-lto'); }
			if { cfg:noCache } then { sbArgs:add(item: '--no-cache'); }
			if { cfg:verbose } then { sbArgs:add(item: '--verbose'); }
			RunCommandBuilder:appendWhitespaceTokens(dst: sbArgs, raw: cfg:extraFlags);
		}
		local String is cmdLine: RunCommandBuilder:joinQuoted(parts: sbArgs);
		if { !hasProgArgs } then { return cmdLine; }
		local String is binPath: RunCommandBuilder:resolveOutputPath(projectDir: projectDir, mf: mf, entry: EntryPointInfo());
		local Array of String is execParts: Array([binPath]);
		RunCommandBuilder:appendWhitespaceTokens(dst: execParts, raw: cfg:programArgs);
		return "{{cmdLine}} && {{RunCommandBuilder:joinQuoted(parts: execParts)}}";
	}
}
