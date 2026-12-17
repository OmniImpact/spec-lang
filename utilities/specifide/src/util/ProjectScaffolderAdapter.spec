#! Package specifide:util
#! Filesystem & `specinit` ([ProjectScaffolder]) adapter for [IProjectScaffolderPort].

## Executes toolchain detection, file planning, and `specinit` + template generation.
Class of IProjectScaffolderPort is ProjectScaffolderAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'data', ToolchainConfig],
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Path(), as Process()]],
		['base', 'tooling', 'init', [ProjectScaffolder, ScaffoldResult]],
		['specifide', 'model', [IdeState, PlannedFile, WizardConfig]],
		['specifide', 'coordinator', 'interfaces', IProjectScaffolderPort],
		['specifide', 'util', ProjectTemplateGenerator]
	];

	local Function of String is findBinary(String is name){
		if { File:fileExists(path: "bin/{{name}}") } then {
			return "bin/{{name}}";
		}
		return name;
	}

	local Function of String is parentDir(String is path){
		local Int is lastSep: -1;
		times path:length() { (Int is i)
			local String is ch: path:substring(start: i, end: i + 1);
			if { ch == '/' || ch == '\\' } then { lastSep: i; }
		}
		if { lastSep <= 0 } then { return ''; }
		return path:substring(start: 0, end: lastSep);
	}

	local Function of Array of String is listDirTreeEntries(String is rootDir, String is prefix, Int is depth){
		local Array of String is out: Array();
		if { depth > 3 || !Dir:isDir(path: rootDir) } then { return out; }
		local Array of String is entries: Dir:dirList(path: rootDir);
		times entries:length() { (Int is i)
			if { out:length() >= 200 } then { return out; }
			local String is name: entries:get(index: i);
			if { name != '.' && name != '..' && name != '.git' } then {
				local String is rel: if({ prefix == '' }, { name }, { "{{prefix}}/{{name}}" });
				local String is full: Path:join(a: rootDir, b: name);
				if { Dir:isDir(path: full) } then {
					out:add(item: "{{rel}}/");
					local Array of String is sub: listDirTreeEntries(rootDir: full, prefix: rel, depth: depth + 1);
					times sub:length() { (Int is j)
						if { out:length() < 200 } then { out:add(item: sub:get(index: j)); }
					}
				} else {
					out:add(item: rel);
				}
			}
		}
		return out;
	}

	replace Function is prepareWizardConfig(WizardConfig is cfg, String is dirPath){
		local String is stdDir: ToolchainConfig:resolveStdlibDir(projectDir: dirPath);
		if { stdDir == '' && ToolchainConfig:isStdlibDir(dir: 'stdlib/src') } then {
			stdDir: 'stdlib/src';
		}
		local Array of String is entries: listDirTreeEntries(rootDir: dirPath, prefix: '', depth: 0);
		cfg:resetForDirectory(
			dirPath: dirPath,
			defaultName: IdeState:dirDisplayName(dirPath: dirPath),
			entries: entries,
			detectedStdlib: stdDir,
			detectedLint: findBinary(name: 'speclint'),
			detectedUnit: findBinary(name: 'specunit'),
			detectedBuild: findBinary(name: 'specbuild')
		);
	}

	replace Function of Array of String is plannedRelativePaths(WizardConfig is cfg){
		local Array of String is out: Array([
			'.gitignore',
			'AGENTS.md',
			'ARCHITECTURE-SPEC.md',
			'KNOWLEDGE-SPEC.md',
			'KNOWLEDGE-SPECDEV.md',
			'SPEC-DEBUGGING.md',
			'docs/STYLE-GUIDE.md',
			'.agents/hooks.json',
			'.agents/hooks/spec_review_nudge.sh',
			'.agents/skills/spec-arch-review/SKILL.md'
		]);
		local Array of PlannedFile is gen: ProjectTemplateGenerator:generateFiles(cfg: cfg);
		times gen:length() { (Int is i)
			out:add(item: gen:get(index: i):relPath);
		}
		return out;
	}

	replace Function of String is createProject(WizardConfig is cfg){
		local String is target: cfg:targetDir;
		local ProjectScaffolder is scaffolder: ();
		local ScaffoldResult is res: scaffolder:scaffold(
			targetPath: target,
			isLib: false,
			isGui: false,
			isAgentic: true,
			force: false,
			isEmpty: true
		);
		if { !res:ok } then {
			return res:errorMessage;
		}

		local String is defaultManifest: res:manifestPath;
		local String is chosenManifest: Path:join(a: target, b: cfg:manifestFileName());
		if { defaultManifest != '' && defaultManifest != chosenManifest && File:fileExists(path: defaultManifest) } then {
			File:fileRemove(path: defaultManifest);
		}

		local Array of PlannedFile is files: ProjectTemplateGenerator:generateFiles(cfg: cfg);
		times files:length() { (Int is i)
			local PlannedFile is pf: files:get(index: i);
			local String is fullPath: Path:join(a: target, b: pf:relPath);
			local String is dir: parentDir(path: fullPath);
			if { dir != '' && !Dir:isDir(path: dir) } then {
				Dir:makeDirAll(path: dir);
			}
			if { !File:fileWriteResult(path: fullPath, content: pf:content):isOk() } then {
				return "Failed to write '{{pf:relPath}}'.";
			}
		}
		return '';
	}
}
