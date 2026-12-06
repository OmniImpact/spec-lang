#! Package base:tooling:unit
#! Reusable non-CLI discovery and execution library for running SpecUnit test suites,
#! negative compile-must-fail fixtures, and `run-fail` cases from IDE/GUI hosts.

Class is SpecUnitBatchRunner{
	replace [String] is namespace: ['base', 'tooling', 'unit'];

	merge [[String]] is using: [
		['base', 'sys', [SpinLock, FileError]],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Path()],
		['base', 'sys', as Uri()],
		['base', 'sys', 'thread', [ThreadScope, Task, ReadOnly]],
		['base', 'struct', Array],
		['base', 'core', SpecError],
		['base', 'tooling', 'unit', [SpecUnitBatchListener, SpecUnitCaseResult, SpecUnitProtocol, SpecUnitReadyRun, SpecUnitSuiteOutcome, SpecUnitSuiteWork]]
	];

	local String is timeoutTool: '';
	local Boolean is timeoutProbed: false;

	local Function is ensureTimeoutTool(){
		if({ :timeoutProbed }, { return; });
		:timeoutProbed: true;
		if({ Process:osName() == 'windows' }, {
			:timeoutTool: '';
			return;
		});
		if({ Process:execute(command: 'sh', args: Array(['-c', 'command -v timeout >/dev/null 2>&1'])) == 0 }, {
			:timeoutTool: 'timeout';
			return;
		});
		if({ Process:execute(command: 'sh', args: Array(['-c', 'command -v gtimeout >/dev/null 2>&1'])) == 0 }, {
			:timeoutTool: 'gtimeout';
			return;
		});
		:timeoutTool: '';
	}

	local Function of String is withTimeout(String is cmd, Int is timeoutSec){
		:ensureTimeoutTool();
		if({ :timeoutTool == '' }, { return cmd; });
		return "{{:timeoutTool}} --kill-after=5 {{timeoutSec}}s {{cmd}}";
	}

	local Function of String is resolveItemPath(String is root, String is relOrAbs){
		if({ relOrAbs:startsWith(prefix: '/') || (relOrAbs:length() >= 2 && relOrAbs:substring(start: 1, end: 2) == ':') }, {
			return relOrAbs;
		});
		if({ root == '.' || root == '' }, { return relOrAbs; });
		if({ root:endsWith(suffix: '/') }, { return "{{root}}{{relOrAbs}}"; });
		return "{{root}}/{{relOrAbs}}";
	}

	local Function of String is fileStem(String is path){
		local Array of String is parts: path:split(delimiter: '/');
		local String is base: if({ parts:length() > 0 }, { parts:get(index: parts:length() - 1) }, { path });
		local Int is dot: base:indexOf(search: '.');
		return if({ dot > 0 }, { base:substring(start: 0, end: dot) }, { base });
	}

	local Function of String is workPath(String is suffix, Int is idx, String is stem){
		return "{{Uri:systemTempDir()}}/specrun_ui_{{Process:getPid()}}_{{idx}}_{{stem}}{{suffix}}";
	}

	local Function is safeRemove(String is path){
		if({ path == '' || !File:fileExists(path: path) }, { return; });
		fileRemove(path: path, onError: local Function(SpecError of FileError is _e){});
	}

	## Resolves the `spec` compiler binary path for [root].
	Function of String is resolveSpecBin(String is root){
		local String is localBin: "{{root}}/bin/spec";
		if({ File:fileExists(path: localBin) }, { return localBin; });
		local String is siblingBin: "{{Dir:exeDir()}}/spec";
		if({ File:fileExists(path: siblingBin) }, { return Path:normalize(path: siblingBin); });
		local String is parentBin: "{{root}}/../bin/spec";
		if({ File:fileExists(path: parentBin) }, { return Path:normalize(path: parentBin); });
		return 'spec';
	}

	local Function is addFirstExisting(Array of String is dirs, Array of String is candidates, String is marker){
		local Int is i: 0;
		while({ i < candidates:length() }, {
			local String is cand: Path:normalize(path: candidates:get(index: i));
			if({ File:fileExists(path: "{{cand}}/{{marker}}") }, {
				dirs:add(item: cand);
				return;
			});
			i: i + 1;
		});
	}

	## Resolves the standard Spec and SpecUnit source directories for [root].
	Function of Array of String is resolveSourceDirs(String is root){
		local Array of String is dirs: Array();
		local String is exeParent: Path:normalize(path: "{{Dir:exeDir()}}/..");
		:addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/spec", root, "{{exeParent}}/spec"]), marker: 'base/compiler/driver/Driver.spec');
		:addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/utilities/specunit", "{{root}}/../utilities/specunit", "{{exeParent}}/utilities/specunit"]), marker: 'SpecUnitTest.spec');
		:addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/utilities/speclint", "{{root}}/../utilities/speclint", "{{exeParent}}/utilities/speclint"]), marker: 'Linter.spec');
		:addFirstExisting(dirs: dirs, candidates: Array(["{{root}}/utilities/specbuild", "{{root}}/../utilities/specbuild", "{{exeParent}}/utilities/specbuild"]), marker: 'SpecBuild.spec');
		return dirs;
	}

	local Function of String is buildSourceDirFlags(Array of String is dirs){
		local String is flags: '';
		local Int is i: 0;
		while({ i < dirs:length() }, {
			local String is d: dirs:get(index: i);
			if({ d != '' }, {
				flags: "{{flags}} -s \"{{d}}\"";
			});
			i: i + 1;
		});
		return flags;
	}

	local Function of String is joinSourceDirsEnv(Array of String is dirs){
		local String is sep: if(check: { Process:osName() == 'windows' }, then: { ';' }, else: { ':' });
		return dirs:join(separator: sep);
	}

	local Function of String is unescapeReportField(String is s){
		local String is out: '';
		local Int is i: 0;
		local Int is n: s:length();
		while({ i < n }, {
			local String is ch: s:substring(start: i, end: i + 1);
			if({ ch == '\\' && i + 1 < n }, {
				local String is nxt: s:substring(start: i + 1, end: i + 2);
				if({ nxt == 'n' }, { out: out . "\n"; i: i + 2; }, {
					if({ nxt == 'r' }, { out: out . "\r"; i: i + 2; }, {
						if({ nxt == 't' }, { out: out . "\t"; i: i + 2; }, {
							if({ nxt == '\\' }, { out: out . '\\'; i: i + 2; }, {
								out: out . ch;
								i: i + 1;
							});
						});
					});
				});
			}, {
				out: out . ch;
				i: i + 1;
			});
		});
		return out;
	}

	Function of Array of SpecUnitCaseResult is parseStructuredReport(String is reportText, SpecUnitSuiteOutcome is outcome){
		local Array of SpecUnitCaseResult is cases: Array();
		local Int is tp: 0;
		local Int is tf: 0;
		local String is casePrefix: "{{SpecUnitProtocol:RECORD_CASE}}\t";
		local Array of String is lines: reportText:split(delimiter: "\n");
		local Int is li: 0;
		while({ li < lines:length() }, {
			local String is rawLine: lines:get(index: li);
			local String is ln: if({ rawLine:endsWith(suffix: "\r") }, { rawLine:substring(start: 0, end: rawLine:length() - 1) }, { rawLine });
			if({ ln:startsWith(prefix: casePrefix) }, {
				local Array of String is cols: ln:split(delimiter: "\t");
				if({ cols:length() >= 5 }, {
					local Boolean is ok: cols:get(index: 1) == SpecUnitProtocol:FLAG_PASS;
					local String is cName: unescapeReportField(s: cols:get(index: 3));
					local String is cMsg: unescapeReportField(s: cols:get(index: 4)):trim();
					if({ ok }, { tp: tp + 1; }, { tf: tf + 1; });
					cases:add(item: SpecUnitCaseResult(name: cName, passed: ok, output: cMsg));
				});
			});
			li: li + 1;
		});
		outcome:testsPassed: tp;
		outcome:testsFailed: tf;
		return cases;
	}

	local Function of String is firstLine(String is text){
		local Int is idx: text:indexOf(search: "\n");
		local String is line0: if({ idx >= 0 }, { text:substring(start: 0, end: idx) }, { text });
		return line0:trim();
	}

	local Function of Boolean is allPresent(String is text, [String] is expect){
		local Boolean is ok: true;
		each(list: expect, action: local Function(String is needle){
			if({ !text:contains(needle: needle) }, { ok: false; });
		});
		return ok;
	}

	local Function of Int is estimateTestCount(String is content){
		local Int is count: 0;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is t: segRaw:trim();
			if({ t:startsWith(prefix: 'Function is test') && t:contains(needle: '(') }, {
				count: count + 1;
			});
		});
		return if({ count > 0 }, { count }, { 1 });
	}

	local Function is enqueueNegativeSuite(Array of SpecUnitSuiteWork is out, String is relPath, String is content, Int is prio){
		local String is curCase: '';
		local [String] is curExpect: [];
		local String is curSrc: '';
		local Int is casePrefixLen: SpecUnitProtocol:DIRECTIVE_CASE:length();
		local Int is expectPrefixLen: SpecUnitProtocol:DIRECTIVE_EXPECT:length();
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if({ segRaw:endsWith(suffix: "\r") }, { segRaw:substring(start: 0, end: segRaw:length() - 1) }, { segRaw });
			if({ seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_CASE) }, {
				if({ curCase != '' }, {
					out:add(item: SpecUnitSuiteWork(path: "{{relPath}}#{{curCase}}", kind: SpecUnitProtocol:KIND_NEGATIVE_CASE, expect: curExpect, inlineSource: curSrc, expectedTests: 1, priorityPosition: prio));
				});
				curCase: seg:substring(start: casePrefixLen, end: seg:length()):trim();
				curExpect: [];
				curSrc: '';
			}, {
				if({ curCase != '' }, {
					if({ seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_EXPECT) }, {
						curExpect:push(item: seg:substring(start: expectPrefixLen, end: seg:length()));
					}, {
						curSrc: "{{curSrc}}{{seg}}\n";
					});
				});
			});
		});
		if({ curCase != '' }, {
			out:add(item: SpecUnitSuiteWork(path: "{{relPath}}#{{curCase}}", kind: SpecUnitProtocol:KIND_NEGATIVE_CASE, expect: curExpect, inlineSource: curSrc, expectedTests: 1, priorityPosition: prio));
		});
	}

	local Function is enqueueFile(Array of SpecUnitSuiteWork is out, String is root, String is relPath){
		local String is absPath: resolveItemPath(root: root, relOrAbs: relPath);
		local String is content: fileRead(path: absPath, default: '');
		if({ content == '' }, { return; });
		local String is kind: '';
		local Int is prio: 0;
		local [String] is expect: [];
		local Int is specunitLen: SpecUnitProtocol:DIRECTIVE_SPECUNIT:length();
		local Int is prioLen: SpecUnitProtocol:DIRECTIVE_PRIORITY:length();
		local Int is expectLen: SpecUnitProtocol:DIRECTIVE_EXPECT:length();
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if({ segRaw:endsWith(suffix: "\r") }, { segRaw:substring(start: 0, end: segRaw:length() - 1) }, { segRaw });
			if({ seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_SPECUNIT) }, {
				kind: seg:substring(start: specunitLen, end: seg:length()):trim();
			}, {
				if({ seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_PRIORITY) }, {
					prio: seg:substring(start: prioLen, end: seg:length()):trim():parseInt(default: 0);
				}, {
					if({ seg:startsWith(prefix: SpecUnitProtocol:DIRECTIVE_EXPECT) }, {
						expect:push(item: seg:substring(start: expectLen, end: seg:length()));
					});
				});
			});
		});
		if({ kind == SpecUnitProtocol:KIND_NEGATIVE_SUITE }, {
			enqueueNegativeSuite(out: out, relPath: relPath, content: content, prio: prio);
			return;
		});
		if({ (kind == '' || kind == SpecUnitProtocol:KIND_SUITE) && content:contains(needle: 'SpecUnitTest') }, {
			kind: SpecUnitProtocol:KIND_SUITE;
		}, {
			if({ kind == SpecUnitProtocol:KIND_SUITE }, { kind: ''; });
		});
		if({ kind == '' || kind == SpecUnitProtocol:KIND_HELPER }, { return; });
		local Int is estTests: if({ kind == SpecUnitProtocol:KIND_SUITE }, { estimateTestCount(content: content) }, { 1 });
		out:add(item: SpecUnitSuiteWork(path: relPath, kind: kind, expect: expect, inlineSource: '', expectedTests: estTests, priorityPosition: prio));
	}

	local Function is enqueueTree(Array of SpecUnitSuiteWork is out, String is root, String is absDir, String is relDir){
		Dir:dirList(path: absDir):each(action: local Function(String is name){
			if({ name:startsWith(prefix: '.') }, { return; });
			local String is childAbs: "{{absDir}}/{{name}}";
			local String is childRel: "{{relDir}}{{name}}";
			local Array of String is children: Dir:dirList(path: childAbs);
			if({ children:length() > 0 }, {
				:enqueueTree(out: out, root: root, absDir: childAbs, relDir: "{{childRel}}/");
			}, {
				if({ name:endsWith(suffix: '.spec') }, {
					:enqueueFile(out: out, root: root, relPath: childRel);
				});
			});
		});
	}

	## Discovers runnable SpecUnit work items across comma-separated [dirsRaw] under [root].
	Function of Array of SpecUnitSuiteWork is discover(String is root, String is dirsRaw){
		local Array of SpecUnitSuiteWork is out: Array();
		dirsRaw:split(delimiter: ','):each(action: local Function(String is raw){
			local String is d: raw:trim();
			if({ d == '' }, { return; });
			local String is absDir: :resolveItemPath(root: root, relOrAbs: d);
			if({ Dir:dirList(path: absDir):length() > 0 }, {
				local String is prefix: if({ d:endsWith(suffix: '/') }, { d }, { "{{d}}/" });
				:enqueueTree(out: out, root: root, absDir: absDir, relDir: prefix);
			}, {
				if({ d:endsWith(suffix: '.spec') }, {
					:enqueueFile(out: out, root: root, relPath: d);
				});
			});
		});
		# Stable insertion sort by priorityPosition ascending
		local Int is n: out:length();
		range(start: 1, end: n, worker: local Function(Int is i){
			local SpecUnitSuiteWork is keyItem: out:get(index: i);
			local Int is keyPrio: keyItem:priorityPosition;
			local Int is j: i - 1;
			while({ j >= 0 && out:get(index: j):priorityPosition > keyPrio }, {
				out:set(index: j + 1, item: out:get(index: j));
				j: j - 1;
			});
			out:set(index: j + 1, item: keyItem);
		});
		return out;
	}

	## Discovers runnable SpecUnit suites in the standard test directories under [root].
	Function of Array of SpecUnitSuiteWork is discoverDefaultDirs(String is root){
		local Array of String is candDirs: Array();
		local Array of String is defaults: SpecUnitProtocol:defaultTestDirs();
		local Int is di: 0;
		while({ di < defaults:length() }, {
			local String is sub: defaults:get(index: di);
			local String is fullSub: "{{root}}/{{sub}}";
			if({ Dir:dirList(path: fullSub):length() > 0 }, {
				candDirs:add(item: sub);
			});
			di: di + 1;
		});
		local String is dirsArg: if({ candDirs:length() > 0 }, { candDirs:join(separator: ',') }, { '.' });
		return discover(root: root, dirsRaw: dirsArg);
	}

	## Compiles one [SpecUnitSuiteWork] item. Negative items and compile failures finish immediately (`hasOutcome: true`);
	## runnable items return a [SpecUnitReadyRun] with `binPath` ready for [executeStep].
	Function of SpecUnitReadyRun is compileStep(
		SpecUnitSuiteWork is item,
		Int is idx,
		String is root,
		String is specBin: '',
		Int is compileTimeoutSec: 300
	){
		local String is effectiveSpecBin: if({ specBin != '' }, { specBin }, { resolveSpecBin(root: root) });
		local Array of String is effectiveDirs: resolveSourceDirs(root: root);
		local String is srcDirFlags: buildSourceDirFlags(dirs: effectiveDirs);
		local SpecUnitSuiteOutcome is outcome: SpecUnitSuiteOutcome(path: item:path, kind: item:kind);

		if({ item:kind == SpecUnitProtocol:KIND_NEGATIVE || item:kind == SpecUnitProtocol:KIND_NEGATIVE_CASE }, {
			local String is src: '';
			local Boolean is tempSrc: false;
			if({ item:kind == SpecUnitProtocol:KIND_NEGATIVE_CASE }, {
				src: workPath(suffix: '.spec', idx: idx, stem: 'negcase');
				fileWrite(path: src, content: item:inlineSource, onSuccess: local Function(Int is _n){}, onError: local Function(SpecError of FileError is _e){});
				tempSrc: true;
			}, {
				src: item:path;
			});
			local String is bin: workPath(suffix: '.neg', idx: idx, stem: 'neg');
			local String is outPath: "{{bin}}.out";
			local String is cmd: withTimeout(cmd: "\"{{effectiveSpecBin}}\" --quiet --threads 1{{srcDirFlags}} -i \"{{src}}\" -o \"{{bin}}\"", timeoutSec: compileTimeoutSec);
			local Map of String to String is res: Process:measure(command: 'sh', args: Array(['-c', "cd \"{{root}}\" && {{cmd}} > \"{{outPath}}\" 2>&1"]));
			local Int is status: res:getInt(key: 'exit', default: -1);
			local String is diag: fileRead(path: outPath, default: '');
			safeRemove(path: outPath);
			safeRemove(path: bin);
			if({ tempSrc }, { safeRemove(path: src); });
			if({ status == SpecUnitProtocol:EXIT_TIMEOUT_TERM || status == SpecUnitProtocol:EXIT_TIMEOUT_KILL }, {
				outcome:passed: false;
				outcome:note: "timed out after {{compileTimeoutSec}}s (killed)";
			}, {
				if({ status == 0 }, {
					outcome:passed: false;
					outcome:note: 'compiled without error (expected failure)';
				}, {
					if({ !allPresent(text: diag, expect: item:expect) }, {
						outcome:passed: false;
						outcome:note: 'missing expected diagnostic';
					});
				});
			});
			outcome:rawOutput: diag;
			outcome:testsPassed: if({ outcome:passed }, { 1 }, { 0 });
			outcome:testsFailed: if({ outcome:passed }, { 0 }, { 1 });
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: outcome:passed, output: diag:trim())]);
			return SpecUnitReadyRun(idx: idx, item: item, hasOutcome: true, outcome: outcome);
		});

		local String is src: item:path;
		local String is exeSuffix: if({ Process:osName() == 'windows' }, { '.exe' }, { '.bin' });
		local String is bin: workPath(suffix: exeSuffix, idx: idx, stem: fileStem(path: item:path));
		local String is compileOut: "{{bin}}.compile";
		local String is compileCmd: withTimeout(cmd: "\"{{effectiveSpecBin}}\" --quiet --threads 1{{srcDirFlags}} -i \"{{src}}\" -o \"{{bin}}\"", timeoutSec: compileTimeoutSec);
		local Map of String to String is cRes: Process:measure(command: 'sh', args: Array(['-c', "cd \"{{root}}\" && {{compileCmd}} > \"{{compileOut}}\" 2>&1"]));
		local Int is cStatus: cRes:getInt(key: 'exit', default: -1);
		if({ cStatus != 0 }, {
			local String is diag: fileRead(path: compileOut, default: '');
			outcome:passed: false;
			outcome:note: if({ cStatus == SpecUnitProtocol:EXIT_TIMEOUT_TERM || cStatus == SpecUnitProtocol:EXIT_TIMEOUT_KILL }, { "compilation timed out after {{compileTimeoutSec}}s (killed)" }, { "compilation failed: {{firstLine(text: diag)}}" });
			outcome:rawOutput: diag;
			outcome:testsPassed: 0;
			outcome:testsFailed: item:expectedTests;
			safeRemove(path: compileOut);
			safeRemove(path: bin);
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: false, output: diag:trim())]);
			return SpecUnitReadyRun(idx: idx, item: item, hasOutcome: true, outcome: outcome);
		});
		safeRemove(path: compileOut);
		return SpecUnitReadyRun(idx: idx, item: item, binPath: bin, hasOutcome: false);
	}

	## Executes a previously compiled [SpecUnitReadyRun] binary under timeout and cleans up temporary files.
	Function of SpecUnitSuiteOutcome is executeStep(
		SpecUnitReadyRun is ready,
		String is root,
		String is specBin: '',
		Int is runTimeoutSec: 120
	){
		if({ ready:hasOutcome }, { return ready:outcome; });
		local String is effectiveSpecBin: if({ specBin != '' }, { specBin }, { resolveSpecBin(root: root) });
		local Array of String is effectiveDirs: resolveSourceDirs(root: root);
		local String is srcDirsEnv: joinSourceDirsEnv(dirs: effectiveDirs);
		local SpecUnitSuiteWork is item: ready:item;
		local SpecUnitSuiteOutcome is outcome: SpecUnitSuiteOutcome(path: item:path, kind: item:kind);
		local String is bin: ready:binPath;
		local String is runOut: "{{bin}}.out";
		local String is reportPath: "{{bin}}.report";
		local String is runCmd: withTimeout(cmd: "\"{{bin}}\"", timeoutSec: runTimeoutSec);
		local String is envCmd: "export {{SpecUnitProtocol:ENV_SPEC_BIN}}=\"{{effectiveSpecBin}}\" && export {{SpecUnitProtocol:ENV_SOURCE_DIRS}}=\"{{srcDirsEnv}}\" && export {{SpecUnitProtocol:ENV_REPORT_PATH}}=\"{{reportPath}}\"";
		local Map of String to String is rRes: Process:measure(command: 'sh', args: Array(['-c', "cd \"{{root}}\" && {{envCmd}} && {{runCmd}} < /dev/null > \"{{runOut}}\" 2>&1"]));
		local Int is rStatus: rRes:getInt(key: 'exit', default: -1);
		local String is out: fileRead(path: runOut, default: '');
		local String is reportText: fileRead(path: reportPath, default: '');
		local Boolean is timedOut: rStatus == SpecUnitProtocol:EXIT_TIMEOUT_TERM || rStatus == SpecUnitProtocol:EXIT_TIMEOUT_KILL;
		safeRemove(path: bin);
		safeRemove(path: runOut);
		safeRemove(path: reportPath);

		outcome:rawOutput: out;
		if({ item:kind == SpecUnitProtocol:KIND_RUN_FAIL }, {
			if({ timedOut }, {
				outcome:passed: false;
				outcome:note: "timed out after {{runTimeoutSec}}s (killed)";
			}, {
				if({ rStatus == 0 }, {
					outcome:passed: false;
					outcome:note: 'exited 0 but must fail';
				}, {
					if({ !allPresent(text: out, expect: item:expect) }, {
						outcome:passed: false;
						outcome:note: 'missing expected run diagnostic';
					});
				});
			});
			outcome:testsPassed: if({ outcome:passed }, { 1 }, { 0 });
			outcome:testsFailed: if({ outcome:passed }, { 0 }, { 1 });
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: outcome:passed, output: out:trim())]);
			return outcome;
		});

		outcome:passed: rStatus == 0;
		if({ timedOut }, {
			outcome:passed: false;
			outcome:note: "timed out after {{runTimeoutSec}}s (killed)";
		});
		if({ reportText:trim() != '' }, {
			outcome:cases: parseStructuredReport(reportText: reportText, outcome: outcome);
			if({ !outcome:passed && outcome:note == '' }, {
				outcome:note: "exit {{rStatus}}";
			});
		}, {
			if({ outcome:passed }, {
				outcome:passed: false;
				outcome:note: 'exited 0 but produced no SpecUnit report';
			});
			if({ !outcome:passed && outcome:note == '' }, {
				outcome:note: "exit {{rStatus}} — {{firstLine(text: out)}}";
			});
			outcome:testsPassed: 0;
			outcome:testsFailed: item:expectedTests;
			outcome:cases: Array([SpecUnitCaseResult(name: item:path, passed: false, output: if({ out:trim() != '' }, { out:trim() }, { outcome:note }))]);
		});
		return outcome;
	}

	## Compiles and runs a single [SpecUnitSuiteWork] item, invoking [onCompiling] and [onRunning] phase callbacks.
	Function of SpecUnitSuiteOutcome is runSuite(
		SpecUnitSuiteWork is item,
		Int is idx,
		String is root,
		String is specBin: '',
		Int is compileTimeoutSec: 300,
		Int is runTimeoutSec: 120,
		Function is onCompiling: local Function(){},
		Function is onRunning: local Function(Int is _done, Int is _total, Int is _passed, Int is _failed){}
	){
		onCompiling();
		local SpecUnitReadyRun is ready: compileStep(
			item: item,
			idx: idx,
			root: root,
			specBin: specBin,
			compileTimeoutSec: compileTimeoutSec
		);
		if({ ready:hasOutcome }, { return ready:outcome; });
		onRunning(0, item:expectedTests, 0, 0);
		return executeStep(ready: ready, root: root, specBin: specBin, runTimeoutSec: runTimeoutSec);
	}

	## Runs [suites] under [root] in parallel using the standard SpecUnit worker pool
	## (executing ready binaries takes priority over compiling new suites), reporting
	## lifecycle progress to [listener].
	Function is runBatchParallel(
		String is root,
		Array of SpecUnitSuiteWork is suites,
		SpecUnitBatchListener is listener
	){
		local Int is total: suites:length();
		if({ total <= 0 }, { return; });

		local Int is cores: Process:threadCount();
		local Int is threads: cores - 2;
		if({ threads < 1 }, { threads: 1; });
		if({ threads > total }, { threads: total; });

		local SpinLock is qLock: SpinLock();
		local Array of SpecUnitReadyRun is readyRuns: Array();
		local Array of Int is nextIdxBox: Array([0]);
		local Array of Int is activeBox: Array([0]);

		local ReadOnly of Array of SpecUnitSuiteWork is roSuites: ReadOnly(value: suites);
		local ReadOnly of SpecUnitBatchListener is roListener: ReadOnly(value: listener);
		local ReadOnly of SpinLock is roQLock: ReadOnly(value: qLock);
		local ReadOnly of Array of SpecUnitReadyRun is roReady: ReadOnly(value: readyRuns);
		local ReadOnly of Array of Int is roNextIdx: ReadOnly(value: nextIdxBox);
		local ReadOnly of Array of Int is roActive: ReadOnly(value: activeBox);

		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is runScope){
				local Array of Task is workers: Array();
				times(count: threads, worker: local Function(Int is _ti){
					local Task is wt: runScope:spawn(task: local Function(){
						local SpecUnitBatchRunner is wRunner: SpecUnitBatchRunner();
						local Array of SpecUnitSuiteWork is wSuites: roSuites:get();
						local SpecUnitBatchListener is wListener: roListener:get();
						local SpinLock is ql: roQLock:get();
						local Array of SpecUnitReadyRun is rr: roReady:get();
						local Array of Int is ni: roNextIdx:get();
						local Array of Int is ac: roActive:get();
						local Boolean is wKeep: true;
						while({ wKeep }, {
							if({ wListener:isCancelled() }, {
								wKeep: false;
							}, {
								local SpecUnitReadyRun is rItem: SpecUnitReadyRun();
								local Int is cIdx: -1;
								local Boolean is waitPending: false;

								ql:lock();
								if({ rr:length() > 0 }, {
									rItem: rr:get(index: 0);
									rr:removeAt(index: 0);
									ac:set(index: 0, item: ac:get(index: 0) + 1);
								}, {
									local Int is nextI: ni:get(index: 0);
									if({ nextI < wSuites:length() }, {
										cIdx: nextI;
										ni:set(index: 0, item: nextI + 1);
										ac:set(index: 0, item: ac:get(index: 0) + 1);
									}, {
										if({ ac:get(index: 0) > 0 }, {
											waitPending: true;
										}, {
											wKeep: false;
										});
									});
								});
								ql:unlock();

								if({ rItem:idx >= 0 }, {
									local SpecUnitSuiteWork is wItem: rItem:item;
									wListener:onRunning(idx: rItem:idx, expectedTests: wItem:expectedTests);
									local SpecUnitSuiteOutcome is out: wRunner:executeStep(ready: rItem, root: root);
									wListener:onCompleted(idx: rItem:idx, expectedTests: wItem:expectedTests, outcome: out);
									ql:lock();
									ac:set(index: 0, item: ac:get(index: 0) - 1);
									ql:unlock();
								}, {
									if({ cIdx >= 0 }, {
										local SpecUnitSuiteWork is wItem: wSuites:get(index: cIdx);
										wListener:onCompiling(idx: cIdx);
										local SpecUnitReadyRun is compiled: wRunner:compileStep(
											item: wItem,
											idx: cIdx,
											root: root
										);
										if({ compiled:hasOutcome }, {
											wListener:onCompleted(idx: cIdx, expectedTests: wItem:expectedTests, outcome: compiled:outcome);
											ql:lock();
											ac:set(index: 0, item: ac:get(index: 0) - 1);
											ql:unlock();
										}, {
											ql:lock();
											rr:add(item: compiled);
											ac:set(index: 0, item: ac:get(index: 0) - 1);
											ql:unlock();
										});
									}, {
										if({ waitPending }, {
											Process:sleep(milliseconds: 10);
										});
									});
								});
							});
						});
					});
					workers:add(item: wt);
				});
				runScope:awaitAll(group: workers);
			}
		);
	}
}
