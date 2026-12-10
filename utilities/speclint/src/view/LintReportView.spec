#! Package speclint:view
#! Cleo terminal renderer for SpecLint file findings, directory reports, and summaries.

Class is LintReportView{
	replace [String] is namespace: ['speclint', 'view'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [Cleo, CleoColor, CleoSection, CleoSlot, TitlePlacement]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'tooling', 'lint', [LintFileResult, LintIssue, LintReport]]
	];

	## Renders a [LintReport] (single-file when [strict] is `true`, or multi-file/directory).
	Function is renderReport(LintReport is report, Boolean is strict){
		local Cleo is ui: Cleo:toolUi(title: ' speclint ');
		local Int is total: report:fileResults:length();
		times total { (Int is idx)
			:renderFileResult(res: report:fileResults:get(index: idx), strict: strict, ui: ui);
		}
		local CleoSection is sumSec: ui:addToolSection(title: ' Lint Summary ');
		:populateSummary(sumSec: sumSec, report: report);
		if { !strict && total > 1 } then {
			local CleoSection is pSec: ui:addToolSection(title: ' Progress ');
			local String is countLabel: "{{total}}/{{total}} files";
			local CleoSlot is pSlot: pSec:addProgress(
				text: countLabel,
				stage1Color: CleoColor:ansi(code: 255),
				stage2Color: CleoColor:ansi(code: 243),
				trackColor: CleoColor:ansi(code: 236),
				showTwoStagePercent: true
			);
			pSlot:updateProgress(text: countLabel, stage1: 1.0, stage2: 1.0);
		}
		ui:render();
	}

	local Function is populateSummary(CleoSection is sumSec, LintReport is report){
		local String is tail: if({ report:broken > 0 }, { " · {{report:broken}} syntax-broken" }, { '' });
		local Boolean is clean: (report:warnings + report:broken) == 0;
		local String is summaryText: "{{report:files}} file(s) linted · {{report:warnings}} warning(s) · {{report:notices}} notice(s){{tail}}";
		local String is badge: if({ clean }, { '✔ CLEAN' }, { '✖ ISSUES FOUND' });
		local CleoColor is badgeColor: if({ clean }, { CleoColor:ansi(code: 252) }, { CleoColor:ansi(code: 203) });
		sumSec:addLine(text: summaryText, color: badgeColor, rightText: badge);
		local Int is memMb: Process:peakMemoryKb() / 1024;
		sumSec:addLine(text: "Elapsed: {{report:elapsedMs}}ms", color: CleoColor:ansi(code: 245), rightText: "Peak memory: {{memMb}} MB");
	}

	local Function is renderFileResult(LintFileResult is res, Boolean is strict, Cleo is ui){
		if { res:broken } then {
			Stderr:line('Errors encountered during linting:');
			times res:syntaxErrors:length() { (Int is sei)
				Stderr:line(res:syntaxErrors:get(index: sei));
			}
			return;
		}
		local Array of LintIssue is issues: res:issues;
		if { strict || issues:length() > 0 } then {
			local CleoSection is fSec: ui:addSection(
				title: " {{res:path}} ",
				titleColor: CleoColor:ansi(code: 254),
				titleBgColor: CleoColor:ansi(code: 237),
				titlePlacement: TitlePlacement:HEADER_ROW,
				fgColor: CleoColor:ansi(code: 250)
			);
			if { issues:length() == 0 } then {
				fSec:addLine(text: "{{Ansi:color256(code: 114, text: '●')}} All standard checks passed.", color: CleoColor:ansi(code: 255), rightText: '✔ CLEAN');
			} else {
				times issues:length() { (Int is ii)
					local LintIssue is issue: issues:get(index: ii);
					local String is dot: if({ issue:isWarning }, { Ansi:color256(code: 203, text: '●') }, { Ansi:color256(code: 220, text: '●') });
					local String is loc: if({ issue:line > 0 }, { "line {{issue:line}}" }, { '' });
					fSec:addLine(text: "{{dot}} {{issue:message}}", color: CleoColor:ansi(code: 255), rightText: loc);
				}
			}
		}
	}
}
