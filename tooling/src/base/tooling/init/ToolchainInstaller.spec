#! Package base:tooling:init
#! Installs Spec toolchain binaries, stdlib, specunit, and compiler sources, and writes `toolchain.json`.

## Builds remaining utilities via `specbuild`, installs binaries and stdlib/specunit/compiler sources,
## and writes `~/.config/spec/toolchain.json`.
Class is ToolchainInstaller{
	replace [String] is namespace: ['base', 'tooling', 'init'];

	replace [[String]] is using: [
		['base', 'data', ToolchainConfig],
		['base', 'struct', Array],
		['base', 'sys', [as Dir(), as File(), as Path(), as Process(), as Uri()]],
		['base', 'tooling', 'init', InstallResult]
	];

	local Function of Boolean is copyFile(String is src, String is dst){
		local String is raw: File:fileReadResult(path: src):unwrapOr(default: '');
		if { raw == '' && !File:fileExists(path: src) } then { return false; }
		return File:fileWriteResult(path: dst, content: raw):isOk();
	}

	local Function of Boolean is copyDirRecursive(String is srcDir, String is dstDir){
		if { !Dir:isDir(path: srcDir) } then { return false; }
		if { !Dir:makeDirAll(path: dstDir) } then { return false; }
		local Array of String is entries: Dir:dirList(path: srcDir);
		local Boolean is ok: true;
		each entries { (String is name)
			if { name != '.' && name != '..' && name != '.spec_cache' } then {
				local String is srcItem: Path:join(a: srcDir, b: name);
				local String is dstItem: Path:join(a: dstDir, b: name);
				if { Dir:isDir(path: srcItem) } then {
					if { !copyDirRecursive(srcDir: srcItem, dstDir: dstItem) } then { ok: false; }
				} else {
					if { !copyFile(src: srcItem, dst: dstItem) } then { ok: false; }
				}
			}
		}
		return ok;
	}

	local Function of String is defaultBinDir(){
		local String is home: Process:getEnv(key: 'HOME', default: '');
		if { home != '' } then { return Path:join(a: home, b: '.local/bin'); }
		local String is localApp: Process:getEnv(key: 'LOCALAPPDATA', default: '');
		if { localApp != '' } then { return Path:join(a: localApp, b: 'spec/bin'); }
		return '';
	}

	local Function of String is defaultShareDir(){
		local String is home: Process:getEnv(key: 'HOME', default: '');
		if { home != '' } then { return Path:join(a: home, b: '.local/share/spec'); }
		local String is localApp: Process:getEnv(key: 'LOCALAPPDATA', default: '');
		if { localApp != '' } then { return Path:join(a: localApp, b: 'spec'); }
		return '';
	}

	local Function of Boolean is pathContains(String is dir){
		local String is pathEnv: Process:getEnv(key: 'PATH', default: '');
		if { pathEnv == '' || dir == '' } then { return false; }
		local String is sep: if({ Path:isAbsolute(path: dir) && dir:contains(needle: ':') }, { ';' }, { ':' });
		local Boolean is found: false;
		local Array of String is parts: pathEnv:split(delimiter: sep);
		each parts { (String is p)
			if { p:trim() == dir } then { found: true; }
		}
		return found;
	}

	local Function of Boolean is ensureUtilityBuilt(String is repoRoot, String is specbuildBin, String is manifestRel, String is outRel){
		local String is outPath: Path:join(a: repoRoot, b: outRel);
		if { File:fileExists(path: outPath) } then { return true; }
		local String is manifestPath: Path:join(a: repoRoot, b: manifestRel);
		if { !File:fileExists(path: manifestPath) } then { return true; }
		return Process:execute(command: specbuildBin, args: Array([manifestPath])) == 0;
	}

	local Function is installAgenticShare(String is repoRoot, String is agenticDst){
		if { !ToolchainConfig:isAgenticDir(dir: repoRoot) } then { return; }
		local String is agenticDocsDir: Path:join(a: agenticDst, b: 'docs');
		local String is agenticSkillDir: Path:join(a: agenticDst, b: '.agents/skills/spec-arch-review');
		local String is agenticHooksDir: Path:join(a: agenticDst, b: '.agents/hooks');
		Dir:makeDirAll(path: agenticDocsDir);
		Dir:makeDirAll(path: agenticSkillDir);
		Dir:makeDirAll(path: agenticHooksDir);
		local Array of String is rootDocs: Array([
			'AGENTS.md', 'KNOWLEDGE-SPEC.md', 'KNOWLEDGE-SPECDEV.md',
			'ARCHITECTURE-SPEC.md', 'SPEC-DEBUGGING.md'
		]);
		each rootDocs { (String is docName)
			local String is srcDoc: Path:join(a: repoRoot, b: docName);
			if { File:fileExists(path: srcDoc) } then {
				copyFile(src: srcDoc, dst: Path:join(a: agenticDst, b: docName));
			}
		}
		local String is styleSrc: Path:join(a: repoRoot, b: 'docs/STYLE-GUIDE.md');
		if { File:fileExists(path: styleSrc) } then {
			copyFile(src: styleSrc, dst: Path:join(a: agenticDocsDir, b: 'STYLE-GUIDE.md'));
		}
		local String is skillSrc: Path:join(a: repoRoot, b: '.agents/skills/spec-arch-review/SKILL.md');
		if { File:fileExists(path: skillSrc) } then {
			copyFile(src: skillSrc, dst: Path:join(a: agenticSkillDir, b: 'SKILL.md'));
		}
		local String is hooksJsonSrc: Path:join(a: repoRoot, b: '.agents/hooks.json');
		if { File:fileExists(path: hooksJsonSrc) } then {
			copyFile(src: hooksJsonSrc, dst: Path:join(a: agenticDst, b: '.agents/hooks.json'));
		}
		local String is nudgeSrc: Path:join(a: repoRoot, b: '.agents/hooks/spec_review_nudge.sh');
		if { File:fileExists(path: nudgeSrc) } then {
			copyFile(src: nudgeSrc, dst: Path:join(a: agenticHooksDir, b: 'spec_review_nudge.sh'));
		}
	}

	## Installs the Spec toolchain from [repoRoot] into [prefix] (or `~/.local` when empty).
	Function of InstallResult is install(String is repoRoot: '.', String is prefix: '', Boolean is writeConfig: true){
		local InstallResult is res: ();
		if { !ToolchainConfig:isStdlibDir(dir: Path:join(a: repoRoot, b: 'stdlib/src')) } then {
			res:errorMessage: "Could not find 'stdlib/src' under '{{repoRoot}}'. Run 'specinit install' from the spec-lang repository root.";
			return res;
		}

		local String is exeSuf: Uri:exeSuffix();
		local String is specbuildBin: Path:join(a: repoRoot, b: "bin/specbuild{{exeSuf}}");
		if { !File:fileExists(path: specbuildBin) } then {
			res:errorMessage: "Missing '{{specbuildBin}}'. Build specbuild first with bin/spec.";
			return res;
		}

		if { !ensureUtilityBuilt(repoRoot: repoRoot, specbuildBin: specbuildBin, manifestRel: 'utilities/specunit/specunit.json', outRel: "bin/specunit{{exeSuf}}") } then {
			res:errorMessage: 'Failed to build specunit.';
			return res;
		}
		if { !ensureUtilityBuilt(repoRoot: repoRoot, specbuildBin: specbuildBin, manifestRel: 'utilities/speclint/speclint.json', outRel: "bin/speclint{{exeSuf}}") } then {
			res:errorMessage: 'Failed to build speclint.';
			return res;
		}
		if { !ensureUtilityBuilt(repoRoot: repoRoot, specbuildBin: specbuildBin, manifestRel: 'utilities/specdbg/specdbg.json', outRel: "bin/specdbg{{exeSuf}}") } then {
			res:errorMessage: 'Failed to build specdbg.';
			return res;
		}
		if { !ensureUtilityBuilt(repoRoot: repoRoot, specbuildBin: specbuildBin, manifestRel: 'utilities/spechook/spechook.json', outRel: "bin/spechook{{exeSuf}}") } then {
			res:errorMessage: 'Failed to build spechook.';
			return res;
		}
		if { !ensureUtilityBuilt(repoRoot: repoRoot, specbuildBin: specbuildBin, manifestRel: 'utilities/specbind/specbind.json', outRel: "bin/specbind{{exeSuf}}") } then {
			res:errorMessage: 'Failed to build specbind.';
			return res;
		}

		local String is binDir: if({ prefix != '' }, { Path:join(a: prefix, b: 'bin') }, { defaultBinDir() });
		local String is shareDir: if({ prefix != '' }, { Path:join(a: prefix, b: 'share/spec') }, { defaultShareDir() });
		if { binDir == '' || shareDir == '' } then {
			res:errorMessage: 'Could not determine install directories (HOME / LOCALAPPDATA unset).';
			return res;
		}
		if { !Dir:makeDirAll(path: binDir) || !Dir:makeDirAll(path: shareDir) } then {
			res:errorMessage: "Could not create install directories under '{{binDir}}' / '{{shareDir}}'.";
			return res;
		}

		local Array of String is bins: Array(['spec', 'specbuild', 'specinit', 'specunit', 'speclint', 'specdbg', 'spechook', 'specbind']);
		local Int is count: 0;
		each bins { (String is bName)
			local String is srcBin: Path:join(a: repoRoot, b: "bin/{{bName}}{{exeSuf}}");
			if { File:fileExists(path: srcBin) } then {
				local String is dstBin: Path:join(a: binDir, b: "{{bName}}{{exeSuf}}");
				if { copyFile(src: srcBin, dst: dstBin) } then {
					if { exeSuf == '' } then {
						Process:execute(command: 'chmod', args: Array(['+x', dstBin]));
					}
					count: count + 1;
				}
			}
		}

		local String is stdDst: Path:join(a: shareDir, b: 'stdlib/src');
		local String is unitDst: Path:join(a: shareDir, b: 'specunit/src');
		local String is compDst: Path:join(a: shareDir, b: 'compiler/src');
		local String is rtDst: Path:join(a: shareDir, b: 'compiler/runtime');
		local String is toolDst: Path:join(a: shareDir, b: 'tooling/src');
		local String is pluginDst: Path:join(a: shareDir, b: 'pluginlib');
		local String is agenticDst: Path:join(a: shareDir, b: 'agentic');
		if { !copyDirRecursive(srcDir: Path:join(a: repoRoot, b: 'stdlib/src'), dstDir: stdDst) } then {
			res:errorMessage: "Failed to copy stdlib/src to '{{stdDst}}'.";
			return res;
		}
		if { !copyDirRecursive(srcDir: Path:join(a: repoRoot, b: 'utilities/specunit/src'), dstDir: unitDst) } then {
			res:errorMessage: "Failed to copy utilities/specunit/src to '{{unitDst}}'.";
			return res;
		}
		if { !copyDirRecursive(srcDir: Path:join(a: repoRoot, b: 'compiler/src'), dstDir: compDst) } then {
			res:errorMessage: "Failed to copy compiler/src to '{{compDst}}'.";
			return res;
		}
		if { !copyDirRecursive(srcDir: Path:join(a: repoRoot, b: 'compiler/runtime'), dstDir: rtDst) } then {
			res:errorMessage: "Failed to copy compiler/runtime to '{{rtDst}}'.";
			return res;
		}
		if { !copyDirRecursive(srcDir: Path:join(a: repoRoot, b: 'tooling/src'), dstDir: toolDst) } then {
			res:errorMessage: "Failed to copy tooling/src to '{{toolDst}}'.";
			return res;
		}
		local String is pluginSrc: Path:join(a: repoRoot, b: 'pluginlib');
		if { Dir:isDir(path: pluginSrc) && !copyDirRecursive(srcDir: pluginSrc, dstDir: pluginDst) } then {
			res:errorMessage: "Failed to copy pluginlib to '{{pluginDst}}'.";
			return res;
		}

		installAgenticShare(repoRoot: repoRoot, agenticDst: agenticDst);

		if { writeConfig } then {
			ToolchainConfig(
				binDir: binDir, stdlibDir: stdDst, specunitDir: unitDst,
				compilerDir: compDst, toolingDir: toolDst, pluginlibDir: pluginDst, agenticDir: agenticDst
			):save();
		}

		res:ok: true;
		res:binDir: binDir;
		res:shareDir: shareDir;
		res:configPath: ToolchainConfig:configPath();
		res:binInPath: pathContains(dir: binDir);
		res:installedBins: count;
		return res;
	}
}
