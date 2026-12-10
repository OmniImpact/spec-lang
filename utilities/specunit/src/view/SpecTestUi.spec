#! Package specunit:view
#! Cleo terminal UI presenter for a single SpecUnit scope wave.

Class is SpecTestUi{
	replace [String] is namespace: ['specunit', 'view'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [BorderStyle, Cleo, CleoColor, CleoSection, CleoSlot, CleoTheme, CleoWidth, ThrobberEffect, ThrobberShape, TitlePlacement]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoWidth()],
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
	Map of CleoSlot is suiteNameToSlot: Map();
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

	## Initializes a configured [SpecTestUi] Cleo presentation shell for one scope wave.
	replace Function is init(
		Boolean is prettyMode,
		Int is threads,
		Int is cores,
		Int is total,
		Int is testsTotal,
		String is specBin
	){
		local CleoTheme is th: (
			titleColor: CleoColor:ansi(code: 255),
			titleBgColor: CleoColor:ansi(code: 236),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:THIN,
			borderColor: CleoColor:ansi(code: 240),
			dividerColor: CleoColor:ansi(code: 237)
		);
		ui: Cleo(
			title: ' specunit ',
			theme: th,
			width: CleoWidth:percent(pct: 100),
			directOutput: !prettyMode
		);
		sSec: ui:addSection(
			title: ' Test Suites ',
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);
		sSec:groupResolvedFirst: true;

		wSec: ui:addSection(
			title: " Workers ({{threads}}/{{cores}} cores) ",
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);
		wBarSlot: CleoSlot();
		if { prettyMode } then {
			wBarSlot: wSec:addLine(text: '', color: CleoColor:ansi(code: 252), rightText: "0/{{threads}} active");
		}

		rSec: ui:addSection(
			title: ' Results ',
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);

		pSec: ui:addSection(
			title: ' Suite Progress ',
			titleColor: CleoColor:ansi(code: 254),
			titleBgColor: CleoColor:ansi(code: 237),
			titlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);
		pSlot: CleoSlot();
		if { prettyMode } then {
			pSlot: pSec:addProgress(
				text: "0/{{total}} suites · 0/{{testsTotal}} tests ({{specBin}})",
				stage1Color: CleoColor:ansi(code: 252),
				stage2Color: CleoColor:ansi(code: 243),
				trackColor: CleoColor:ansi(code: 236),
				showTwoStagePercent: true
			);
		}
		:total: total;
		:testsTotal: testsTotal;
		suiteNameToSlot: Map();
		workerActive: [];
		times threads { (Int is _i)
			workerActive:push(item: 0);
		}
		:renderWorkersBar();
	}

	## Renders the active worker status boxes in `--pretty` mode.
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
		wBarSlot:update(text: boxes, rightText: "{{activeCount}}/{{n}} active");
	}

	## Syncs the two-stage progress bar (started vs completed).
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

	## Records that [itemPath] began compiling on [threadIndex].
	Function is onStarted(Int is threadIndex, String is itemPath){
		if { suiteNameToSlot:has(key: itemPath) } then { return; }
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

	## Updates [itemPath]'s slot to `queued` once compilation finishes.
	Function is onCompiledReady(String is itemPath){
		if { ui:state:directOutput } then { return; }
		if { suiteNameToSlot:has(key: itemPath) } then {
			local CleoSlot is slot: suiteNameToSlot:get(key: itemPath, default: CleoSlot());
			slot:update(text: itemPath, rightText: 'queued');
			ui:flush();
		}
	}

	## Marks [itemPath] as actively executing on [threadIndex].
	Function is onRunning(Int is threadIndex, String is itemPath){
		if { !suiteNameToSlot:has(key: itemPath) } then {
			:onStarted(threadIndex: threadIndex, itemPath: itemPath);
		}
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

	## Marks [threadIndex] idle in the workers bar.
	Function is onWorkerIdle(Int is threadIndex){
		if { ui:state:directOutput } then { return; }
		if { threadIndex >= 0 && threadIndex < workerActive:length() } then {
			workerActive:set(index: threadIndex, item: 0);
		}
		:renderWorkersBar();
	}

	## Resolves [name]'s slot with pass/fail status and updates test counts.
	Function is onResult(String is name, Boolean is passed, String is _note, Int is expectedTests, Int is tPassed, Int is tFailed){
		if { !suiteNameToSlot:has(key: name) } then {
			:onStarted(threadIndex: -1, itemPath: name);
		}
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

	## Accumulates CPU time and peak/average RSS memory samples.
	Function is onMetrics(Int is cpuUs, Int is rssKb){
		totalCpuUs: totalCpuUs + cpuUs;
		if { rssKb > 0 } then {
			totalRssKb: totalRssKb + rssKb;
			metricSamples: metricSamples + 1;
			if { rssKb > peakRssKb } then { peakRssKb: rssKb; }
		}
	}

	## Formats milliseconds [ms] as `S.CCs`.
	Function of String is fmtSec(Int is ms){
		local Int is whole: ms / 1000;
		local Int is frac: (ms % 1000) / 10;
		local String is fStr: if({ frac < 10 }, { "0{{frac}}" }, { (frac as String) });
		return "{{whole}}.{{fStr}}s";
	}

	## Formats kilobytes [kb] as `M.T MB`.
	Function of String is fmtMb(Int is kb){
		local Int is mb10: (kb * 10) / 1024;
		local Int is whole: mb10 / 10;
		local Int is frac: mb10 % 10;
		return "{{whole}}.{{frac}} MB";
	}

	## Appends the final scope summary lines (pass/fail, wall/CPU time, memory).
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
