#! Package specunit
#! Helper class providing cross-platform path resolution and compiler binary
#! discovery for test assertions.

Class is AssertHelper{
	replace [String] is namespace: ['specunit'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', ToolchainConfig],
		['base', 'sys', as File()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Path()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'struct', Array],
		['base', 'tooling', 'unit', SpecUnitProtocol],
		['specunit', CheckRecord]
	];

	Function is recordCheck(Boolean is ok, String is msg){
		if { ok } then {
			SpecUnitState:checks:add(item: CheckRecord(ok: true, msg: msg));
			return;
		}
		local String is bt: Process:captureBacktrace(skipFrames: 4);
		if { bt:endsWith(suffix: "\n") } then {
			bt: bt:substring(start: 0, end: bt:length() - 1);
		}
		local String is fullMsg: if(check: { bt != '' }, then: { "{{msg}}\n{{bt}}" }, else: { msg });
		SpecUnitState:checks:add(item: CheckRecord(ok: false, msg: fullMsg));
	}

	Function of String is nextStem(){
		local Int is n: Process:atomicAdd(slot: 42, value: 1);
		return (n as String);
	}

	Function of String is resolveTempDir(){
		return Uri:systemTempDir();
	}

	Function of String is resolveExeSuffix(){
		return if(check: { Process:osName() == 'windows' }, then: { '.exe' }, else: { '.bin' });
	}

	Function of String is resolveSpecBin(){
		local String is defaultSpec: if(check: { Process:osName() == 'windows' }, then: { 'bin/spec.exe' }, else: { 'bin/spec' });
		local String is bin: Process:getEnv(key: SpecUnitProtocol:ENV_SPEC_BIN, default: defaultSpec);
		local String is result: if(check: { bin != '' }, then: { bin }, else: { defaultSpec });
		local String is finalResult: if(check: { Process:osName() == 'windows' && !result:endsWith(suffix: '.exe') }, then: { result . '.exe' }, else: { result });
		return Uri:cleanPath(rawPath: finalResult);
	}

	Function of String is resolveSourceDirFlags(){
		local String is flags: '';
		local String is envDirs: Process:getEnv(key: SpecUnitProtocol:ENV_SOURCE_DIRS, default: '');
		if { envDirs != '' } then {
			local String is sep: if(check: { Process:osName() == 'windows' }, then: { ';' }, else: { ':' });
			local Array of String is parts: envDirs:split(delimiter: sep);
			local Int is i: 0;
			while { i < parts:length() } {
				local String is td: parts:get(index: i):trim();
				if { td != '' } then {
					flags: flags . ' -s "' . td . '"';
				}
				i: i + 1;
			}
			return flags;
		}
		local String is compDir: ToolchainConfig:resolveCompilerDir(projectDir: '.');
		if { compDir == '' && ToolchainConfig:isCompilerDir(dir: 'compiler/src') } then { compDir: 'compiler/src'; }
		if { compDir != '' } then { flags: flags . ' -s "' . compDir . '"'; }
		local String is stdDir: ToolchainConfig:resolveStdlibDir(projectDir: '.');
		if { stdDir == '' && ToolchainConfig:isStdlibDir(dir: 'stdlib/src') } then { stdDir: 'stdlib/src'; }
		if { stdDir != '' } then { flags: flags . ' -s "' . stdDir . '"'; }
		local String is unitDir: ToolchainConfig:resolveSpecUnitDir(projectDir: '.');
		if { unitDir == '' && ToolchainConfig:isSpecUnitDir(dir: 'utilities/specunit/src') } then { unitDir: 'utilities/specunit/src'; }
		if { unitDir != '' } then { flags: flags . ' -s "' . unitDir . '"'; }
		if { File:fileExists(path: 'plugins/specobj/src/base/plugin/specobj/SpecObjPlugin.spec') } then {
			flags: flags . ' -s "plugins/specobj/src"';
		}
		if { File:fileExists(path: 'plugins/specstruct/src/base/plugin/specstruct/SpecStructPlugin.spec') } then {
			flags: flags . ' -s "plugins/specstruct/src"';
		}
		if { File:fileExists(path: 'plugins/specllvm/src/base/plugin/specllvm/SpecLlvmPlugin.spec') } then {
			flags: flags . ' -s "plugins/specllvm/src"';
		}
		if { File:fileExists(path: 'plugins/specnative/src/base/plugin/specnative/SpecNativePlugin.spec') } then {
			flags: flags . ' -s "plugins/specnative/src"';
		}
		if { File:fileExists(path: 'tooling/src/base/tooling/build/BuildManifest.spec') } then {
			flags: flags . ' -s "tooling/src"';
		}
		flags: flags . ' --plugin specobj --plugin specstruct';
		return flags;
	}

	Function of String is workPath(String is suffix, String is stem){
		local String is dir: :resolveTempDir();
		return "{{dir}}/spec_assert_{{Process:getPid()}}_{{stem}}{{suffix}}";
	}

	Function of CheckRecord is runSnippetCheck(String is source, String is expect, Boolean is expectZeroExit){
		local Process is proc: ();
		local File is files: ();
		local String is stem: :nextStem();
		local String is tmp: :workPath(suffix: '.spec', stem: stem);
		local String is targetBin: :workPath(suffix: :resolveExeSuffix(), stem: stem);
		local String is outPath: :workPath(suffix: '.out', stem: stem);
		files:fileWriteResult(path: tmp, content: source):isOk();
		local String is bin: :resolveSpecBin();
		local String is srcFlags: :resolveSourceDirFlags();
		local Array of String is cArgs: Array(['-c', 'cd "." && "' . bin . '" --quiet --threads 1' . srcFlags . ' -i "' . tmp . '" -o "' . targetBin . '" > "' . outPath . '" 2>&1']);
		local Int is cStatus: proc:execute(command: 'sh', args: cArgs);
		local Int is rStatus: -1;
		if { cStatus == 0 } then {
			local Array of String is rArgs: Array(['-c', 'cd "." && "' . targetBin . '" < /dev/null > "' . outPath . '" 2>&1']);
			rStatus: proc:execute(command: 'sh', args: rArgs);
		}
		local String is rOut: files:fileReadResult(path: outPath):unwrapOr(default: '');
		if { File:fileExists(path: tmp) } then { files:fileRemove(path: tmp); }
		if { File:fileExists(path: targetBin) } then { files:fileRemove(path: targetBin); }
		if { File:fileExists(path: outPath) } then { files:fileRemove(path: outPath); }

		local Boolean is statusOk: if({ expectZeroExit }, { rStatus == 0 }, { rStatus != 0 });
		local Boolean is ok: cStatus == 0 && statusOk && rOut:contains(needle: expect);
		local String is kindLabel: if({ expectZeroExit }, { 'success' }, { 'error' });
		local String is msg: "expected run {{kindLabel}} containing '{{expect}}', compile {{cStatus}}, exit {{rStatus}}, got: {{rOut}}";
		return CheckRecord(ok: ok, msg: msg);
	}

	Function of Array of CheckRecord is runSnippetCases(
		String is source,
		Array of String is caseArgs,
		Array of String is expects,
		Boolean is expectZeroExit
	){
		local Process is proc: ();
		local File is files: ();
		local String is stem: :nextStem();
		local String is tmp: :workPath(suffix: '.spec', stem: stem);
		local String is targetBin: :workPath(suffix: :resolveExeSuffix(), stem: stem);
		local String is outPath: :workPath(suffix: '.out', stem: stem);
		files:fileWriteResult(path: tmp, content: source):isOk();
		local String is bin: :resolveSpecBin();
		local String is srcFlags: :resolveSourceDirFlags();
		local Array of String is cArgs: Array(['-c', 'cd "." && "' . bin . '" --quiet --threads 1' . srcFlags . ' -i "' . tmp . '" -o "' . targetBin . '" > "' . outPath . '" 2>&1']);
		local Int is cStatus: proc:execute(command: 'sh', args: cArgs);
		local String is cOut: files:fileReadResult(path: outPath):unwrapOr(default: '');
		local Array of CheckRecord is results: Array();
		local String is kindLabel: if({ expectZeroExit }, { 'success' }, { 'error' });
		local Int is count: caseArgs:length();
		if { expects:length() < count } then { count: expects:length(); }
		local Int is i: 0;
		while { i < count } {
			local String is caseArg: caseArgs:get(index: i);
			local String is expect: expects:get(index: i);
			local Int is rStatus: -1;
			local String is rOut: cOut;
			if { cStatus == 0 } then {
				local Array of String is rArgs: Array(['-c', 'cd "." && "' . targetBin . '" ' . caseArg . ' < /dev/null > "' . outPath . '" 2>&1']);
				rStatus: proc:execute(command: 'sh', args: rArgs);
				rOut: files:fileReadResult(path: outPath):unwrapOr(default: '');
			}
			local Boolean is statusOk: if({ expectZeroExit }, { rStatus == 0 }, { rStatus != 0 });
			local Boolean is ok: cStatus == 0 && statusOk && rOut:contains(needle: expect);
			local String is msg: "case '{{caseArg}}': expected run {{kindLabel}} containing '{{expect}}', compile {{cStatus}}, exit {{rStatus}}, got: {{rOut}}";
			results:add(item: CheckRecord(ok: ok, msg: msg));
			i: i + 1;
		}
		if { File:fileExists(path: tmp) } then { files:fileRemove(path: tmp); }
		if { File:fileExists(path: targetBin) } then { files:fileRemove(path: targetBin); }
		if { File:fileExists(path: outPath) } then { files:fileRemove(path: outPath); }
		return results;
	}

	Function of CheckRecord is checkRaisesError(Function is action, String is expect){
		local Int is errAddr: Mem:callCatching(action: action);
		if { errAddr == 0 } then {
			return CheckRecord(ok: false, msg: 'expected SpecError to be raised, but none was raised (raisesError)');
		}
		local SpecError is err: Mem:addrToObj(addr: errAddr, default: Mem:scalarToAny(val: 0)) as SpecError;
		local String is errText: err:toString();
		Mem:releaseAddr(objAddr: errAddr);
		local Boolean is ok: expect == '' || errText:contains(needle: expect);
		return CheckRecord(ok: ok, msg: "expected SpecError containing '{{expect}}', got: {{errText}} (raisesError)");
	}
}
