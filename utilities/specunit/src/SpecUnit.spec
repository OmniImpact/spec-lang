#! Package specunit
#! The SpecUnit test runner CLI composition root.
#! Discovers test suites via [TestDiscovery], pipelines compilation across scopes
#! via [SpecTestScheduler] so cores stay busy between scope boundaries, executes
#! compiled binaries in strict scope order, and reports failures with a CI exit code.

Class is SpecUnit{
	replace [String] is namespace: ['specunit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'core', SpecError],
		['base', 'data', ToolchainConfig],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'sys', 'thread', [Task, ThreadScope]],
		['specunit', 'coordinator', [SpecTestScheduler, TestDiscovery]],
		['specunit', 'model', [ReadyRunItem, SuiteResult, WorkItem]]
	];

	replace Function of Boolean is SpecErrorHandler(SpecError is error){
		line(color256(code: 203, text: 'specunit: unhandled error: ' . error:toString()));
		exit(status: 1);
		return true;
	}

	local String is timeoutTool: '';
	local Int is maxScopeLevel: 4;
	local String is groupFilter: '';

	local Function of Int is parseScopeArg(String is raw){
		local String is low: raw:trim():toLower();
		if { low == '' || low == 'deep' } then { return 4; }
		if { low == 'surface' } then { return 0; }
		if { low == 'structure' } then { return 1; }
		if { low == 'behavior' } then { return 2; }
		if { low == 'stress' } then { return 3; }
		line(color256(code: 203, text: "specunit: invalid --scope '{{raw}}' (expected surface, structure, behavior, stress, deep)"));
		exit(status: 1);
		return 4;
	}

	local Function of String is normalizeGroupFilter(String is raw){
		local Array of String is out: Array();
		raw:split(delimiter: "\n"):each(action: local Function(String is lineRaw){
			lineRaw:split(delimiter: ','):each(action: local Function(String is seg){
				local String is t: seg:trim();
				if { t != '' } then { out:add(item: t); }
			});
		});
		return out:join(separator: ',');
	}

	## Probes once at startup for GNU `timeout` or Homebrew `gtimeout`.
	Function of String is detectTimeoutTool(){
		if { Process:osName() == 'windows' } then { return ''; }
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v timeout >/dev/null 2>&1'])) == 0 } then { return 'timeout'; }
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v gtimeout >/dev/null 2>&1'])) == 0 } then { return 'gtimeout'; }
		return '';
	}

	replace Function is init(Map of String is _args){
		local Cli is cli: Cli():parseOrExit();

		timeoutTool: :detectTimeoutTool();
		local String is specBin: cli:getString(name: 'spec', default: 'bin/spec');
		if { specBin == '.' || specBin == '' } then { specBin: 'bin/spec'; }
		local String is root: cli:getString(name: 'root', default: '.');
		local String is dirsRaw: cli:getString(name: 'tests');
		local String is srcDirsRaw: cli:getString(name: 'source-dirs');
		local Boolean is useLlvm: cli:getBool(name: 'llvm');
		local Boolean is prettyMode: cli:getBool(name: 'pretty');
		maxScopeLevel: :parseScopeArg(raw: cli:getString(name: 'scope', default: 'deep'));
		groupFilter: :normalizeGroupFilter(raw: cli:getString(name: 'group'));
		local String is srcDirFlags: :buildSourceDirFlags(raw: srcDirsRaw);
		if { useLlvm } then { srcDirFlags: ' --llvm' . srcDirFlags; }

		local Int is cores: Process:threadCount();
		local Int is threads: if({ cli:has(name: 'threads') }, { cli:getInt(name: 'threads', default: 1) }, { cores - 2 });
		if { threads < 1 } then { threads: 1; }
		local Int is timeoutSec: cli:getInt(name: 'timeout', default: 120);
		if { timeoutSec < 5 } then { timeoutSec: 5; }
		local Int is compileTimeoutSec: cli:getInt(name: 'compile-timeout', default: 300);
		if { compileTimeoutSec < 10 } then { compileTimeoutSec: 10; }

		local TestDiscovery is discovery: (maxScopeLevel: maxScopeLevel, groupFilter: groupFilter);
		if { !discovery:scanDirs(dirsRaw: dirsRaw, root: root) } then {
			line(color256(code: 203, text: 'specunit: test directory not found: ' . discovery:missingDir));
			exit(status: 1);
		}
		if { discovery:items:length() == 0 } then {
			line(color256(code: 203, text: 'specunit: no test suites found in: ' . dirsRaw));
			exit(status: 1);
		}

		local Int is totalSuites: discovery:items:length();
		local Int is poolThreads: if({ threads > totalSuites }, { totalSuites }, { threads });
		local SpecTestScheduler is sched: ();
		sched:configure(
			items: discovery:items,
			maxScopeLevel: maxScopeLevel,
			threads: poolThreads,
			cores: cores,
			prettyMode: prettyMode,
			specBin: specBin
		);

		local <<SpecUnit>> is roRunner: :;
		local >>SpecTestScheduler<< is schedQ: ();
		times poolThreads { (Int is _qi)
			schedQ:push(item: sched);
		}
		ThreadScope:open(body: local Function(ThreadScope is scope){
			sched:openInitialScope(scope: scope);
			local Array of Task is workers: Array();
			times poolThreads { (Int is ti)
				local Task is wt: scope:spawn(task: local Function(){
					local SpecTestScheduler is wSched: schedQ:pop(default: SpecTestScheduler());
					roRunner:runWorkerLoop(
						threadIndex: ti,
						sched: wSched,
						scope: scope,
						specBin: specBin,
						root: root,
						srcDirFlags: srcDirFlags,
						timeoutSec: timeoutSec,
						compileTimeoutSec: compileTimeoutSec
					);
				});
				workers:add(item: wt);
			}
			scope:awaitAll(group: workers);
		});

		:report(results: sched:results);
	}

	local Function is runWorkerLoop(
		Int is threadIndex,
		SpecTestScheduler is sched,
		ThreadScope is scope,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is timeoutSec,
		Int is compileTimeoutSec
	){
		local Boolean is keepGoing: true;
		while { keepGoing } {
			# Running compiled tests in the active scope always takes priority over compiling.
			local ReadyRunItem is rItem: sched:nextReadyRun();
			if { rItem:idx >= 0 } then {
				sched:markRunning(threadIndex: threadIndex, itemPath: rItem:item:path);
				:executeReadyItem(sched: sched, scope: scope, rItem: rItem, specBin: specBin, root: root, timeoutSec: timeoutSec);
				sched:markWorkerIdle(threadIndex: threadIndex);
			} else {
				# Keep cores fed by compiling the next item from the unified multi-scope queue.
				local Int is idx: sched:nextCompileIndex();
				if { idx >= 0 } then {
					local WorkItem is item: sched:compileQueue:get(index: idx);
					sched:markStarted(threadIndex: threadIndex, item: item);
					:compileItem(
						sched: sched,
						scope: scope,
						item: item,
						idx: idx,
						specBin: specBin,
						root: root,
						srcDirFlags: srcDirFlags,
						timeoutSec: compileTimeoutSec
					);
					sched:markWorkerIdle(threadIndex: threadIndex);
				} else {
					if { sched:hasPendingWork() } then {
						Process:sleep(milliseconds: 10);
					} else {
						keepGoing: false;
					}
				}
			}
		}
	}

	Function of String is buildSourceDirFlags(String is raw){
		local Array of String is dirs: Array();
		if { raw != '' } then {
			raw:split(delimiter: ','):each(action: local Function(String is seg){
				local String is sd: seg:trim();
				if { sd != '' } then { dirs:add(item: sd); }
			});
		}
		local Array of String is mDirs: ToolchainConfig:manifestSourceDirs(projectDir: '.');
		each mDirs { (String is md)
			if { !dirs:contains(search: md) } then { dirs:add(item: md); }
		}
		if { !ToolchainConfig:hasStdlibDir(sourceDirs: dirs) } then {
			local String is stdDir: ToolchainConfig:resolveStdlibDir(projectDir: '.');
			if { stdDir == '' && ToolchainConfig:isStdlibDir(dir: 'stdlib/src') } then { stdDir: 'stdlib/src'; }
			if { stdDir != '' } then { dirs:add(item: stdDir); }
		}
		if { !ToolchainConfig:hasSpecUnitDir(sourceDirs: dirs) } then {
			local String is unitDir: ToolchainConfig:resolveSpecUnitDir(projectDir: '.');
			if { unitDir == '' && ToolchainConfig:isSpecUnitDir(dir: 'utilities/specunit/src') } then { unitDir: 'utilities/specunit/src'; }
			if { unitDir != '' } then { dirs:add(item: unitDir); }
		}
		local Boolean is hasTooling: false;
		each dirs { (String is d)
			if { ToolchainConfig:isToolingDir(dir: d) } then { hasTooling: true; }
		}
		if { !hasTooling } then {
			local String is toolDir: ToolchainConfig:resolveToolingDir(projectDir: '.');
			if { toolDir == '' && ToolchainConfig:isToolingDir(dir: 'tooling/src') } then { toolDir: 'tooling/src'; }
			if { toolDir != '' } then { dirs:add(item: toolDir); }
		}
		local Array of String is flags: Array();
		each dirs { (String is sd)
			flags:add(item: "-s \"{{sd}}\"");
		}
		return if({ flags:length() > 0 }, { " " . flags:join(separator: ' ') }, { '' });
	}

	local Function of String is resolveItemPath(String is root, String is relOrAbs){
		if { relOrAbs:startsWith(prefix: '/') || (relOrAbs:length() >= 2 && relOrAbs:substring(start: 1, end: 2) == ':') } then {
			return relOrAbs;
		}
		return root . '/' . relOrAbs;
	}

	local Function of String is withTimeout(String is cmd, Int is timeoutSec){
		if { timeoutTool == '' } then { return cmd; }
		return "{{timeoutTool}} --kill-after=5 {{timeoutSec}}s {{cmd}}";
	}

	## Counts the `[PASS]`/`[FAIL]` rows of a suite binary's report table in [out],
	## bare or inside the Cleo box border (`│ [PASS] ...`). Returns `[passed, failed]`.
	Function of [Int] is countReportTests(String is out){
		local Int is p: 0;
		local Int is f: 0;
		out:split(delimiter: "\n"):each(action: local Function(String is ln){
			if { ln:startsWith(prefix: '[PASS] ') || ln:startsWith(prefix: '│ [PASS] ') } then {
				p: p + 1;
			} else {
				if { ln:startsWith(prefix: '[FAIL] ') || ln:startsWith(prefix: '│ [FAIL] ') } then { f: f + 1; }
			}
		});
		return [p, f];
	}

	local Function is compileItem(
		SpecTestScheduler is sched,
		ThreadScope is scope,
		WorkItem is item,
		Int is idx,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is timeoutSec
	){
		if { item:kind == 'negative' || item:kind == 'negative-case' } then {
			:runNegative(sched: sched, scope: scope, item: item, idx: idx, specBin: specBin, root: root, srcDirFlags: srcDirFlags, timeoutSec: timeoutSec);
			return;
		}
		local String is src: :resolveItemPath(root: root, relOrAbs: item:path);
		local String is exeSuffix: if({ Process:osName() == 'windows' }, { '.exe' }, { '.bin' });
		local String is bin: :workPath(suffix: exeSuffix, idx: idx, stem: :fileStem(path: item:path));
		local String is compileOut: bin . '.compile';
		local String is compileCmd: :withTimeout(cmd: '"' . specBin . '" --quiet --threads 1 -O 0' . srcDirFlags . ' -i "' . src . '" -o "' . bin . '"', timeoutSec: timeoutSec);
		local Array of String is cArgs: Array(['-c', 'cd "' . root . '" && ' . compileCmd . ' > "' . compileOut . '" 2>&1']);
		local Map of String is cRes: Process:measure(command: 'sh', args: cArgs);
		local Int is cStatus: cRes:getInt(key: 'exit', default: -1);
		local Int is cCpu: cRes:getInt(key: 'cpu_us', default: 0);
		local Int is cRss: cRes:getInt(key: 'rss_kb', default: 0);
		if { cStatus != 0 } then {
			sched:recordMetrics(scopeLevel: item:scopeLevel, cpuUs: cCpu, rssKb: cRss);
			local String is diag: fileRead(path: compileOut, default: '');
			local String is note: if(
				{ cStatus == 124 || cStatus == 137 },
				{ "compilation timed out after {{timeoutSec}}s (killed)" },
				{ "compilation failed: {{:firstErrorLine(text: diag)}}" }
			);
			sched:recordResult(
				res: SuiteResult(
					suiteName: item:path,
					passed: false,
					note: note,
					report: diag,
					scopeLevel: item:scopeLevel,
					expectedTests: item:expectedTests,
					tPassed: 0,
					tFailed: item:expectedTests
				),
				scope: scope
			);
			:safeRemove(path: compileOut);
			:safeRemove(path: bin);
			return;
		}
		:safeRemove(path: compileOut);
		sched:enqueueReadyRun(rItem: ReadyRunItem(item: item, idx: idx, binPath: bin, compileCpuUs: cCpu, compileRssKb: cRss));
	}

	local Function is executeReadyItem(
		SpecTestScheduler is sched,
		ThreadScope is scope,
		ReadyRunItem is rItem,
		String is specBin,
		String is root,
		Int is timeoutSec
	){
		local WorkItem is item: rItem:item;
		local String is bin: rItem:binPath;
		local String is runOut: bin . '.out';
		local String is runCmd: :withTimeout(cmd: '"' . bin . '"', timeoutSec: timeoutSec);
		local String is envPrefix: "export SPEC_BIN=\"{{specBin}}\" && export SPECUNIT_MAX_SCOPE=\"{{maxScopeLevel}}\"";
		if { groupFilter != '' } then {
			envPrefix: "{{envPrefix}} && export SPECUNIT_GROUP=\"{{groupFilter}}\"";
		}
		local Array of String is rArgs: Array(['-c', "cd \"{{root}}\" && {{envPrefix}} && {{runCmd}} < /dev/null > \"{{runOut}}\" 2>&1"]);
		local Map of String is rRes: Process:measure(command: 'sh', args: rArgs);
		local Int is rStatus: rRes:getInt(key: 'exit', default: -1);
		local Int is totalCpu: rItem:compileCpuUs + rRes:getInt(key: 'cpu_us', default: 0);
		local Int is rRss: rRes:getInt(key: 'rss_kb', default: 0);
		local Int is maxRss: if({ rRss > rItem:compileRssKb }, { rRss }, { rItem:compileRssKb });
		sched:recordMetrics(scopeLevel: item:scopeLevel, cpuUs: totalCpu, rssKb: maxRss);
		local String is out: fileRead(path: runOut, default: '');
		local Boolean is timedOut: rStatus == 124 || rStatus == 137;
		local Boolean is passed: true;
		local String is note: '';
		local Int is tPassed: 0;
		local Int is tFailed: 0;
		if { item:kind == 'run-fail' } then {
			if { timedOut } then {
				passed: false;
				note: "timed out after {{timeoutSec}}s (killed)";
			} else {
				if { rStatus == 0 } then {
					passed: false;
					note: 'exited 0 but must fail';
				} else {
					if { !:allPresent(text: out, expect: item:expect) } then {
						passed: false;
						note: 'missing expected run diagnostic';
					}
				}
			}
			tPassed: if({ passed }, { 1 }, { 0 });
			tFailed: if({ passed }, { 0 }, { 1 });
		} else {
			passed: rStatus == 0;
			local [Int] is counts: :countReportTests(out: out);
			tPassed: counts:get(index: 0);
			tFailed: counts:get(index: 1);
			if { timedOut } then {
				passed: false;
				note: "timed out after {{timeoutSec}}s (killed)";
			} else {
				if { passed && !out:contains(needle: 'SpecUnit') } then {
					passed: false;
					note: 'exited 0 but produced no SpecUnit report table';
				}
				# Discovery only schedules a suite with a class in scope, so a clean
				# exit that ran no tests means the binary filtered everything out.
				if { passed && note == '' && tPassed + tFailed == 0 && item:expectedTests > 0 } then {
					passed: false;
					note: "exited 0 but ran no tests (expected {{item:expectedTests}})";
				}
				if { !passed && note == '' } then {
					note: "exit {{rStatus}} — {{:firstLine(text: out)}}";
				}
			}
		}
		sched:recordResult(
			res: SuiteResult(
				suiteName: item:path,
				passed: passed,
				note: note,
				report: out,
				scopeLevel: item:scopeLevel,
				expectedTests: item:expectedTests,
				tPassed: tPassed,
				tFailed: tFailed
			),
			scope: scope
		);
		:safeRemove(path: bin);
		:safeRemove(path: runOut);
	}

	local Function is runNegative(
		SpecTestScheduler is sched,
		ThreadScope is scope,
		WorkItem is item,
		Int is idx,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is timeoutSec
	){
		local String is src: '';
		local Boolean is tempSrc: false;
		if { item:kind == 'negative-case' } then {
			src: :workPath(suffix: '.spec', idx: idx, stem: 'negcase');
			fileWriteResult(path: src, content: item:inlineSource):isOk();
			tempSrc: true;
		} else {
			src: :resolveItemPath(root: root, relOrAbs: item:path);
		}
		local String is compileOut: :workPath(suffix: '.compile', idx: idx, stem: :fileStem(path: item:path));
		local String is compileCmd: :withTimeout(cmd: '"' . specBin . '" --quiet --threads 1' . srcDirFlags . ' -i "' . src . '" -o "/dev/null"', timeoutSec: timeoutSec);
		local Array of String is cArgs: Array(['-c', 'cd "' . root . '" && ' . compileCmd . ' > "' . compileOut . '" 2>&1']);
		local Map of String is cRes: Process:measure(command: 'sh', args: cArgs);
		local Int is cStatus: cRes:getInt(key: 'exit', default: -1);
		sched:recordMetrics(scopeLevel: item:scopeLevel, cpuUs: cRes:getInt(key: 'cpu_us', default: 0), rssKb: cRes:getInt(key: 'rss_kb', default: 0));
		local String is cText: fileRead(path: compileOut, default: '');
		local Boolean is passed: true;
		local String is note: '';
		if { cStatus == 124 || cStatus == 137 } then {
			passed: false;
			note: "compilation timed out after {{timeoutSec}}s (killed)";
		} else {
			if { cStatus == 0 } then {
				passed: false;
				note: 'compilation succeeded but must fail';
			} else {
				if { !:allPresent(text: cText, expect: item:expect) } then {
					passed: false;
					note: 'missing expected diagnostic';
				}
			}
		}
		local Int is tp: if({ passed }, { 1 }, { 0 });
		local Int is tf: if({ passed }, { 0 }, { 1 });
		sched:recordResult(
			res: SuiteResult(
				suiteName: item:path,
				passed: passed,
				note: note,
				report: cText,
				scopeLevel: item:scopeLevel,
				expectedTests: 1,
				tPassed: tp,
				tFailed: tf
			),
			scope: scope
		);
		:safeRemove(path: compileOut);
		if { tempSrc } then { :safeRemove(path: src); }
	}

	local Function is safeRemove(String is path){
		if { path == '' || !File:fileExists(path: path) } then { return; }
		fileRemove(path: path);
	}

	local Function of String is workPath(String is suffix, Int is idx, String is stem){
		return "{{Uri:systemTempDir()}}/specrun_{{Process:getPid()}}_{{idx}}_{{stem}}{{suffix}}";
	}

	local Function is report(Array of SuiteResult is results){
		local Int is failed: 0;
		results:each(action: local Function(SuiteResult is r){
			if { !r:passed } then { failed: failed + 1; }
		});
		if { failed > 0 } then {
			line('');
			line(bold() . color256(code: 203, text: '== Failures =='));
			results:each(action: local Function(SuiteResult is r){
				if { !r:passed } then {
					line(color256(code: 203, text: "[FAIL] {{r:name}}  {{r:note}}"));
					if { r:report != '' } then {
						line(color256(code: 203, text: r:report));
					}
				}
			});
		}
		exit(status: if({ failed > 0 }, { 1 }, { 0 }));
	}

	local Function of Boolean is allPresent(String is text, [String] is expect){
		local Boolean is all: true;
		each expect { (String is msg)
			if { !text:contains(needle: msg) } then { all: false; }
		}
		return all;
	}

	local Function of String is firstLine(String is text){
		if { text == '' } then { return ''; }
		local Int is nl: text:indexOf(search: "\n", default: text:length());
		return text:substring(start: 0, end: nl);
	}

	local Function of String is firstErrorLine(String is text){
		if { text == '' } then { return ''; }
		local String is fallback: '';
		local Array of String is lines: text:split(delimiter: "\n");
		each lines { (String is rawLine)
			local String is line: rawLine:trim();
			if { line != '' } then {
				if { fallback == '' } then { fallback: line; }
				if {
					line:contains(needle: 'error:')
					|| line:contains(needle: 'undefined reference')
					|| line:contains(needle: 'ld:')
					|| line:contains(needle: 'ld.lld:')
				} then {
					return line;
				}
			}
		}
		return fallback;
	}

	local Function of String is fileStem(String is path){
		local Array of String is segs: path:split(delimiter: '/');
		local String is base: segs:get(index: segs:length() - 1);
		local Array of String is parts: base:split(delimiter: '.');
		return parts:get(index: 0);
	}
}
