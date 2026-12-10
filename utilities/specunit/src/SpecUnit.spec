#! Package specunit
#! The SpecUnit test runner — a Spec program that tests Spec programs.
#! It is NOT the compiler and has no compiler test mode: it invokes the
#! spec compiler as a command (one compile thread per test), executes
#! each produced binary under a timeout, records the verdict, and
#! deletes the compiled test (see KNOWLEDGE-SPECDEV.md §4a).
#!
#! CLI:
#!   specunit -s ./bin/spec -t tests/
#!   -s  the spec compiler executable (default: <root>/bin/spec)
#!   -t  a test directory, relative to the root; repeat the flag or
#!       separate entries with commas. Scanned recursively (dot
#!       directories skipped).
#!
#! Classification — every candidate .spec file declares itself by its
#! `#!` banner; unmarked files that mention the specunit package are
#! suites, everything else is a helper or a standalone program and is
#! skipped:
#!   #! specunit: suite      compile, run, exit 0 and no [FAIL] required
#!   #! specunit: negative   compilation MUST fail; every
#!                           `#! expect: <text>` must appear in the
#!                           diagnostics
#!   #! specunit: run-fail   compile must succeed, the run MUST exit
#!                           non-zero, every expect must appear in the
#!                           run output
#!   #! specunit: helper     skip (multi-file fixture partners)
#!
#! Architecture:
#! - SpecTestRegistry: the held state — the work queue and the results.
#!   Held arrays and maps are mutex-protected, so the Parallel wave
#!   reads the queue and records results from every worker thread
#!   safely.
#! - SpecUnit: the entry program. Scans the -t trees, dispatches the
#!   compile+execute wave across Parallel:run workers (threads =
#!   cores - 2), and prints the summary when all tests are done.
#!
#! Report ordering: results appear in queue order. dirList order is the
#! filesystem's; a Spec-level ordering primitive (String:compare over
#! the Buf floor) is a tracked follow-up.

Class is SuiteResult{
	replace [String] is namespace: ['specunit'];

	String is name;
	Boolean is passed: true;
	String is note: '';
	String is report: '';

	replace Function is init(String is suiteName){
		name: suiteName;
	}
}

Class is WorkItem{
	replace [String] is namespace: ['specunit'];

	String is path;
	String is kind;
	[String] is expect: [];
	String is inlineSource: '';
	Int is expectedTests: 1;
	Int is priorityPosition: 0;
	Int is scopeLevel: 2;

	replace Function is init(
		String is itemPath,
		String is itemKind,
		[String] is itemExpect,
		String is source: '',
		Int is expectedTests: 1,
		Int is priorityPosition: 0,
		Int is scopeLevel: 2
	){
		path: itemPath;
		kind: itemKind;
		expect: itemExpect;
		inlineSource: source;
		:expectedTests: expectedTests;
		:priorityPosition: priorityPosition;
		:scopeLevel: scopeLevel;
	}
}

Class is ReadyRunItem{
	replace [String] is namespace: ['specunit'];

	WorkItem is item;
	Int is idx: -1;
	String is binPath: '';
	Int is compileCpuUs: 0;
	Int is compileRssKb: 0;

	replace Function is init(WorkItem is item, Int is idx, String is binPath, Int is compileCpuUs, Int is compileRssKb){
		:item: item;
		:idx: idx;
		:binPath: binPath;
		:compileCpuUs: compileCpuUs;
		:compileRssKb: compileRssKb;
	}
}

