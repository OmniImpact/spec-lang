#! Package base:compiler:driver
#! The friendly compilation output: stage progress and the final summary.
##
## The Driver gathers measurements and hands them here; all user-facing
## formatting lives in this class with zero dependency on `base:cli:cleo`.

Class is CompilationReport{
	replace [String] is namespace: ['base', 'compiler', 'driver'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()]
	];

	## True when stage lines and the summary are suppressed.
	local Boolean is quiet: false;
	local Boolean is headerPrinted: false;
	local Int is frameW: 78;

	replace Function is init(Boolean is quiet){
		:quiet: quiet;
	}

	local Function of String is repeatCh(String is ch, Int is count){
		if { count <= 0 } then { return ''; }
		local Array of String is parts: Array();
		repeat count {
			parts:add(item: ch);
		}
		return parts:join(separator: '');
	}

	local Function of String is ruleLine(String is leftCap, String is rightCap, String is title, Int is fgCode, Int is bgCode, Int is borderCode){
		local Int is innerW: frameW - 4;
		local String is bc: Ansi:fg256(code: borderCode);
		local String is rst: Ansi:reset();
		if { title == '' } then {
			return bc . leftCap . repeatCh(ch: '─', count: innerW + 2) . rightCap . rst;
		}
		local Int is tw: title:length();
		local Int is rem: (innerW + 2) - 1 - tw;
		if { rem < 0 } then { rem: 0; }
		local String is styled: Ansi:bg256(code: bgCode) . Ansi:fg256(code: fgCode) . Ansi:bold() . title . rst;
		return bc . leftCap . '─' . rst . styled . bc . repeatCh(ch: '─', count: rem) . rightCap . rst;
	}

	local Function is emitBoxLine(String is text, Int is fgCode, String is rightText: ''){
		local Int is innerW: frameW - 4;
		local String is bc: Ansi:fg256(code: 240);
		local String is rst: Ansi:reset();
		local String is content: text;
		if { rightText != '' } then {
			local Int is gap: innerW - text:length() - rightText:length();
			if { gap >= 1 } then {
				content: text . repeatCh(ch: ' ', count: gap) . rightText;
			} else {
				content: text . ' ' . rightText;
			}
		}
		local Int is pad: innerW - content:length();
		if { pad > 0 } then {
			content: content . repeatCh(ch: ' ', count: pad);
		}
		Output:line(text: bc . '│' . rst . ' ' . Ansi:fg256(code: fgCode) . content . rst . ' ' . bc . '│' . rst);
	}

	local Function is emitSectionHeader(String is title){
		if { !headerPrinted } then {
			headerPrinted: true;
			local Int is tw: Ansi:terminalWidth();
			frameW: if({ tw >= 40 }, { tw }, { 78 });
			Output:line(text: ruleLine(leftCap: '╭', rightCap: '╮', title: ' spec ', fgCode: 255, bgCode: 236, borderCode: 240));
			return;
		}
		Output:line(text: ruleLine(leftCap: '├', rightCap: '┤', title: title, fgCode: 254, bgCode: 237, borderCode: 237));
	}

	local Function is ensureStarted(){
		if { !headerPrinted } then {
			emitSectionHeader(title: ' Stages ');
		}
	}

	## One stage-progress line, e.g. `[1/6] loading packages · 6 files`.
	Function is stage(Int is n, Int is total, String is label){
		if { quiet } then { return; }
		ensureStarted();
		local Int is pct: if({ total > 0 }, { (n * 100) / total }, { 100 });
		emitBoxLine(text: "[{{n}}/{{total}}] {{label}}", fgCode: 250, rightText: "{{pct}}%");
	}

	## Indented sub-step line under the current stage for fine-grained feedback.
	Function is substep(String is label, String is detail: ''){
		if { quiet } then { return; }
		ensureStarted();
		emitBoxLine(text: "  └─ {{label}}", fgCode: 244, rightText: detail);
	}

	## One-line progress note inside a stage (no numbering).
	Function is note(String is label){
		if { quiet } then { return; }
		ensureStarted();
		emitBoxLine(text: label, fgCode: 245);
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
		emitSectionHeader(title: ' Build ');
		emitBoxLine(text: "{{inputPath}} -> {{outputPath}}", fgCode: 252, rightText: '✔ COMPILED');
		emitBoxLine(text: "{{classCount}} classes · {{methodCount}} methods · {{specLines}} lines of spec -> {{cLines}} lines of LLVM IR", fgCode: 250);
		emitSectionHeader(title: ' Metrics ');
		local String is ccPart: if({ ccMs >= 0 }, { " · cc {{ccMs}}" }, { '' });
		local String is times: "time {{totalMs}}ms  (load {{loadMs}} · check {{checkMs}} · gen {{genMs}}{{ccPart}})";
		local Int is avgMb: avgMemKb / 1024;
		local Int is peakMb: peakKb / 1024;
		local String is binPart: if({ binKb >= 0 }, { " · binary {{binKb / 1024}} KB" }, { '' });
		local String is memLine: "memory {{avgMb}} MB avg · {{peakMb}} MB peak{{binPart}}";
		local String is cpuLine: "cpu {{avgCpuPct}}% avg · {{peakCpuPct}}% peak";
		emitBoxLine(text: times, fgCode: 250);
		emitBoxLine(text: memLine, fgCode: 250, rightText: cpuLine);
		Output:line(text: ruleLine(leftCap: '╰', rightCap: '╯', title: '', fgCode: 240, bgCode: 240, borderCode: 240));
	}
}
