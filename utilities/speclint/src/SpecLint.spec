#! Package speclint
#! The speclint entry program — the Spec code-standards linter, split out
#! of the compiler (the specunit treatment). The binary imports the
#! compiler's front-end by namespace (lexer, parser, ast) plus the
#! `base:tooling:lint` rules, so linting is in-process: no compiler subprocess,
#! no diagnostic scraping. Editing anything in utilities/speclint/ or
#! tooling/src/base/tooling/lint/ rebuilds only this binary — the bootstrap seed
#! never reconverges for a lint change. See KNOWLEDGE-SPECDEV.md §4a.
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
		['base', 'tooling', 'lint', [Linter, LintIssue, LintFileResult, LintFixFileResult, LintReport, LintRunner]],
		['base', 'cli', Cli],
		['base', 'cleolegacy', [Cleo, CleoSection, CleoColor, TitlePlacement]],
		['base', 'cleolegacy', as CleoColor()],
		['base', 'sys', as Output()],
		['base', 'sys', as Input()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Time()]
	];

	replace Function is init(Map of String is args){
		local Cli is cli: Cli():parseOrExit();

		local Int is startMs: Time:monotonicMs();
		local String is inputPath: cli:getString(name: 'input');
		local String is dirsRaw: cli:getString(name: 'tests');
		local Array of String is pos: cli:positionals();
		local String is pos0: pos:get(index: 0, default: '');
		if { inputPath == '' && dirsRaw == '' && pos0 != '' } then {
			if { Dir:dirList(path: pos0):length() > 0 } then {
				dirsRaw: pos0;
			} else {
				inputPath: pos0;
			}
		}
		local Boolean is auditMode: cli:getBool(name: 'audit');
		local Boolean is fixMode: cli:getBool(name: 'fix');
		local Boolean is autoYes: cli:getBool(name: 'yes');
		local String is ruleFilter: cli:getString(name: 'rule');
		local String is patchOutPath: cli:getString(name: 'patch');

		if { auditMode } then {
			if { inputPath == '' } then {
				Stderr:line('Usage: speclint -a -i <file.spec>');
				Process:exit(status: 2);
			}
			if { !fileExists(path: inputPath) } then {
				Stderr:line("Error: Source file not found: {{inputPath}}");
				Process:exit(status: 1);
			}
			auditFile(path: inputPath);
			Process:exit(status: 0);
		}

		local LintRunner is runner: ();

		if { fixMode || patchOutPath != '' } then {
			local Array of String is targetDirs: Array();
			if { inputPath == '' } then {
				targetDirs: parseDirList(dirsRaw: dirsRaw);
				if { targetDirs:length() == 0 } then {
					Stderr:line('Usage: speclint --fix [-y] [-r <rule-id>] [-p <file.patch>] (-i <file.spec> | -t <dir>)');
					Process:exit(status: 2);
				}
			}
			runFixOrPatch(
				runner: runner,
				inputPath: inputPath,
				dirs: targetDirs,
				ruleFilter: ruleFilter,
				patchOutPath: patchOutPath,
				interactive: !autoYes && patchOutPath == ''
			);
			Process:exit(status: 0);
		}

		if { inputPath != '' } then {
			lintSingleFile(runner: runner, inputPath: inputPath, startMs: startMs);
			return;
		}

		local Array of String is rootDirs: parseDirList(dirsRaw: dirsRaw);
		if { rootDirs:length() == 0 } then {
			Output:line('SpecLint (Pure Spec)');
			Stderr:line('Usage: speclint <file_or_dir> | speclint -i <file.spec> | speclint -t <dir> [-t <dir> ...] | speclint -a -i <file.spec>');
			Process:exit(status: 2);
		}

		lintDirTrees(runner: runner, rootDirs: rootDirs);
	}

	local Function of Array of String is parseDirList(String is dirsRaw){
		local Array of String is out: Array();
		local Array of String is segs: dirsRaw:split(delimiter: "\n");
		local Int is si: 0;
		while { si < segs:length() } {
			local Array of String is parts: segs:get(index: si):split(delimiter: ',');
			local Int is pi: 0;
			while { pi < parts:length() } {
				local String is d: parts:get(index: pi):trim();
				if { d != '' } then { out:add(item: d); }
				pi: pi + 1;
			}
			si: si + 1;
		}
		return out;
	}

	local Function is lintSingleFile(LintRunner is runner, String is inputPath, Int is startMs){
		if { !fileExists(path: inputPath) } then {
			Stderr:line("Error: Source file not found: {{inputPath}}");
			Process:exit(status: 1);
		}
		local LintFileResult is res: runner:lintFile(path: inputPath);
		if { res:broken } then {
			Stderr:line('Errors encountered during linting:');
			times res:syntaxErrors:length() { (Int is sei)
				Stderr:line(res:syntaxErrors:get(index: sei));
			}
			Process:exit(status: 1);
		}
		local LintReport is report: (rootDir: inputPath);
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
		if { report:warnings > 0 } then {
			Process:exit(status: 1);
		}
		Process:exit(status: 0);
	}

	local Function is lintDirTrees(LintRunner is runner, Array of String is rootDirs){
		local LintReport is report: runner:lintDirectories(dirs: rootDirs);
		local Cleo is ui: Cleo:toolUi(title: ' speclint ');
		local Int is total: report:fileResults:length();
		times total { (Int is idx)
			renderFileResult(res: report:fileResults:get(index: idx), strict: false, ui: ui);
		}
		local CleoSection is sumSec: ui:addToolSection(title: ' Lint Summary ');
		populateSummary(sumSec: sumSec, report: report);
		if { total > 1 } then {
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
		}
		ui:render();
		local Boolean is clean: (report:warnings + report:broken) == 0;
		if { !clean } then {
			Process:exit(status: 1);
		}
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

	## The Phase 0.5 instance-model audit over the fully loaded program.
	Function is auditFile(String is path){
		local Loader is loader: ();
		local ProgramNode is program: loader:loadProgram(rootPath: path);
		local Int is memMb: Process:peakMemoryKb() / 1024;
		Output:line("loading packages · {{loader:loadedFileCount()}} files, {{program:classes:length()}} classes · {{memMb}} MB");
		if { loader:getParseErrors():length() > 0 } then {
			Stderr:line('Compilation errors encountered during loading:');
			local [String] is loadErrors: loader:getParseErrors();
			each loadErrors { (String is err)
				Stderr:line(err);
			}
			Stderr:line('Compilation aborted due to syntax or load errors.');
			Process:exit(status: 1);
		}
		loader:cleanup();
		local Linter is auditor: ();
		local [LintIssue] is auditIssues: auditor:auditProgram(program: program);
		auditor:auditReport(filePath: path, issues: auditIssues);
	}

	Function is runFixOrPatch(
		LintRunner is runner,
		String is inputPath,
		Array of String is dirs,
		String is ruleFilter,
		String is patchOutPath,
		Boolean is interactive
	){
		local [LintFixFileResult] is results: [];
		if { inputPath != '' } then {
			if { !fileExists(path: inputPath) } then {
				Stderr:line("Error: Source file not found: {{inputPath}}");
				Process:exit(status: 1);
			}
			local LintFixFileResult is single: runner:planFixesForFile(path: inputPath, ruleFilter: ruleFilter);
			if { single:broken } then {
				Stderr:line('Errors encountered during linting:');
				Process:exit(status: 1);
			}
			if { single:hasChanges() } then {
				results:push(item: single);
			}
		} else {
			results: runner:planFixesForDirectories(dirs: dirs, ruleFilter: ruleFilter);
		}

		if { results:length() == 0 } then {
			Output:line('No fixable lint issues found.');
			return;
		}

		if { patchOutPath != '' } then {
			local Array of String is patchParts: Array();
			local Int is ri: 0;
			while { ri < results:length() } {
				patchParts:add(item: results:get(index: ri):patch:toUnifiedString());
				ri++;
			}
			if { fileWriteResult(path: patchOutPath, content: patchParts:join(separator: '')):isOk() } then {
				Output:line("Wrote unified patch for {{results:length()}} file(s) to {{patchOutPath}}.");
			}
			return;
		}

		local Boolean is applyAll: !interactive;
		local Boolean is quitRequested: false;
		local Int is appliedFiles: 0;
		local Int is appliedFixes: 0;
		local Int is ri: 0;
		while { !quitRequested && ri < results:length() } {
			local LintFixFileResult is res: results:get(index: ri);
			local Boolean is accept: applyAll;
			if { !accept } then {
				Output:line('');
				Output:line(res:patch:toColoredString());
				Output:line("[{{ri + 1}}/{{results:length()}}] {{res:path}} ({{res:appliedFixes:length()}} fix(es))");
				Output:consOut(text: 'Apply changes? [y]es / [n]o / [a]ll / [q]uit: ');
				local String is answer: '';
				Input:readLine(onLine: local Function(String is line){
					answer: line:trim():toLower();
				});
				if { answer == 'q' || answer == 'quit' } then {
					quitRequested: true;
				} else {
					if { answer == 'a' || answer == 'all' } then {
						applyAll: true;
						accept: true;
					} else {
						if { answer == 'y' || answer == 'yes' } then {
							accept: true;
						}
					}
				}
			}
			if { accept } then {
				fileWrite(path: res:path, content: res:updatedSource);
				appliedFiles++;
				appliedFixes: appliedFixes + res:appliedFixes:length();
			}
			ri++;
		}
		Output:line("Applied {{appliedFixes}} fix(es) across {{appliedFiles}} file(s).");
	}
}
