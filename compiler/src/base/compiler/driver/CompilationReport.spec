#! Package base:compiler:driver
#! The friendly compilation output: stage progress and the final summary.
##
## The Driver gathers measurements and hands them here; all user-facing
## formatting lives in this class so the report's shape changes in one
## place (including the Phase-G7 json emitter later).

Class is CompilationReport{
	replace [String] is namespace: ['base', 'compiler', 'driver'];

	merge [[String]] is using: [
		['base', 'cleolegacy', [Cleo, CleoSection, CleoColor]],
		['base', 'cleolegacy', as CleoColor()],
		['base', 'sys', as Output()]
	];

	## True when stage lines and the summary are suppressed.
	local Boolean is quiet: false;
	local Cleo is ui: Cleo:toolUi(title: ' spec ', directOutput: true);
	local CleoSection is stageSec: ();
	local Boolean is uiStarted: false;

	replace Function is init(Boolean is quiet){
		:quiet: quiet;
		ui: Cleo:toolUi(title: ' spec ', directOutput: true);
		uiStarted: false;
	}

	local Function is ensureStarted(){
		if { !uiStarted } then {
			uiStarted: true;
			stageSec: ui:addToolSection(title: ' Stages ');
			ui:startDirect();
		}
	}

	## One stage-progress line, e.g. `[1/6] loading packages · 6 files`.
	Function is stage(Int is n, Int is total, String is label){
		if { quiet } then { return; }
		ensureStarted();
		local Int is pct: if({ total > 0 }, { (n * 100) / total }, { 100 });
		stageSec:addLine(
			text: "[{{n}}/{{total}}] {{label}}",
			color: CleoColor:ansi(code: 250),
			rightText: "{{pct}}%"
		);
	}

	## Indented sub-step line under the current stage for fine-grained feedback.
	Function is substep(String is label, String is detail: ''){
		if { quiet } then { return; }
		ensureStarted();
		stageSec:addLine(
			text: "  └─ {{label}}",
			color: CleoColor:ansi(code: 244),
			rightText: detail
		);
	}

	## One-line progress note inside a stage (no numbering).
	Function is note(String is label){
		if { quiet } then { return; }
		ensureStarted();
		stageSec:addLine(text: label, color: CleoColor:ansi(code: 245));
	}

	## Prints the end-of-run summary: paths, counts, time breakdown.
	Function is summary(
		String is inputPath,
		String is outputPath,
		Int is classCount,
		Int is methodCount,
		Int is specLines,
		Int is cLines,
		Int is totalMs,
		Int is loadMs,
		Int is checkMs,
		Int is genMs,
		Int is ccMs,
		Int is peakKb,
		Int is avgMemKb,
		Int is avgCpuPct,
		Int is peakCpuPct,
		Int is binKb
	){
		if { quiet } then { return; }
		ensureStarted();
		local CleoSection is bSec: ui:addToolSection(title: ' Build ');
		bSec:addLine(
			text: "{{inputPath}} -> {{outputPath}}",
			color: CleoColor:ansi(code: 252),
			rightText: '✔ COMPILED'
		);
		bSec:addLine(
			text: "{{classCount}} classes · {{methodCount}} methods · {{specLines}} lines of spec -> {{cLines}} lines of LLVM IR",
			color: CleoColor:ansi(code: 250)
		);
		local CleoSection is mSec: ui:addToolSection(title: ' Metrics ');
		local String is ccPart: if({ ccMs >= 0 }, { " · cc {{ccMs}}" }, { '' });
		local String is times: "time {{totalMs}}ms  (load {{loadMs}} · check {{checkMs}} · gen {{genMs}}{{ccPart}})";
		local Int is avgMb: avgMemKb / 1024;
		local Int is peakMb: peakKb / 1024;
		local String is binPart: if({ binKb >= 0 }, { " · binary {{binKb / 1024}} KB" }, { '' });
		local String is memLine: "memory {{avgMb}} MB avg · {{peakMb}} MB peak{{binPart}}";
		local String is cpuLine: "cpu {{avgCpuPct}}% avg · {{peakCpuPct}}% peak";
		mSec:addLine(text: times, color: CleoColor:ansi(code: 250));
		mSec:addLine(text: memLine, color: CleoColor:ansi(code: 250), rightText: cpuLine);
		ui:finish();
	}
}