Class is SpecTestUi{
	replace [String] is namespace: ['specunit'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, CleoColor, ThrobberShape, ThrobberEffect]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'struct', Map]
	];

	Cleo is ui;
	CleoSection is wSec;
	CleoSlot is wBarSlot: ();
	CleoSection is sSec;
	CleoSection is rSec;
	CleoSection is pSec;
	CleoSlot is pSlot: ();
	Int is total: 0;
	Int is testsTotal: 0;

	[Int] is workerActive: [];
	Map of CleoSlot is suiteNameToSlot: Map:init();
	Int is startedCount: 0;
	Int is completedCount: 0;
	Int is passedCount: 0;
	Int is failedCount: 0;
	Int is testsCompleted: 0;
	Int is testsPassed: 0;
	Int is testsFailed: 0;
	Int is totalCpuUs: 0;
	Int is totalRssKb: 0;
	Int is peakRssKb: 0;
	Int is metricSamples: 0;

	replace Function is init(
		Cleo is ui,
		CleoSection is wSec,
		CleoSlot is wBarSlot,
		CleoSection is sSec,
		CleoSection is rSec,
		CleoSection is pSec,
		CleoSlot is pSlot,
		Int is total,
		Int is testsTotal,
		Int is threads,
		Map of CleoSlot is nameToSlot
	){
		:ui: ui;
		:wSec: wSec;
		:wBarSlot: wBarSlot;
		:sSec: sSec;
		:rSec: rSec;
		:pSec: pSec;
		:pSlot: pSlot;
		:total: total;
		:testsTotal: testsTotal;
		suiteNameToSlot: nameToSlot;
		workerActive: [];
		times threads { (Int is _i)
			workerActive:push(item: 0);
		}
		:renderWorkersBar();
	}

	Function is renderWorkersBar(){
		local Int is n: workerActive:length();
		local Int is activeCount: 0;
		local String is boxes: '';
		times n { (Int is i)
			local Int is st: workerActive:get(index: i);
			if { i > 0 } then { boxes: boxes . ' '; }
			if { st != 0 } then {
				boxes: boxes . '■';
				activeCount: activeCount + 1;
			} else {
				boxes: boxes . '□';
			}
		}
		local String is rt: "{{activeCount}}/{{n}} active";
		wBarSlot:update(text: boxes, rightText: rt);
	}

	Function is syncProgress(){
		local Float is s1: 1.0;
		if { testsTotal > 0 } then {
			s1: (:testsCompleted as Float) / (testsTotal as Float);
		} else {
			if { total > 0 } then {
				s1: (:completedCount as Float) / (total as Float);
			}
		}
		local Float is s2: if({ total > 0 }, { (:startedCount as Float) / (total as Float) }, { 1.0 });
		if { s1 > 1.0 } then { s1: 1.0; }
		if { s2 > 1.0 } then { s2: 1.0; }
		local String is msg: "{{completedCount}}/{{total}} suites · {{testsCompleted}}/{{testsTotal}} tests ({{failedCount}} failed)";
		pSlot:updateProgress(text: msg, stage1: s1, stage2: s2);
	}

	Function is onStarted(Int is threadIndex, String is itemPath){
		startedCount: startedCount + 1;
		if { !ui:state:directOutput } then {
			if { threadIndex >= 0 && threadIndex < workerActive:length() } then {
				workerActive:set(index: threadIndex, item: 1);
			}
			:renderWorkersBar();
		}

		local CleoSlot is slot: sSec:addShapeThrobber(
			shape: ThrobberShape:CIRCLE_DOT,
			effect: ThrobberEffect:BLINK,
			color: CleoColor:ansi(code: 254),
			text: itemPath,
			rightText: 'compiling'
		);
		suiteNameToSlot:set(key: itemPath, value: slot);
		if { !ui:state:directOutput } then {
			:syncProgress();
			ui:flush();
		}
	}

	Function is onCompiledReady(String is itemPath){
		if { ui:state:directOutput } then { return; }
		if { suiteNameToSlot:has(key: itemPath) } then {
			local CleoSlot is slot: suiteNameToSlot:get(key: itemPath, default: CleoSlot());
			slot:update(text: itemPath, rightText: 'queued');
			ui:flush();
		}
	}

	Function is onRunning(Int is threadIndex, String is itemPath){
		if { ui:state:directOutput } then { return; }
		if { threadIndex >= 0 && threadIndex < workerActive:length() } then {
			workerActive:set(index: threadIndex, item: 1);
		}
		:renderWorkersBar();
		if { suiteNameToSlot:has(key: itemPath) } then {
			local CleoSlot is slot: suiteNameToSlot:get(key: itemPath, default: CleoSlot());
			slot:update(text: itemPath, rightText: 'running');
			ui:flush();
		}
	}

	Function is onWorkerIdle(Int is threadIndex){
		if { ui:state:directOutput } then { return; }
		if { threadIndex >= 0 && threadIndex < workerActive:length() } then {
			workerActive:set(index: threadIndex, item: 0);
		}
		:renderWorkersBar();
	}

	Function is onResult(String is name, Boolean is passed, String is note, Int is expectedTests, Int is tPassed, Int is tFailed){
		completedCount: completedCount + 1;
		if { passed } then { passedCount: passedCount + 1; }
		if { !passed } then { failedCount: failedCount + 1; }
		local Int is actualTests: tPassed + tFailed;
		if { actualTests <= 0 } then {
			actualTests: if({ expectedTests > 0 }, { expectedTests }, { 1 });
			if { passed } then {
				tPassed: actualTests;
				tFailed: 0;
			} else {
				tPassed: 0;
				tFailed: actualTests;
			}
		}
		testsTotal: testsTotal + (actualTests - expectedTests);
		testsCompleted: testsCompleted + actualTests;
		testsPassed: testsPassed + tPassed;
		testsFailed: testsFailed + tFailed;

		if { suiteNameToSlot:has(key: name) } then {
			local CleoSlot is slot: suiteNameToSlot:get(key: name, default: CleoSlot());
			local String is rt: if({ passed }, { 'passed' }, { 'failed' });
			if { ui:state:directOutput } then {
				local Int is pct: if({ total > 0 }, { (completedCount * 100) / total }, { 100 });
				rt: "{{rt}} · {{pct}}% ({{completedCount}}/{{total}})";
			}
			local String is badge: if({ passed }, { '●' }, { '✘' });
			local CleoColor is c: if({ passed }, { CleoColor:ansi(code: 255) }, { CleoColor:ansi(code: 242) });
			slot:resolve(badge: badge, text: name, color: c, rightText: rt);
			ui:commitSlot(section: sSec, slot: slot);
			slot:remove();
		}

		if { !ui:state:directOutput } then {
			:syncProgress();
			ui:flush();
		}
	}

	Function is onMetrics(Int is cpuUs, Int is rssKb){
		totalCpuUs: totalCpuUs + cpuUs;
		if { rssKb > 0 } then {
			totalRssKb: totalRssKb + rssKb;
			metricSamples: metricSamples + 1;
			if { rssKb > peakRssKb } then { peakRssKb: rssKb; }
		}
	}

	Function of String is fmtSec(Int is ms){
		local Int is whole: ms / 1000;
		local Int is frac: (ms % 1000) / 10;
		local String is fStr: if({ frac < 10 }, { "0{{frac}}" }, { (frac as String) });
		return "{{whole}}.{{fStr}}s";
	}

	Function of String is fmtMb(Int is kb){
		local Int is mb10: (kb * 10) / 1024;
		local Int is whole: mb10 / 10;
		local Int is frac: mb10 % 10;
		return "{{whole}}.{{frac}} MB";
	}

	Function is showResults(Int is wallMs){
		local String is badge: if({ failedCount == 0 }, { '✔ ALL PASSED' }, { "✘ {{failedCount}} FAILED" });
		local CleoColor is c: if({ failedCount == 0 }, { CleoColor:ansi(code: 254) }, { CleoColor:ansi(code: 255) });
		rSec:addLine(
			text: "{{passedCount}} passed, {{failedCount}} failed  ({{completedCount}} suites, {{testsPassed}}/{{testsCompleted}} tests)",
			color: c,
			rightText: badge,
			bold: true
		);
		local Int is cpuMs: totalCpuUs / 1000;
		rSec:addLine(
			text: 'Wall time: ' . :fmtSec(ms: wallMs),
			color: CleoColor:ansi(code: 250),
			rightText: 'CPU time: ' . :fmtSec(ms: cpuMs)
		);
		local Int is avgKb: if({ metricSamples > 0 }, { totalRssKb / metricSamples }, { 0 });
		rSec:addLine(
			text: 'Memory avg: ' . :fmtMb(kb: avgKb),
			color: CleoColor:ansi(code: 250),
			rightText: 'Peak: ' . :fmtMb(kb: peakRssKb)
		);
	}
}

