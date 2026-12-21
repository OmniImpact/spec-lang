#! specunit: suite
#! Unit tests for the SpecInit project scaffolder (utilities/specinit/src/SpecInit.spec).

Class of SpecUnitTest is TestSpecInit{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'data', as Json()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'sys', as Uri()]
	];

	replace [Str] is testGroup: ['utilities', 'specinit'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of String is dirOf(String is path){
		local String is dp: Uri:fromFilePath(filePath: path):dirPath();
		return Uri:fromFilePath(filePath: dp):toFilePath();
	}

	local Function of String is resolveRoot(){
		if { fileExists(path: 'utilities/specinit/src/SpecInit.spec') } then {
			return '.';
		}
		local String is specEnv: Process:getEnv(key: 'SPEC_BIN', default: '');
		if { specEnv != '' } then {
			local String is d: :dirOf(path: specEnv);
			if { fileExists(path: d . '/../utilities/specinit/src/SpecInit.spec') } then {
				return d . '/..';
			}
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/../utilities/specinit/src/SpecInit.spec') } then {
			return exeDir . '/..';
		}
		return '.';
	}

	local Function of String is resolveCompiler(String is root){
		local String is envBin: Process:getEnv(key: 'SPEC_BIN', default: '');
		if { envBin != '' && fileExists(path: envBin) } then {
			return envBin;
		}
		local String is exeSuf: Uri:exeSuffix();
		if { fileExists(path: root . '/bin/spec' . exeSuf) } then {
			return root . '/bin/spec' . exeSuf;
		}
		return 'bin/spec' . exeSuf;
	}

	local Function of String is resolveSpecInit(String is root){
		local String is exeSuf: Uri:exeSuffix();
		local String is cand: root . '/bin/specinit' . exeSuf;
		if { fileExists(path: cand) } then {
			return cand;
		}
		local String is specBin: :resolveCompiler(root: root);
		local String is tmpDir: :dirOf(path: Uri:tempFile());
		local String is built: tmpDir . '/specinit_test_bin' . exeSuf;
		Process:execute(command: specBin, args: Array(['--quiet', '-i', root . '/utilities/specinit/src/SpecInit.spec', '-o', built]));
		return built;
	}

	local Function is removeTree(String is root){
		if { root == '' || !Dir:isDir(path: root) } then { return; }
		local Array of String is stack: Array([root]);
		local Array of String is dirs: Array();
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			dirs:add(item: cur);
			local Array of String is entries: Dir:dirList(path: cur);
			each entries { (String is name)
				if { name != '.' && name != '..' } then {
					local String is full: cur . '/' . name;
					if { Dir:isDir(path: full) } then {
						stack:add(item: full);
					} else {
						File:fileRemove(path: full);
					}
				}
			}
		}
		local Int is i: dirs:length() - 1;
		while { i >= 0 } {
			Dir:removeDir(path: dirs:get(index: i));
			i: i - 1;
		}
	}

	Function is testHelpAndScaffoldAppAndLib(){
		local String is root: :resolveRoot();
		local String is si: :resolveSpecInit(root: root);
		Assert:isTrue(fileExists(path: si));
		if { !fileExists(path: si) } then {
			return;
		}

		local Int is helpCode: Process:execute(command: si, args: Array(['--help']));
		Assert:areEqualInt(0, helpCode);

		local String is pid: Process:getPid() as String;
		local String is tmpDir: :dirOf(path: Uri:tempFile());
		local String is appDir: tmpDir . '/specinit_app_' . pid;
		local String is libDir: tmpDir . '/specinit_lib_' . pid;

		local Int is appCode: Process:execute(command: si, args: Array([appDir, '--app', '--force']));
		Assert:areEqualInt(0, appCode);
		Assert:isTrue(fileExists(path: "{{appDir}}/specinit_app_{{pid}}.json"));
		Assert:isTrue(fileExists(path: appDir . '/.gitignore'));
		Assert:isTrue(fileExists(path: appDir . '/cli.json'));
		Assert:isTrue(fileExists(path: appDir . '/src/Main.spec'));
		Assert:isTrue(fileExists(path: appDir . '/tests/MainTest.spec'));

		local String is appManifestRaw: fileReadResult(path: "{{appDir}}/specinit_app_{{pid}}.json"):unwrapOr(default: '');
		local Any is parsedApp: Json:parse(text: appManifestRaw);
		Assert:areEqualString('src/Main.spec', Json:getString(obj: parsedApp, key: 'source'));

		# Without --force, re-running on existing project must fail cleanly (exit 1)
		local Int is dupCode: Process:execute(command: si, args: Array([appDir]));
		Assert:areEqualInt(1, dupCode);

		local Int is libCode: Process:execute(command: si, args: Array([libDir, '--lib', '--force']));
		Assert:areEqualInt(0, libCode);
		Assert:isTrue(fileExists(path: "{{libDir}}/specinit_lib_{{pid}}.json"));
		Assert:isTrue(fileExists(path: libDir . '/.gitignore'));
		local String is libManifestRaw: fileReadResult(path: "{{libDir}}/specinit_lib_{{pid}}.json"):unwrapOr(default: '');
		local Any is parsedLib: Json:parse(text: libManifestRaw);
		Assert:areEqualString('0.1.0', Json:getString(obj: parsedLib, key: 'version'));

		local String is guiDir: tmpDir . '/specinit_gui_' . pid;
		local Int is guiCode: Process:execute(command: si, args: Array([guiDir, '--gui', '--force']));
		Assert:areEqualInt(0, guiCode);
		Assert:isTrue(fileExists(path: "{{guiDir}}/specinit_gui_{{pid}}.json"));
		Assert:isTrue(fileExists(path: guiDir . '/cli.json'));
		Assert:isTrue(fileExists(path: guiDir . '/resources/icons/app-icon.svg'));
		Assert:isTrue(fileExists(path: guiDir . '/src/Main.spec'));
		Assert:isTrue(fileExists(path: guiDir . '/src/coordinator/interfaces/IAppCoordinator.spec'));
		Assert:isTrue(fileExists(path: guiDir . '/src/coordinator/AppCoordinator.spec'));
		Assert:isTrue(fileExists(path: guiDir . '/src/view/AppView.spec'));
		local String is guiViewRaw: fileReadResult(path: guiDir . '/src/view/AppView.spec'):unwrapOr(default: '');
		Assert:isTrue(guiViewRaw:contains(needle: 'Panel('));
		Assert:isTrue(fileExists(path: guiDir . '/tests/MainTest.spec'));
		local String is guiTestRaw: fileReadResult(path: guiDir . '/tests/MainTest.spec'):unwrapOr(default: '');
		Assert:isTrue(guiTestRaw:contains(needle: 'TestScope:SURFACE'));

		# Non-empty directory with non-conflicting files should succeed with --yes and preserve existing .gitignore
		local String is nonEmptyDir: tmpDir . '/specinit_nonempty_' . pid;
		File:fileRemove(path: "{{nonEmptyDir}}/specinit_nonempty_{{pid}}.json");
		File:fileRemove(path: "{{nonEmptyDir}}/src/Main.spec");
		File:fileRemove(path: "{{nonEmptyDir}}/tests/MainTest.spec");
		Dir:makeDirAll(path: nonEmptyDir);
		File:fileWrite(path: nonEmptyDir . '/README.md', content: "# Existing Readme\n");
		File:fileWrite(path: nonEmptyDir . '/.gitignore', content: "# custom ignore\n");
		local Int is nonEmptyCode: Process:execute(command: si, args: Array([nonEmptyDir, '--yes']));
		Assert:areEqualInt(0, nonEmptyCode);
		Assert:isTrue(fileExists(path: "{{nonEmptyDir}}/specinit_nonempty_{{pid}}.json"));
		Assert:areEqualString("# custom ignore\n", fileReadResult(path: nonEmptyDir . '/.gitignore'):unwrapOr(default: ''));

		# Conflicting Spec file (src/Main.spec) without manifest must still be rejected without --force
		local String is conflictDir: tmpDir . '/specinit_conflict_' . pid;
		Dir:makeDirAll(path: conflictDir . '/src');
		File:fileWrite(path: conflictDir . '/src/Main.spec', content: "# existing\n");
		local Int is conflictCode: Process:execute(command: si, args: Array([conflictDir, '--yes']));
		Assert:areEqualInt(1, conflictCode);

		local String is prefixDir: tmpDir . '/specinit_prefix_' . pid;
		local Int is instCode: Process:execute(command: si, args: Array(['install', '--prefix', prefixDir]));
		Assert:areEqualInt(0, instCode);
		Assert:isTrue(fileExists(path: "{{prefixDir}}/bin/spec{{Uri:exeSuffix()}}"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/bin/specbind{{Uri:exeSuffix()}}"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/stdlib/src/base/core/Any.spec"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/specunit/src/SpecUnitTest.spec"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/compiler/src/base/compiler/driver/Driver.spec"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/pluginlib/stb_image/src/pluginlib/stb/StbImageBackend.spec"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/pluginlib/miniaudio/src/pluginlib/miniaudio/MiniaudioBackend.spec"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/pluginlib/ffmpeg/src/pluginlib/ffmpeg/FfmpegBackend.spec"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/agentic/AGENTS.md"));
		Assert:isTrue(fileExists(path: "{{prefixDir}}/share/spec/agentic/KNOWLEDGE-SPEC.md"));

		# --agentic (opt-in) includes AGENTS.md (with stdlib path), knowledge/architecture docs, and skill
		Assert:isFalse(fileExists(path: "{{appDir}}/AGENTS.md"));
		local String is agenticDir: "{{tmpDir}}/specinit_agentic_{{pid}}";
		local Int is agCode: Process:execute(command: si, args: Array([agenticDir, '--agentic', '--force']));
		Assert:areEqualInt(0, agCode);
		Assert:isTrue(fileExists(path: "{{agenticDir}}/AGENTS.md"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/KNOWLEDGE-SPEC.md"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/KNOWLEDGE-SPECDEV.md"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/ARCHITECTURE-SPEC.md"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/SPEC-DEBUGGING.md"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/docs/STYLE-GUIDE.md"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/.agents/skills/spec-arch-review/SKILL.md"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/.agents/hooks.json"));
		Assert:isTrue(fileExists(path: "{{agenticDir}}/.agents/hooks/spec_review_nudge.sh"));
		local String is agContent: fileReadResult(path: "{{agenticDir}}/AGENTS.md"):unwrapOr(default: '');
		Assert:isTrue(agContent:contains(needle: 'Standard Library Location'));
		Assert:isTrue(agContent:contains(needle: 'stdlib/src'));

		removeTree(root: appDir);
		removeTree(root: libDir);
		removeTree(root: guiDir);
		removeTree(root: nonEmptyDir);
		removeTree(root: conflictDir);
		removeTree(root: prefixDir);
		removeTree(root: agenticDir);
	}
}
