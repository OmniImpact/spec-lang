#! Package speclint
#! The speclint entry program — the Spec code-standards linter, split out
#! of the compiler (the specunit treatment). The binary imports the
#! compiler's front-end by namespace (lexer, parser, ast) plus the
#! speclint rules, so linting is in-process: no compiler subprocess, no
#! diagnostic scraping. Editing anything in utilities/speclint/ rebuilds
#! only this binary — the bootstrap seed never reconverges for a lint
#! change. See KNOWLEDGE-SPECDEV.md §4b.
#!
#! CLI:
#!   speclint -i <file.spec>          lint one file (the old `spec --lint`)
#!   speclint -t <dir> [-t <dir>...]  lint every .spec under the trees
#!                                    (recursive, dot entries skipped;
#!                                    syntax-broken files are tallied and
#!                                    the walk continues)
#!   speclint -a -i <file.spec>       the Phase 0.5 instance-model audit
#!                                    (full loader; informational, always 0)
#! -i takes precedence over -t when both are given.
#!
#! Exit contract: 0 clean; 1 findings or lex/parse errors; 2 usage.

Class is SpecLint{
	replace [String] is namespace: ['speclint'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'loader', Loader],
		['base', 'struct', Array],
		['base', 'tooling', 'lint', [Linter, LintIssue, LintFileResult, LintReport, LintRunner]],
		['base', 'cli', Cli],
		['base', 'cleo', [Cleo, CleoSection, CleoColor, TitlePlacement]],
		['base', 'cleo', as CleoColor()],
		['base', 'sys', as Output()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Time()]
	];

	replace Function is init(Map of String to String is args){
		local Cli is cli: Cli():parseOrExit();

		local Int is startMs: Time:monotonicMs();
		local String is inputPath: cli:getString(name: 'input');
		local String is dirsRaw: cli:getString(name: 'tests');
		local Array of String is pos: cli:positionals();
		local String is pos0: pos:get(index: 0, default: '');
		if({ inputPath == '' && dirsRaw == '' && pos0 != '' }, {
			if({ Dir:dirList(path: pos0):length() > 0 }, {
				dirsRaw: pos0;
			}, {
				inputPath: pos0;
			});
		});
		local Boolean is auditMode: cli:getBool(name: 'audit');

		if({ auditMode }, {
			if({ inputPath == '' }, {
				Stderr:line('Usage: speclint -a -i <file.spec>');
				Process:exit(status: 2);
			});
			if({ !fileExists(path: inputPath) }, {
				Stderr:line("Error: Source file not found: {{inputPath}}");
				Process:exit(status: 1);
			});
			auditFile(path: inputPath);
			Process:exit(status: 0);
		});

		local LintRunner is runner: LintRunner();

		if({ inputPath != '' }, {
			if({ !fileExists(path: inputPath) }, {
				Stderr:line("Error: Source file not found: {{inputPath}}");
				Process:exit(status: 1);
			});
			local LintFileResult is res: runner:lintFile(path: inputPath);
			if({ res:broken }, {
				Stderr:line('Errors encountered during linting:');
				times(count: res:syntaxErrors:length(), worker: local Function(Int is sei){
					Stderr:line(res:syntaxErrors:get(index: sei));
				});
				Process:exit(status: 1);
			});
			local LintReport is report: LintReport(rootDir: inputPath);
			report:files: 1;
			report:warnings: res:warningCount;
			report:notices: res:noticeCount;
			report:elapsedMs: Time:monotonicMs() - startMs;
			report:fileResults:add(item: res);
			local Cleo is ui: Cleo:toolUi(title: ' speclint ');
			renderFileResult(res: res, strict: true, ui: ui);
			local CleoSection is sumSec: ui:addToolSection(title: ' Lint Summary ');
			populateSummary(sumSec: sumSec, report: report);
			ui:render();
			if({ report:warnings > 0 }, {
				Process:exit(status: 1);
			});
			Process:exit(status: 0);
		});

		local Array of String is rootDirs: Array();
		local Array of String is segs: dirsRaw:split(delimiter: "\n");
		local Int is si: 0;
		while({ si < segs:length() }, {
			local Array of String is parts: segs:get(index: si):split(delimiter: ',');
			local Int is pi: 0;
			while({ pi < parts:length() }, {
				local String is d: parts:get(index: pi):trim();
				if({ d != '' }, { rootDirs:add(item: d); });
				pi: pi + 1;
			});
			si: si + 1;
		});
		if({ rootDirs:length() == 0 }, {
			Output:line('SpecLint (Pure Spec)');
			Stderr:line('Usage: speclint <file_or_dir> | speclint -i <file.spec> | speclint -t <dir> [-t <dir> ...] | speclint -a -i <file.spec>');
			Process:exit(status: 2);
		});

		local LintReport is report: runner:lintDirectories(dirs: rootDirs);
		local Cleo is ui: Cleo:toolUi(title: ' speclint ');
		local Int is total: report:fileResults:length();
		times(count: total, worker: local Function(Int is idx){
			renderFileResult(res: report:fileResults:get(index: idx), strict: false, ui: ui);
		});
		local CleoSection is sumSec: ui:addToolSection(title: ' Lint Summary ');
		populateSummary(sumSec: sumSec, report: report);
		if({ total > 1 }, {
			local CleoSection is pSec: ui:addToolSection(title: ' Progress ');
			local String is countLabel: "{{total}}/{{total}} files";
			local Int is pSlot: pSec:addProgressArea(
				text: countLabel,
				stage1Color: CleoColor:ansi(code: 255),
				stage2Color: CleoColor:ansi(code: 243),
				trackColor: CleoColor:ansi(code: 236),
				showTwoStagePercent: true
			);
			pSec:updateProgress(
				index: pSlot,
				text: countLabel,
				stage1: 1.0,
				stage2: 1.0
			);
		});
		ui:render();
		local Boolean is clean: (report:warnings + report:broken) == 0;
		if({ !clean }, {
			Process:exit(status: 1);
		});
		Process:exit(status: 0);
	}

	Function is populateSummary(CleoSection is sumSec, LintReport is report){
		local String is tail: if({ report:broken > 0 }, { " · {{report:broken}} syntax-broken" }, { '' });
		local Boolean is clean: (report:warnings + report:broken) == 0;
		local String is summaryText: "{{report:files}} file(s) linted · {{report:warnings}} warning(s) · {{report:notices}} notice(s){{tail}}";
		local String is badge: if({ clean }, { '✔ CLEAN' }, { '✖ ISSUES FOUND' });
		local CleoColor is badgeColor: if({ clean }, { CleoColor:ansi(code: 252) }, { CleoColor:ansi(code: 203) });
		sumSec:addLine(text: summaryText, color: badgeColor, rightText: badge);
		local Int is memMb: Process:peakMemoryKb() / 1024;
		sumSec:addLine(text: "Elapsed: {{report:elapsedMs}}ms", color: CleoColor:ansi(code: 245), rightText: "Peak memory: {{memMb}} MB");
	}

	Function is renderFileResult(LintFileResult is res, Boolean is strict, Cleo is ui){
		if({ res:broken }, {
			Stderr:line('Errors encountered during linting:');
			times(count: res:syntaxErrors:length(), worker: local Function(Int is sei){
				Stderr:line(res:syntaxErrors:get(index: sei));
			});
			return;
		});
		local Array of LintIssue is issues: res:issues;
		if({ strict || issues:length() > 0 }, {
			local CleoSection is fSec: ui:addSection(
				title: " {{res:path}} ",
				titleColor: CleoColor:ansi(code: 254),
				titleBgColor: CleoColor:ansi(code: 237),
				titlePlacement: TitlePlacement:HEADER_ROW,
				fgColor: CleoColor:ansi(code: 250)
			);
			if({ issues:length() == 0 }, {
				fSec:addLine(text: "{{Ansi:color256(code: 114, text: '●')}} All standard checks passed.", color: CleoColor:ansi(code: 255), rightText: '✔ CLEAN');
			}, {
				times(count: issues:length(), worker: local Function(Int is ii){
					local LintIssue is issue: issues:get(index: ii);
					local String is dot: if({ issue:isWarning }, { Ansi:color256(code: 203, text: '●') }, { Ansi:color256(code: 220, text: '●') });
					local String is loc: if({ issue:line > 0 }, { "line {{issue:line}}" }, { '' });
					fSec:addLine(text: "{{dot}} {{issue:message}}", color: CleoColor:ansi(code: 255), rightText: loc);
				});
			});
		});
	}

	## The Phase 0.5 instance-model audit over the fully loaded program.
	Function is auditFile(String is path){
		local Loader is loader: Loader();
		local ProgramNode is program: loader:loadProgram(rootPath: path);
		local Int is memMb: Process:peakMemoryKb() / 1024;
		Output:line("loading packages · {{loader:loadedFileCount()}} files, {{program:classes:length()}} classes · {{memMb}} MB");
		if({ loader:getParseErrors():length() > 0 }, {
			Stderr:line('Compilation errors encountered during loading:');
			local [String] is loadErrors: loader:getParseErrors();
			each(list: loadErrors, action: local Function(String is err){
				Stderr:line(err);
			});
			Stderr:line('Compilation aborted due to syntax or load errors.');
			Process:exit(status: 1);
		});
		loader:cleanup();
		local Linter is auditor: Linter();
		local [LintIssue] is auditIssues: auditor:auditProgram(program: program);
		auditor:auditReport(filePath: path, issues: auditIssues);
	}
}