## The held registry: the compile queue, the ready-to-run queue, and the results.
## Held arrays and maps are mutex-protected — the worker pool reads queues and
## records results from every worker thread safely.
Class is SpecTestRegistry{
	replace [String] is namespace: ['specunit'];

	replace [[String]] is using: [
		['base', 'cli', 'cleo', Cleo],
		['base', 'cli', 'cleo', CleoSection],
		['base', 'cli', 'cleo', CleoSlot],
		['base', 'sys', Conditional],
		['base', 'sys', as Parallel()]
	];

	held Array of WorkItem is allItems: Array();
	held Array of WorkItem is queue: Array();
	held Array of ReadyRunItem is readyRuns: Array();
	held Array of SuiteResult is results: Array();
	held Map of SuiteResult is byName: Map:init();
	held Array of Int is nextIdxRef: Array([0]);
	held Array of Int is inFlightCompilesRef: Array([0]);
	held Array of SpecTestUi is uiHolder: Array();

	held Function is startWave(Array of WorkItem is waveItems){
		SpecTestRegistry:queue:clear();
		SpecTestRegistry:readyRuns:clear();
		SpecTestRegistry:nextIdxRef:set(index: 0, item: 0);
		SpecTestRegistry:inFlightCompilesRef:set(index: 0, item: 0);
		SpecTestRegistry:uiHolder:clear();
		waveItems:each(action: local Function(WorkItem is wi){
			SpecTestRegistry:queue:add(item: wi);
		});
	}

	held Function is setupUi(
		Cleo is ui,
		CleoSection is wSec,
		CleoSlot is wBarSlot,
		CleoSection is sSec,
		CleoSection is rSec,
		CleoSection is pSec,
		CleoSlot is pSlot,
		Int is total,
		Int is testsTotal,
		Int is threads,
		Map of CleoSlot is nameToSlot
	){
		local SpecTestUi is helper: (
			ui: ui,
			wSec: wSec,
			wBarSlot: wBarSlot,
			sSec: sSec,
			rSec: rSec,
			pSec: pSec,
			pSlot: pSlot,
			total: total,
			testsTotal: testsTotal,
			threads: threads,
			nameToSlot: nameToSlot
		);
		SpecTestRegistry:uiHolder:add(item: helper);
	}

	held Function is recordMetrics(Int is cpuUs, Int is rssKb){
		Parallel:syncWith(lock: 77, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:uiHolder:length() > 0; }, then: {
				local SpecTestUi is h: SpecTestRegistry:uiHolder:get(index: 0);
				h:onMetrics(cpuUs: cpuUs, rssKb: rssKb);
			});
		});
	}

	held Function is showResults(Int is wallMs){
		Parallel:syncWith(lock: 77, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:uiHolder:length() > 0; }, then: {
				local SpecTestUi is h: SpecTestRegistry:uiHolder:get(index: 0);
				h:showResults(wallMs: wallMs);
			});
		});
	}

	held Function of ReadyRunItem is nextReadyRun(){
		local ReadyRunItem is res: (item: WorkItem(itemPath: '', itemKind: '', itemExpect: []), idx: -1, binPath: '', compileCpuUs: 0, compileRssKb: 0);
		Parallel:syncWith(lock: 17, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:readyRuns:length() > 0; }, then: {
				res: SpecTestRegistry:readyRuns:removeAt(index: 0, default: res);
			});
		});
		return res;
	}

	held Function of Int is nextCompileIndex(){
		local Int is res: -1;
		Parallel:syncWith(lock: 17, action: {
			local Int is idx: SpecTestRegistry:nextIdxRef:get(index: 0, default: 0);
			local Int is tot: SpecTestRegistry:queue:length();
			local Conditional is cond: ();
			cond:if(check: { return idx < tot; }, then: {
				SpecTestRegistry:nextIdxRef:set(index: 0, item: idx + 1);
				local Int is inf: SpecTestRegistry:inFlightCompilesRef:get(index: 0, default: 0);
				SpecTestRegistry:inFlightCompilesRef:set(index: 0, item: inf + 1);
				res: idx;
			});
		});
		return res;
	}

	held Function is enqueueReadyRun(ReadyRunItem is rItem){
		Parallel:syncWith(lock: 17, action: {
			SpecTestRegistry:readyRuns:add(item: rItem);
			local Int is inf: SpecTestRegistry:inFlightCompilesRef:get(index: 0, default: 0);
			SpecTestRegistry:inFlightCompilesRef:set(index: 0, item: inf - 1);
		});
		Parallel:syncWith(lock: 77, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:uiHolder:length() > 0; }, then: {
				local SpecTestUi is h: SpecTestRegistry:uiHolder:get(index: 0);
				h:onCompiledReady(itemPath: rItem:item:path);
			});
		});
	}

	held Function is finishCompileOnly(){
		Parallel:syncWith(lock: 17, action: {
			local Int is inf: SpecTestRegistry:inFlightCompilesRef:get(index: 0, default: 0);
			SpecTestRegistry:inFlightCompilesRef:set(index: 0, item: inf - 1);
		});
	}

	held Function of Boolean is hasPendingWork(){
		local Boolean is pending: false;
		Parallel:syncWith(lock: 17, action: {
			local Int is idx: SpecTestRegistry:nextIdxRef:get(index: 0, default: 0);
			local Int is tot: SpecTestRegistry:queue:length();
			local Int is rdy: SpecTestRegistry:readyRuns:length();
			local Int is inf: SpecTestRegistry:inFlightCompilesRef:get(index: 0, default: 0);
			local Conditional is cond: ();
			cond:if(check: { return idx < tot || rdy > 0 || inf > 0; }, then: {
				pending: true;
			});
		});
		return pending;
	}

	held Function is markStarted(Int is threadIndex, String is itemPath){
		Parallel:syncWith(lock: 77, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:uiHolder:length() > 0; }, then: {
				local SpecTestUi is h: SpecTestRegistry:uiHolder:get(index: 0);
				h:onStarted(threadIndex: threadIndex, itemPath: itemPath);
			});
		});
	}

	held Function is markRunning(Int is threadIndex, String is itemPath){
		Parallel:syncWith(lock: 77, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:uiHolder:length() > 0; }, then: {
				local SpecTestUi is h: SpecTestRegistry:uiHolder:get(index: 0);
				h:onRunning(threadIndex: threadIndex, itemPath: itemPath);
			});
		});
	}

	held Function is markWorkerIdle(Int is threadIndex){
		Parallel:syncWith(lock: 77, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:uiHolder:length() > 0; }, then: {
				local SpecTestUi is h: SpecTestRegistry:uiHolder:get(index: 0);
				h:onWorkerIdle(threadIndex: threadIndex);
			});
		});
	}

	held Function is addResult(String is name, Boolean is passed, String is note, String is report, Int is expectedTests: 1, Int is tPassed: 0, Int is tFailed: 0){
		Parallel:syncWith(lock: 17, action: {
			local SuiteResult is r: (suiteName: name);
			r:passed: passed;
			r:note: note;
			r:report: report;
			SpecTestRegistry:results:add(item: r);
			SpecTestRegistry:byName:set(key: name, value: r);
		});
		Parallel:syncWith(lock: 77, action: {
			local Conditional is cond: ();
			cond:if(check: { return SpecTestRegistry:uiHolder:length() > 0; }, then: {
				local SpecTestUi is h: SpecTestRegistry:uiHolder:get(index: 0);
				h:onResult(name: name, passed: passed, note: note, expectedTests: expectedTests, tPassed: tPassed, tFailed: tFailed);
			});
		});
	}
}

