#! Package specunit
#! Helper class providing cross-platform path resolution and compiler binary
#! discovery for test assertions.

Class is AssertHelper{
	replace [String] is namespace: ['specunit'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as File()],
		['base', 'sys', as Loops()],
		['base', 'sys', as Path()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'core', SpecError],
		['base', 'sys', FileError],
		['base', 'struct', Array],
		['base', 'tooling', 'unit', SpecUnitProtocol],
		['specunit', CheckRecord]
	];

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
		if(check: { envDirs != '' }, then: {
			local String is sep: if(check: { Process:osName() == 'windows' }, then: { ';' }, else: { ':' });
			local Array of String is parts: envDirs:split(delimiter: sep);
			local Int is i: 0;
			while({ i < parts:length() }, {
				local String is td: parts:get(index: i):trim();
				if({ td != '' }, {
					flags: flags . ' -s "' . td . '"';
				});
				i: i + 1;
			});
			return flags;
		});
		local String is binPath: :resolveSpecBin();
		local String is repoRoot: Path:normalize(path: binPath . '/../..');
		if(check: { File:fileExists(path: repoRoot . '/compiler/src/base/compiler/driver/Driver.spec') }, then: {
			flags: flags . ' -s "' . repoRoot . '/compiler/src"';
		});
		if(check: { File:fileExists(path: repoRoot . '/stdlib/src/base/core/Any.spec') }, then: {
			flags: flags . ' -s "' . repoRoot . '/stdlib/src"';
		});
		if(check: { File:fileExists(path: repoRoot . '/tooling/src/base/tooling/build/BuildManifest.spec') }, then: {
			flags: flags . ' -s "' . repoRoot . '/tooling/src"';
		});
		if(check: { File:fileExists(path: repoRoot . '/utilities/specunit/src/SpecUnitTest.spec') }, then: {
			flags: flags . ' -s "' . repoRoot . '/utilities/specunit/src"';
		});
		return flags;
	}

	Function of String is workPath(String is suffix, String is stem){
		local String is dir: :resolveTempDir();
		return dir . '/spec_assert_' . (Process:getPid() as String) . '_' . stem . suffix;
	}

	Function of CheckRecord is runSnippetCheck(String is source, String is expect, Boolean is expectZeroExit){
		local Process is proc: Process:init();
		local File is files: File:init();
		local String is stem: :nextStem();
		local String is tmp: :workPath(suffix: '.spec', stem: stem);
		local String is targetBin: :workPath(suffix: :resolveExeSuffix(), stem: stem);
		local String is outPath: :workPath(suffix: '.out', stem: stem);
		files:fileWrite(path: tmp, content: source, onSuccess: local Function(Int is _n){}, onError: local Function(SpecError of FileError is _e){});
		local String is bin: :resolveSpecBin();
		local String is srcFlags: :resolveSourceDirFlags();
		local Array of String is cArgs: Array(['-c', 'cd "." && "' . bin . '" --quiet --threads 1' . srcFlags . ' -i "' . tmp . '" -o "' . targetBin . '" > "' . outPath . '" 2>&1']);
		local Int is cStatus: proc:execute(command: 'sh', args: cArgs);
		local Int is rStatus: -1;
		if({ cStatus == 0 }, {
			local Array of String is rArgs: Array(['-c', 'cd "." && "' . targetBin . '" < /dev/null > "' . outPath . '" 2>&1']);
			rStatus: proc:execute(command: 'sh', args: rArgs);
		});
		local String is rOut: files:fileRead(path: outPath, onSuccess: local Function(String is _s){}, onError: local Function(SpecError of FileError is _e){}, default: '');
		if({ File:fileExists(path: tmp) }, { files:fileRemove(path: tmp, onError: local Function(SpecError of FileError is _e){}); });
		if({ File:fileExists(path: targetBin) }, { files:fileRemove(path: targetBin, onError: local Function(SpecError of FileError is _e){}); });
		if({ File:fileExists(path: outPath) }, { files:fileRemove(path: outPath, onError: local Function(SpecError of FileError is _e){}); });

		local Boolean is statusOk: if({ expectZeroExit }, { rStatus == 0 }, { rStatus != 0 });
		local Boolean is ok: cStatus == 0 && statusOk && rOut:contains(needle: expect);
		local String is kindLabel: if({ expectZeroExit }, { 'success' }, { 'error' });
		local String is msg: 'expected run ' . kindLabel . ' containing \'' . expect . '\', compile ' . (cStatus as String) . ', exit ' . (rStatus as String) . ', got: ' . rOut;
		return CheckRecord:init(ok: ok, msg: msg);
	}
}
