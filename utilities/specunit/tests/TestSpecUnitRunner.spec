#! Behavior tests for SpecUnitRunner: multi-group execution, lifecycle hooks,
#! SpecError recovery, TSV report output, and runtime scope/group filtering.

Class of SpecUnitTest is TestSpecUnitRunner{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['utilities', 'specunit', 'runner'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of String is compileFixture(String is srcPath, String is binPath){
		local String is specBin: Assert:specBin();
		local String is cmd: "\"{{specBin}}\" --quiet -s utilities/specunit/src -i \"{{srcPath}}\" -o \"{{binPath}}\" 2>&1";
		local Map of String is res: Process:measure(command: 'sh', args: Array(['-c', cmd]));
		Assert:areEqualInt(0, res:getInt(key: 'exit', default: -1));
		return binPath;
	}

	Function is testLifecycleErrorRecoveryAndTsvReport(){
		local String is tmp: Uri:systemTempDir();
		local Int is pid: Process:getPid();
		local String is srcPath: "{{tmp}}/specunit_runner_fix_{{pid}}.spec";
		local String is binPath: "{{tmp}}/specunit_runner_fix_{{pid}}";
		local String is reportPath: "{{tmp}}/specunit_runner_rep_{{pid}}.tsv";
		local String is logPath: "{{tmp}}/specunit_runner_log_{{pid}}.txt";

		local [String] is lines: [
			"Class of SpecUnitTest is GroupAlpha{",
			"\tmerge [[String]] is using: [",
			"\t\t['specunit', [SpecUnitTest, TestScope]],",
			"\t\t['specunit', as Assert()],",
			"\t\t['base', 'core', SpecError],",
			"\t\t['base', 'sys', as File()]",
			"\t];",
			"\treplace [Str] is testGroup: ['alpha', 'core'];",
			"\treplace TestScope is testScope: TestScope:SURFACE;",
			"\tInt is counter: 0;",
			"\tFunction is beforeEach(){ counter: counter + 1; }",
			"\tFunction is afterEach(){",
			"\t\tlocal String is prev: fileRead(path: '{{logPath}}', default: '');",
			"\t\tfileWriteResult(path: '{{logPath}}', content: prev . 'after;'):isOk();",
			"\t}",
			"\tFunction is testFreshInstance(){",
			"\t\tAssert:areEqualInt(1, counter);",
			"\t\tcounter: 99;",
			"\t}",
			"\tFunction is testThrowsStillRunsAfterEach(){",
			"\t\traiseError(error: SpecError(message: 'boom\\tline'));",
			"\t}",
			"}",
			"Class of SpecUnitTest is GroupBeta{",
			"\tmerge [[String]] is using: [",
			"\t\t['specunit', [SpecUnitTest, TestScope]],",
			"\t\t['specunit', as Assert()]",
			"\t];",
			"\treplace [Str] is testGroup: ['beta', 'deep'];",
			"\treplace TestScope is testScope: TestScope:DEEP;",
			"\tFunction is testDeepPass(){",
			"\t\tAssert:isTrue(true);",
			"\t}",
			"}"
		];
		fileWriteResult(path: srcPath, content: Array(lines):join(separator: "\n")):isOk();
		:compileFixture(srcPath: srcPath, binPath: binPath);

		local String is runCmd: "SPECUNIT_REPORT_PATH=\"{{reportPath}}\" \"{{binPath}}\" >/dev/null 2>&1";
		local Map of String is runRes: Process:measure(command: 'sh', args: Array(['-c', runCmd]));
		Assert:areEqualInt(1, runRes:getInt(key: 'exit', default: 0));

		local String is rep: fileRead(path: reportPath, default: '');
		Assert:isTrue(rep:contains(needle: "CASE\t1\t"));
		Assert:isTrue(rep:contains(needle: "GroupAlpha.testFreshInstance"));
		Assert:isTrue(rep:contains(needle: "CASE\t0\t"));
		Assert:isTrue(rep:contains(needle: "GroupAlpha.testThrowsStillRunsAfterEach"));
		Assert:isTrue(rep:contains(needle: "GroupBeta.testDeepPass"));
		Assert:isTrue(rep:contains(needle: "SUMMARY\t2\t1\t"));

		local String is afterLog: fileRead(path: logPath, default: '');
		Assert:areEqualString('after;after;', afterLog);

		# Verify SPECUNIT_MAX_SCOPE=0 and SPECUNIT_GROUP=beta runtime filtering
		local String is scopeCmd: "SPECUNIT_MAX_SCOPE=0 SPECUNIT_REPORT_PATH=\"{{reportPath}}\" \"{{binPath}}\" >/dev/null 2>&1";
		Process:measure(command: 'sh', args: Array(['-c', scopeCmd]));
		local String is repScope0: fileRead(path: reportPath, default: '');
		Assert:isTrue(repScope0:contains(needle: 'GroupAlpha.testFreshInstance'));
		Assert:isFalse(repScope0:contains(needle: 'GroupBeta.testDeepPass'));

		local String is grpCmd: "SPECUNIT_GROUP=beta SPECUNIT_REPORT_PATH=\"{{reportPath}}\" \"{{binPath}}\" >/dev/null 2>&1";
		local Map of String is grpRes: Process:measure(command: 'sh', args: Array(['-c', grpCmd]));
		Assert:areEqualInt(0, grpRes:getInt(key: 'exit', default: -1));
		local String is repGrp: fileRead(path: reportPath, default: '');
		Assert:isTrue(repGrp:contains(needle: 'GroupBeta.testDeepPass'));
		Assert:isFalse(repGrp:contains(needle: 'GroupAlpha.testFreshInstance'));

		fileRemove(path: srcPath);
		fileRemove(path: binPath);
		fileRemove(path: reportPath);
		fileRemove(path: logPath);
	}
}