Class is SpecUnit{
	replace [String] is namespace: ['specunit'];

	merge [[String]] is using: [
		# The plain form grants construction (the report's locals), the
		# as-form grants the bare call surface (the overloads pattern).
		['base', 'cli', Cli],
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, CleoTheme, CleoColor, CleoWidth, BorderStyle, TitlePlacement]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoWidth()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Parallel()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Uri()],
		['base', 'sys', as Time()],
		['base', 'core', SpecError],
		['base', 'sys', 'thread', [ThreadScope, Task]]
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

	local Function of String is scopeName(Int is level){
		if { level == 0 } then { return 'SURFACE'; }
		if { level == 1 } then { return 'STRUCTURE'; }
		if { level == 2 } then { return 'BEHAVIOR'; }
		if { level == 3 } then { return 'STRESS'; }
		return 'DEEP';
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
	## Returns empty string on Windows or POSIX hosts without either (e.g. vanilla macOS).
	Function of String is detectTimeoutTool(){
		if { Process:osName() == 'windows' } then {
			return '';
		}
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v timeout >/dev/null 2>&1'])) == 0 } then {
			return 'timeout';
		}
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v gtimeout >/dev/null 2>&1'])) == 0 } then {
			return 'gtimeout';
		}
		return '';
	}

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();

		timeoutTool: :detectTimeoutTool();
		local String is specBin: cli:getString(name: 'spec', default: 'bin/spec');
		if { specBin == '.' || specBin == '' } then {
			specBin: 'bin/spec';
		}
		local String is root: cli:getString(name: 'root', default: '.');
		local String is dirsRaw: cli:getString(name: 'tests');
		local String is srcDirsRaw: cli:getString(name: 'source-dirs');
		local Boolean is useLlvm: cli:getBool(name: 'llvm');
		local Boolean is prettyMode: cli:getBool(name: 'pretty');
		maxScopeLevel: :parseScopeArg(raw: cli:getString(name: 'scope', default: 'deep'));
		groupFilter: :normalizeGroupFilter(raw: cli:getString(name: 'group'));
		local String is srcDirFlags: :buildSourceDirFlags(raw: srcDirsRaw);
		if { useLlvm } then {
			srcDirFlags: ' --llvm' . srcDirFlags;
		}
		local Int is cores: Process:threadCount();
		local Int is threads: if(check: { cli:has(name: 'threads') }, then: {
			cli:getInt(name: 'threads', default: 1)
		}, else: {
			cores - 2
		});
		if { threads < 1 } then {
			threads: 1;
		}
		local Int is timeoutSec: cli:getInt(name: 'timeout', default: 120);
		if { timeoutSec < 5 } then {
			timeoutSec: 5;
		}
		local Int is compileTimeoutSec: cli:getInt(name: 'compile-timeout', default: 300);
		if { compileTimeoutSec < 10 } then {
			compileTimeoutSec: 10;
		}
		:enqueueDirs(dirsRaw: dirsRaw, root: root);
		local Int is grandTotal: SpecTestRegistry:allItems:length();
		if { grandTotal == 0 } then {
			line(color256(code: 203, text: 'specunit: no test suites found in: ' . dirsRaw));
			exit(status: 1);
		}
		local Int is level: 0;
		while { level <= maxScopeLevel } {
			local Array of WorkItem is waveItems: Array();
			SpecTestRegistry:allItems:each(action: local Function(WorkItem is wi){
				if { wi:scopeLevel == level } then {
					waveItems:add(item: wi);
				}
			});
			if { waveItems:length() > 0 } then {
				SpecTestRegistry:startWave(waveItems: waveItems);
				:sortQueueByPriority();
				local Int is total: SpecTestRegistry:queue:length();
				local Int is testsTotal: 0;
				SpecTestRegistry:queue:each(action: local Function(WorkItem is wi){
					testsTotal: testsTotal + wi:expectedTests;
				});
				local Int is waveThreads: if({ threads > total }, { total }, { threads });
				line(color256(code: 245, text: "── Scope: {{:scopeName(level: level)}} ({{total}} suites, {{testsTotal}} tests) ──"));
				local Cleo is ui: :createRunnerUi(
					prettyMode: prettyMode,
					threads: waveThreads,
					cores: cores,
					total: total,
					testsTotal: testsTotal,
					specBin: specBin
				);
				local Int is startMs: Time:monotonicMs();
				local <<SpecUnit>> is roRunner: :;
				ThreadScope:open(body: local Function(ThreadScope is scope){
					ui:start(scope: scope);

					local Array of Task is workers: Array();
					times waveThreads { (Int is ti)
						local Task is wt: scope:spawn(task: local Function(){
							roRunner:runWorkerLoop(
								threadIndex: ti,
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

					local Int is wallMs: Time:monotonicMs() - startMs;
					SpecTestRegistry:showResults(wallMs: wallMs);
					ui:finish();
				});
			}
			level: level + 1;
		}
		:report();
	}

	local Function of Cleo is createRunnerUi(
		Boolean is prettyMode,
		Int is threads,
		Int is cores,
		Int is total,
		Int is testsTotal,
		String is specBin
	){
		# Grayscale Cleo UI at 100% terminal width (direct line-by-line by default; interactive with --pretty)
		local CleoTheme is th: (
			titleColor: CleoColor:ansi(code: 255),
			titleBgColor: CleoColor:ansi(code: 236),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:THIN,
			borderColor: CleoColor:ansi(code: 240),
			dividerColor: CleoColor:ansi(code: 237)
		);
		local Cleo is ui: (
			title: ' specunit ',
			theme: th,
			width: CleoWidth:percent(pct: 100),
			directOutput: !prettyMode
		);
		local CleoSection is sSec: ui:addSection(
			title: ' Test Suites ',
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);
		sSec:groupResolvedFirst: true;
		local Map of CleoSlot is nameToSlot: Map();

		local CleoSection is wSec: ui:addSection(
			title: " Workers ({{threads}}/{{cores}} cores) ",
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);
		local CleoSlot is wBarSlot: ();
		if { prettyMode } then {
			wBarSlot: wSec:addLine(text: '', color: CleoColor:ansi(code: 252), rightText: "0/{{threads}} active");
		}

		local CleoSection is rSec: ui:addSection(
			title: ' Results ',
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);

		local CleoSection is pSec: ui:addSection(
			title: ' Suite Progress ',
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);
		local CleoSlot is pSlot: ();
		if { prettyMode } then {
			pSlot: pSec:addProgress(
				text: "0/{{total}} suites · 0/{{testsTotal}} tests ({{specBin}})",
				stage1Color: CleoColor:ansi(code: 252),
				stage2Color: CleoColor:ansi(code: 243),
				trackColor: CleoColor:ansi(code: 236),
				showTwoStagePercent: true
			);
		}

		SpecTestRegistry:setupUi(
			ui: ui, wSec: wSec, wBarSlot: wBarSlot, sSec: sSec, rSec: rSec, pSec: pSec,
			pSlot: pSlot, total: total, testsTotal: testsTotal, threads: threads, nameToSlot: nameToSlot
		);
		return ui;
	}

	local Function is runWorkerLoop(
		Int is threadIndex,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is timeoutSec,
		Int is compileTimeoutSec
	){
		local Boolean is keepGoing: true;
		while { keepGoing } {
			# Running takes precedence over compiling whenever a compiled test is ready.
			local ReadyRunItem is rItem: SpecTestRegistry:nextReadyRun();
			if { rItem:idx >= 0 } then {
				SpecTestRegistry:markRunning(threadIndex: threadIndex, itemPath: rItem:item:path);
				:executeReadyItem(rItem: rItem, specBin: specBin, root: root, timeoutSec: timeoutSec);
				SpecTestRegistry:markWorkerIdle(threadIndex: threadIndex);
			} else {
				local Int is idx: SpecTestRegistry:nextCompileIndex();
				if { idx >= 0 } then {
					local WorkItem is item: SpecTestRegistry:queue:get(index: idx);
					SpecTestRegistry:markStarted(threadIndex: threadIndex, itemPath: item:path);
					:compileItem(item: item, idx: idx, specBin: specBin, root: root, srcDirFlags: srcDirFlags, timeoutSec: compileTimeoutSec);
					SpecTestRegistry:markWorkerIdle(threadIndex: threadIndex);
				} else {
					if { SpecTestRegistry:hasPendingWork() } then {
						Process:sleep(milliseconds: 10);
					} else {
						keepGoing: false;
					}
				}
			}
		}
	}

	Function of String is buildSourceDirFlags(String is raw){
		local String is out: '';
		if { raw != '' } then {
			raw:split(delimiter: ','):each(action: local Function(String is seg){
				local String is sd: seg:trim();
				if { sd != '' } then {
					out: out . ' -s "' . sd . '"';
				}
			});
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' } then {
			local String is bundledUnit: exeDir . '/../utilities/specunit/src';
			if { !fileExists(path: bundledUnit) } then {
				bundledUnit: exeDir . '/../utilities/specunit';
			}
			if { fileExists(path: bundledUnit) } then {
				out: out . ' -s "' . bundledUnit . '"';
			}
			local String is bundledCompiler: exeDir . '/../compiler/src';
			if { fileExists(path: bundledCompiler) } then {
				out: out . ' -s "' . bundledCompiler . '"';
			}
			local String is bundledSpecObj: exeDir . '/../plugins/specobj/src';
			if { fileExists(path: bundledSpecObj) } then {
				out: out . ' -s "' . bundledSpecObj . '"';
			}
			local String is bundledStdlib: exeDir . '/../stdlib/src';
			if { fileExists(path: bundledStdlib) } then {
				out: out . ' -s "' . bundledStdlib . '"';
			}
			local String is bundledTooling: exeDir . '/../tooling/src';
			if { fileExists(path: bundledTooling) } then {
				out: out . ' -s "' . bundledTooling . '"';
			}
		}
		return out;
	}

	Function of String is resolveItemPath(String is root, String is relOrAbs){
		if { relOrAbs:startsWith(prefix: '/') || (relOrAbs:length() >= 2 && relOrAbs:substring(start: 1, end: 2) == ':') } then {
			return relOrAbs;
		}
		return root . '/' . relOrAbs;
	}

	## Enqueues every candidate under each comma/newline-separated
	## [dirsRaw] entry (relative to [root]), via a recursive walk.
	Function is enqueueDirs(String is dirsRaw, String is root){
		dirsRaw:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if(check: { segRaw:endsWith(suffix: "\r") }, then: { segRaw:substring(start: 0, end: segRaw:length() - 1); }, else: { segRaw; });
			seg:split(delimiter: ','):each(action: local Function(String is dirRaw){
				local String is dir: if(check: { dirRaw:endsWith(suffix: "\r") }, then: { dirRaw:substring(start: 0, end: dirRaw:length() - 1); }, else: { dirRaw; });
				if { dir != '' } then {
					local String is absDir: :resolveItemPath(root: root, relOrAbs: dir);
					if { !fileExists(path: absDir) } then {
						line(color256(code: 203, text: 'specunit: test directory not found: ' . dir));
						exit(status: 1);
					}
					:enqueueTree(absDir: absDir, relDir: dir . '/');
				}
			});
		});
	}

	## Walks [absDir] recursively (dot directories skipped). A directory
	## is any entry whose dirList is non-empty (spec_dir_list on a file
	## returns empty); a candidate file is a non-empty .spec file, whose
	## `#!` banner classifies it.
	Function is enqueueTree(String is absDir, String is relDir){
		Dir:dirList(path: absDir):each(action: local Function(String is name){
			if { name:startsWith(prefix: '.') } then {
				return;
			}
			local String is childAbs: absDir . '/' . name;
			local String is childRel: relDir . name;
			local Array of String is children: Dir:dirList(path: childAbs);
			if { children:length() > 0 } then {
				:enqueueTree(absDir: childAbs, relDir: childRel . '/');
			} else {
				if { name:endsWith(suffix: '.spec') && fileRead(path: childAbs, default: '') != '' } then {
					:enqueueFile(relPath: childRel);
				}
			}
		});
	}

	## Counts test methods declared in a suite source file (`Function is test...(`)
	## so the progress bar has a fine-grained test total before suites finish.
	Function of Int is estimateTestCount(String is content){
		local Int is count: 0;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is t: segRaw:trim();
			if { t:startsWith(prefix: 'Function is test') && t:contains(needle: '(') } then {
				count: count + 1;
			}
		});
		return if(check: { count > 0 }, then: { count; }, else: { 1; });
	}

	## Stable insertion sort of `SpecTestRegistry:queue` by `priorityPosition`
	## ascending (lower numbers such as -100 are queued first).
	Function is sortQueueByPriority(){
		local Int is n: SpecTestRegistry:queue:length();
		range 1 n { (Int is i)
			local WorkItem is keyItem: SpecTestRegistry:queue:get(index: i);
			local Int is keyPrio: keyItem:priorityPosition;
			local Int is j: i - 1;
			while { j >= 0 && SpecTestRegistry:queue:get(index: j):priorityPosition > keyPrio } {
				SpecTestRegistry:queue:set(index: j + 1, item: SpecTestRegistry:queue:get(index: j));
				j: j - 1;
			}
			SpecTestRegistry:queue:set(index: j + 1, item: keyItem);
		}
	}

	Function of Boolean is isSuiteClassSource(String is content){
		local Boolean is found: false;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			if { found } then { return; }
			local String is trimmed: segRaw:trim();
			if { trimmed:startsWith(prefix: 'Class of ') && trimmed:contains(needle: 'SpecUnitTest') } then {
				found: true;
			}
		});
		return found;
	}

	local Function of Int is parseScopeLit(String is raw){
		if { raw:contains(needle: 'TestScope:SURFACE') } then { return 0; }
		if { raw:contains(needle: 'TestScope:STRUCTURE') } then { return 1; }
		if { raw:contains(needle: 'TestScope:BEHAVIOR') } then { return 2; }
		if { raw:contains(needle: 'TestScope:STRESS') } then { return 3; }
		if { raw:contains(needle: 'TestScope:DEEP') } then { return 4; }
		return 2;
	}

	local Function of String is extractGroupJoined(String is exprText){
		local Int is tgPos: exprText:indexOf(search: 'testGroup:', default: -1);
		local String is afterColon: if({ tgPos >= 0 }, { exprText:substring(start: tgPos + 10, end: exprText:length()) }, { exprText });
		local Int is lb: afterColon:indexOf(search: '[', default: -1);
		local Int is rb: afterColon:indexOf(search: ']', default: -1);
		if { lb < 0 || rb <= lb } then { return ''; }
		local String is inside: afterColon:substring(start: lb + 1, end: rb);
		local Array of String is parts: Array();
		inside:split(delimiter: ','):each(action: local Function(String is raw){
			local String is t: raw:trim();
			if { t:length() >= 2 && ((t:startsWith(prefix: "'") && t:endsWith(suffix: "'")) || (t:startsWith(prefix: '"') && t:endsWith(suffix: '"'))) } then {
				parts:add(item: t:substring(start: 1, end: t:length() - 1));
			}
		});
		return parts:join(separator: ':');
	}

	local Function of Boolean is suiteMatchesGroup(String is grpJoined){
		if { groupFilter == '' } then { return true; }
		local Array of String is wantList: groupFilter:split(delimiter: ',');
		local Boolean is ok: false;
		wantList:each(action: local Function(String is pat){
			if { !ok && pat != '' && (grpJoined == pat || grpJoined:startsWith(prefix: pat . ':')) } then {
				ok: true;
			}
		});
		return ok;
	}

	local Function of Int is matchingMinScope(String is content){
		local Int is minScope: 99;
		local Boolean is inSuite: false;
		local Int is curScope: 2;
		local String is curGroup: '';
		local String is pendingGroup: '';
		local Boolean is collectingGroup: false;
		local Array of String is lines: content:split(delimiter: "\n");
		lines:each(action: local Function(String is segRaw){
			local String is t: segRaw:trim();
			if { segRaw:startsWith(prefix: 'Class of ') && segRaw:contains(needle: 'SpecUnitTest') } then {
				if { inSuite && curScope <= maxScopeLevel && :suiteMatchesGroup(grpJoined: curGroup) && curScope < minScope } then {
					minScope: curScope;
				}
				inSuite: true;
				curScope: 2;
				curGroup: '';
				collectingGroup: false;
			} else {
				if { inSuite } then {
					if { collectingGroup } then {
						pendingGroup: pendingGroup . ' ' . t;
						if { t:contains(needle: ']') } then {
							curGroup: :extractGroupJoined(exprText: pendingGroup);
							collectingGroup: false;
						}
					} else {
						if { t:contains(needle: 'is testGroup:') } then {
							if { t:contains(needle: ']') } then {
								curGroup: :extractGroupJoined(exprText: t);
							} else {
								pendingGroup: t;
								collectingGroup: true;
							}
						} else {
							if { t:contains(needle: 'is testScope:') } then {
								curScope: :parseScopeLit(raw: t);
							}
						}
					}
				}
			}
		});
		if { inSuite && curScope <= maxScopeLevel && :suiteMatchesGroup(grpJoined: curGroup) && curScope < minScope } then {
			minScope: curScope;
		}
		return minScope;
	}

	## Classifies one candidate: every suite MUST extend the SpecUnitTest
	## base class and produce a SpecUnit report table. Candidates that do not
	## extend the base test class are not runnable as suites.
	Function is enqueueFile(String is relPath){
		local String is content: fileRead(path: relPath, default: '');
		if { content == '' || !:isSuiteClassSource(content: content) } then {
			return;
		}
		local Int is minScope: :matchingMinScope(content: content);
		if { minScope > maxScopeLevel } then {
			return;
		}
		local Int is prio: 0;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if(check: { segRaw:endsWith(suffix: "\r") }, then: { segRaw:substring(start: 0, end: segRaw:length() - 1); }, else: { segRaw; });
			if { seg:startsWith(prefix: '#! priorityPosition: ') } then {
				prio: seg:substring(start: 21, end: seg:length()):trim():parseInt(default: 0);
			}
		});
		local Int is estTests: :estimateTestCount(content: content);
		SpecTestRegistry:allItems:add(item: WorkItem(
			itemPath: relPath,
			itemKind: 'suite',
			itemExpect: [],
			source: '',
			expectedTests: estTests,
			priorityPosition: prio,
			scopeLevel: minScope
		));
	}

	## Splits a `#! specunit: negative-suite` file on `#! case: <name>` headers
	## into independent parallel `negative-case` work items.
	Function is enqueueNegativeSuite(String is relPath, String is content, Int is prio: 0){
		local String is curCase: '';
		local [String] is curExpect: [];
		local String is curSrc: '';
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if(check: { segRaw:endsWith(suffix: "\r") }, then: { segRaw:substring(start: 0, end: segRaw:length() - 1); }, else: { segRaw; });
			if { seg:startsWith(prefix: '#! case: ') } then {
				if { curCase != '' } then {
					SpecTestRegistry:queue:add(item: WorkItem(
						itemPath: "{{relPath}}#{{curCase}}",
						itemKind: 'negative-case',
						itemExpect: curExpect,
						source: curSrc,
						expectedTests: 1,
						priorityPosition: prio
					));
				}
				curCase: seg:substring(start: 9, end: seg:length()):trim();
				curExpect: [];
				curSrc: '';
			} else {
				if { curCase != '' } then {
					if { seg:startsWith(prefix: '#! expect: ') } then {
						curExpect:push(item: seg:substring(start: 11, end: seg:length()));
					} else {
						curSrc: curSrc . seg . "\n";
					}
				}
			}
		});
		if { curCase != '' } then {
			SpecTestRegistry:queue:add(item: WorkItem(
				itemPath: "{{relPath}}#{{curCase}}",
				itemKind: 'negative-case',
				itemExpect: curExpect,
				source: curSrc,
				expectedTests: 1,
				priorityPosition: prio
			));
		}
	}

	## Wraps a shell command with `<timeoutTool> --kill-after=5 <timeoutSec>s`
	## when GNU `timeout` or `gtimeout` is available so hung compiles or hung
	## test binaries are cleanly terminated.
	Function of String is withTimeout(String is cmd, Int is timeoutSec){
		if { timeoutTool == '' } then {
			return cmd;
		}
		return "{{timeoutTool}} --kill-after=5 {{timeoutSec}}s {{cmd}}";
	}

	## Parses `[PASS]` and `[FAIL]` counts from SpecUnit suite output.
	Function of [Int] is countReportTests(String is out){
		local Int is p: 0;
		local Int is f: 0;
		out:split(delimiter: "\n"):each(action: local Function(String is ln){
			if { ln:startsWith(prefix: '[PASS] ') } then {
				p: p + 1;
			} else {
				if { ln:startsWith(prefix: '[FAIL] ') } then {
					f: f + 1;
				}
			}
		});
		return [p, f];
	}

	## Compiles one work item. Negative items finish right here; runnable
	## items (`suite`, `run-fail`) enqueue their compiled binary onto
	## `SpecTestRegistry:readyRuns` so any free worker runs it with priority.
	Function is compileItem(WorkItem is item, Int is idx, String is specBin, String is root, String is srcDirFlags, Int is timeoutSec){
		if { item:kind == 'negative' || item:kind == 'negative-case' } then {
			:runNegative(item: item, idx: idx, specBin: specBin, root: root, srcDirFlags: srcDirFlags, timeoutSec: timeoutSec);
			SpecTestRegistry:finishCompileOnly();
			return;
		}
		local String is src: :resolveItemPath(root: root, relOrAbs: item:path);
		local String is exeSuffix: if(check: { Process:osName() == 'windows' }, then: { '.exe' }, else: { '.bin' });
		local String is bin: :workPath(suffix: exeSuffix, idx: idx, stem: :fileStem(path: item:path));
		local String is compileOut: bin . '.compile';
		local String is compileCmd: :withTimeout(cmd: '"' . specBin . '" --quiet --threads 1' . srcDirFlags . ' -i "' . src . '" -o "' . bin . '"', timeoutSec: timeoutSec);
		local Array of String is cArgs: Array(['-c', 'cd "' . root . '" && ' . compileCmd . ' > "' . compileOut . '" 2>&1']);
		local Map of String is cRes: Process:measure(command: 'sh', args: cArgs);
		local Int is cStatus: cRes:getInt(key: 'exit', default: -1);
		local Int is cCpu: cRes:getInt(key: 'cpu_us', default: 0);
		local Int is cRss: cRes:getInt(key: 'rss_kb', default: 0);
		if { cStatus != 0 } then {
			SpecTestRegistry:recordMetrics(cpuUs: cCpu, rssKb: cRss);
			local String is diag: fileRead(path: compileOut, default: '');
			local String is note: if(
				check: { cStatus == 124 || cStatus == 137 },
				then: { "compilation timed out after {{timeoutSec}}s (killed)"; },
				else: { "compilation failed: {{:firstLine(text: diag)}}"; }
			);
			SpecTestRegistry:addResult(
				name: item:path,
				passed: false,
				note: note,
				report: diag,
				expectedTests: item:expectedTests,
				tPassed: 0,
				tFailed: item:expectedTests
			);
			:safeRemove(path: compileOut);
			if { File:fileExists(path: bin) } then {
				:safeRemove(path: bin);
			}
			SpecTestRegistry:finishCompileOnly();
			return;
		}
		:safeRemove(path: compileOut);
		SpecTestRegistry:enqueueReadyRun(rItem: ReadyRunItem(item: item, idx: idx, binPath: bin, compileCpuUs: cCpu, compileRssKb: cRss));
	}

	## Executes a previously compiled `suite` or `run-fail` binary under timeout,
	## records metrics + test counts, and deletes the compiled binary.
	Function is executeReadyItem(ReadyRunItem is rItem, String is specBin, String is root, Int is timeoutSec){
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
		local Int is maxRss: if(check: { rRss > rItem:compileRssKb }, then: { rRss; }, else: { rItem:compileRssKb; });
		SpecTestRegistry:recordMetrics(cpuUs: totalCpu, rssKb: maxRss);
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
			tPassed: if(check: { passed }, then: { 1; }, else: { 0; });
			tFailed: if(check: { passed }, then: { 0; }, else: { 1; });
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
				if { !passed && note == '' } then {
					note: "exit {{rStatus}} — {{:firstLine(text: out)}}";
				}
			}
		}
		SpecTestRegistry:addResult(name: item:path, passed: passed, note: note, report: out, expectedTests: item:expectedTests, tPassed: tPassed, tFailed: tFailed);
		:safeRemove(path: bin);
		:safeRemove(path: runOut);
	}

	## Compile-must-fail: the produced diagnostics must contain every
	## `#! expect:` string from the file's or case's banner.
	Function is runNegative(WorkItem is item, Int is idx, String is specBin, String is root, String is srcDirFlags, Int is timeoutSec){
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
		SpecTestRegistry:recordMetrics(cpuUs: cRes:getInt(key: 'cpu_us', default: 0), rssKb: cRes:getInt(key: 'rss_kb', default: 0));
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
		local Int is tp: if(check: { passed }, then: { 1; }, else: { 0; });
		local Int is tf: if(check: { passed }, then: { 0; }, else: { 1; });
		SpecTestRegistry:addResult(name: item:path, passed: passed, note: note, report: cText, expectedTests: 1, tPassed: tp, tFailed: tf);
		:safeRemove(path: compileOut);
		if { tempSrc } then {
			:safeRemove(path: src);
		}
	}

	## Removes a temporary test artifact, ignoring transient Windows file-lock errors.
	Function is safeRemove(String is path){
		if { path == '' || !File:fileExists(path: path) } then {
			return;
		}
		fileRemove(path: path);
	}

	## The flat work path for one item's artifacts: pid + queue
	## index + stem keeps concurrent compiles collision-free.
	Function of String is workPath(String is suffix, Int is idx, String is stem){
		return "{{Uri:systemTempDir()}}/specrun_{{Process:getPid()}}_{{idx}}_{{stem}}{{suffix}}";
	}

	## The report: failed items' evidence printed (if any), then the CI exit.
	Function is report(){
		local Int is passed: 0;
		local Int is failed: 0;
		SpecTestRegistry:results:each(action: local Function(SuiteResult is r){
			if { r:passed } then {
				passed: passed + 1;
			} else {
				failed: failed + 1;
			}
		});
		if { failed > 0 } then {
			line('');
			line(bold() . color256(code: 203, text: '== Failures =='));
			SpecTestRegistry:results:each(action: local Function(SuiteResult is r){
				if { !r:passed } then {
					line(color256(code: 203, text: "[FAIL] {{r:name}}  {{r:note}}"));
					if { r:report != '' } then {
						line(color256(code: 203, text: r:report));
					}
				}
			});
		}
		local Int is exitCode: if(check: { failed > 0 }, then: { 1 }, else: { 0 });
		exit(status: exitCode);
	}

	## Whether [text] contains every expected message.
	Function of Boolean is allPresent(String is text, [String] is expect){
		local Boolean is all: true;
		each expect { (String is msg)
			if { !text:contains(needle: msg) } then {
				all: false;
			}
		}
		return all;
	}

	## The first line of [text] — the compile/run diagnostic headline.
	Function of String is firstLine(String is text){
		if { text == '' } then {
			return '';
		}
		local Int is nl: text:indexOf(search: "\n", default: text:length());
		return text:substring(start: 0, end: nl);
	}

	## The file's basename without the .spec extension.
	Function of String is fileStem(String is path){
		local Array of String is segs: path:split(delimiter: '/');
		local String is base: segs:get(index: segs:length() - 1);
		local Array of String is parts: base:split(delimiter: '.');
		return parts:get(index: 0);
	}
}
