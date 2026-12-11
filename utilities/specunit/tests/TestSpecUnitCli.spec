#! End-to-end CLI tests for bin/specunit: --scope wave progression,
#! -g/--group hierarchical prefix filtering, and invalid flag handling.

Class of SpecUnitTest is TestSpecUnitCli{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['utilities', 'specunit', 'cli'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Each test drives several full `bin/specunit` runs (a compile per
	## fixture suite), which can exceed the 30s default on a loaded machine.
	replace Function of Int is timeoutMs(){
		return 180000;
	}

	local Function is writeSuite(String is path, String is clsName, String is grpLit, String is scopeLit){
		local [String] is lines: [
			"Class of SpecUnitTest is {{clsName}}{",
			"\tmerge [[String]] is using: [",
			"\t\t['specunit', [SpecUnitTest, TestScope]],",
			"\t\t['specunit', as Assert()]",
			"\t];",
			"\treplace [Str] is testGroup: {{grpLit}};",
			"\treplace TestScope is testScope: TestScope:{{scopeLit}};",
			"\tFunction is testPass(){",
			"\t\tAssert:isTrue(true);",
			"\t}",
			"}"
		];
		fileWriteResult(path: path, content: Array(lines):join(separator: "\n")):isOk();
	}

	local Function of Map of String is runSpecUnit(String is argsStr){
		local String is outPath: "{{Uri:systemTempDir()}}/specunit_cli_out_{{Process:getPid()}}.txt";
		local String is cmd: "./bin/specunit {{argsStr}} > \"{{outPath}}\" 2>&1";
		local Map of String is res: Process:measure(command: 'sh', args: Array(['-c', cmd]));
		local String is text: fileRead(path: outPath, default: '');
		fileRemove(path: outPath);
		res:set(key: 'output', value: text);
		return res;
	}

	Function is testScopeProgressionAndGroupFiltering(){
		local String is tmpDir: "{{Uri:systemTempDir()}}/specunit_cli_fix_{{Process:getPid()}}";
		Process:execute(command: 'mkdir', args: Array(['-p', tmpDir]));
		local String is s1: "{{tmpDir}}/TestAlphaSurface.spec";
		local String is s2: "{{tmpDir}}/TestAlphaSubStructure.spec";
		local String is s3: "{{tmpDir}}/TestBetaBehavior.spec";
		local String is s4: "{{tmpDir}}/TestBetaDeep.spec";
		:writeSuite(path: s1, clsName: 'TestAlphaSurface', grpLit: "['alpha']", scopeLit: 'SURFACE');
		:writeSuite(path: s2, clsName: 'TestAlphaSubStructure', grpLit: "['alpha', 'sub']", scopeLit: 'STRUCTURE');
		:writeSuite(path: s3, clsName: 'TestBetaBehavior', grpLit: "['beta']", scopeLit: 'BEHAVIOR');
		:writeSuite(path: s4, clsName: 'TestBetaDeep', grpLit: "['beta', 'deep']", scopeLit: 'DEEP');

		# 1. --scope surface runs only SURFACE
		local Map of String is rSurf: :runSpecUnit(argsStr: "-j 2 -t \"{{tmpDir}}\" --scope surface");
		Assert:areEqualInt(0, rSurf:getInt(key: 'exit', default: -1));
		local String is outSurf: rSurf:getString(key: 'output');
		Assert:isTrue(outSurf:contains(needle: 'Scope: SURFACE (1 suites'));
		Assert:isFalse(outSurf:contains(needle: 'Scope: STRUCTURE'));
		Assert:isFalse(outSurf:contains(needle: 'Scope: BEHAVIOR'));

		# 2. --scope structure runs SURFACE first, then STRUCTURE
		local Map of String is rStruct: :runSpecUnit(argsStr: "-j 2 -t \"{{tmpDir}}\" --scope structure");
		Assert:areEqualInt(0, rStruct:getInt(key: 'exit', default: -1));
		local String is outStruct: rStruct:getString(key: 'output');
		local Int is pSurf: outStruct:indexOf(search: 'Scope: SURFACE (1 suites', default: -1);
		local Int is pStruct: outStruct:indexOf(search: 'Scope: STRUCTURE (1 suites', default: -1);
		Assert:isTrue(pSurf >= 0 && pStruct > pSurf);
		Assert:isFalse(outStruct:contains(needle: 'Scope: BEHAVIOR'));

		# 3. -g alpha matches both ['alpha'] and ['alpha', 'sub'], excludes ['beta']
		local Map of String is rGrp: :runSpecUnit(argsStr: "-j 2 -t \"{{tmpDir}}\" -g alpha");
		Assert:areEqualInt(0, rGrp:getInt(key: 'exit', default: -1));
		local String is outGrp: rGrp:getString(key: 'output');
		# Each fixture has its own scope, so the scope headers identify the suites
		# (suite paths under a long temp dir are truncated in the table).
		Assert:isTrue(outGrp:contains(needle: 'Scope: SURFACE (1 suites'));
		Assert:isTrue(outGrp:contains(needle: 'Scope: STRUCTURE (1 suites'));
		Assert:isFalse(outGrp:contains(needle: 'Scope: BEHAVIOR'));
		Assert:isFalse(outGrp:contains(needle: 'Scope: DEEP'));

		# 4. Multi-group filter -g alpha:sub,beta excludes top-level alpha SURFACE
		local Map of String is rMulti: :runSpecUnit(argsStr: "-j 2 -t \"{{tmpDir}}\" -g alpha:sub,beta");
		Assert:areEqualInt(0, rMulti:getInt(key: 'exit', default: -1));
		local String is outMulti: rMulti:getString(key: 'output');
		Assert:isFalse(outMulti:contains(needle: 'Scope: SURFACE'));
		Assert:isTrue(outMulti:contains(needle: 'Scope: STRUCTURE (1 suites'));
		Assert:isTrue(outMulti:contains(needle: 'Scope: BEHAVIOR (1 suites'));
		Assert:isTrue(outMulti:contains(needle: 'Scope: DEEP (1 suites'));

		# 5. Invalid --scope exits non-zero
		local Map of String is rBad: :runSpecUnit(argsStr: "-t \"{{tmpDir}}\" --scope bogus");
		Assert:areNotEqualInt(0, rBad:getInt(key: 'exit', default: 0));
		Assert:isTrue(rBad:getString(key: 'output'):contains(needle: 'invalid --scope'));

		fileRemove(path: s1);
		fileRemove(path: s2);
		fileRemove(path: s3);
		fileRemove(path: s4);
		Process:execute(command: 'rmdir', args: Array([tmpDir]));
	}

	## Regression: a suite with failing assertions must fail the specunit run
	## (it used to be reported as passed with zero tests actually executed),
	## and the per-suite test counts must come from the binary's report table.
	Function is testFailingSuiteFailsTheRun(){
		local String is tmpDir: "{{Uri:systemTempDir()}}/specunit_cli_fail_{{Process:getPid()}}";
		Process:execute(command: 'mkdir', args: Array(['-p', tmpDir]));
		local String is failPath: "{{tmpDir}}/TestCliFailing.spec";
		local [String] is lines: [
			"Class of SpecUnitTest is TestCliFailing{",
			"\tmerge [[String]] is using: [",
			"\t\t['specunit', [SpecUnitTest, TestScope]],",
			"\t\t['specunit', as Assert()]",
			"\t];",
			"\treplace TestScope is testScope: TestScope:BEHAVIOR;",
			"\tFunction is testPass(){",
			"\t\tAssert:isTrue(true);",
			"\t}",
			"\tFunction is testFailsTwice(){",
			"\t\tAssert:areEqualInt(1, 2);",
			"\t\tAssert:isTrue(false);",
			"\t}",
			"}"
		];
		fileWriteResult(path: failPath, content: Array(lines):join(separator: "\n")):isOk();

		local Map of String is rFail: :runSpecUnit(argsStr: "-j 1 -t \"{{tmpDir}}\"");
		Assert:areNotEqualInt(0, rFail:getInt(key: 'exit', default: 0));
		local String is outFail: rFail:getString(key: 'output');
		Assert:isTrue(outFail:contains(needle: '0 passed, 1 failed'));
		Assert:isTrue(outFail:contains(needle: '1/2 tests'));
		Assert:isTrue(outFail:contains(needle: 'TestCliFailing.testFailsTwice'));

		fileRemove(path: failPath);
		Process:execute(command: 'rmdir', args: Array([tmpDir]));
	}
}
