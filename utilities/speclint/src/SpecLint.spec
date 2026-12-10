#! Package speclint
#! SpecLint CLI composition root — delegates linting and auto-fix planning to
#! [base:tooling:lint:LintRunner] and renders terminal reports via [LintReportView].
#!
#! Exit contract: 0 clean; 1 findings or lex/parse errors; 2 usage.

Class is SpecLint{
	replace [String] is namespace: ['speclint'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'loader', Loader],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as Stderr()],
		['base', 'sys', as Time()],
		['base', 'tooling', 'lint', [Linter, LintFileResult, LintFixFileResult, LintIssue, LintReport, LintRunner]],
		['speclint', 'view', LintReportView]
	];

	replace Function is init(Map of String is _args){
		local Cli is cli: Cli():parseOrExit();

		local Int is startMs: Time:monotonicMs();
		local String is inputPath: cli:getString(name: 'input');
		local String is dirsRaw: cli:getString(name: 'tests');
		local Array of String is pos: cli:positionals();
		local Array of String is posFiles: Array();
		local Array of String is posDirs: Array();
		if { inputPath == '' && dirsRaw == '' } then {
			times pos:length() { (Int is pi)
				local String is arg: pos:get(index: pi, default: '');
				if { arg != '' } then {
					if { Dir:dirList(path: arg):length() > 0 } then {
						posDirs:add(item: arg);
					} else {
						posFiles:add(item: arg);
					}
				}
			}
			if { posFiles:length() == 1 && posDirs:length() == 0 } then {
				inputPath: posFiles:get(index: 0, default: '');
				posFiles:clear();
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
		local LintReportView is view: ();

		if { fixMode || patchOutPath != '' } then {
			local Array of String is targetDirs: parseDirList(dirsRaw: dirsRaw);
			times posDirs:length() { (Int is di)
				targetDirs:add(item: posDirs:get(index: di, default: ''));
			}
			if { inputPath == '' && targetDirs:length() == 0 } then {
				Stderr:line('Usage: speclint --fix [-y] [-r <rule-id>] [-p <file.patch>] (-i <file.spec> | -t <dir>)');
				Process:exit(status: 2);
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
			lintSingleFile(runner: runner, view: view, inputPath: inputPath, startMs: startMs);
			return;
		}

		local Array of String is rootDirs: parseDirList(dirsRaw: dirsRaw);
		times posDirs:length() { (Int is di)
			rootDirs:add(item: posDirs:get(index: di, default: ''));
		}
		if { rootDirs:length() == 0 && posFiles:length() == 0 } then {
			Output:line('SpecLint (Pure Spec)');
			Stderr:line('Usage: speclint <file_or_dir>... | speclint -i <file.spec> | speclint -t <dir> [-t <dir> ...] | speclint -a -i <file.spec>');
			Process:exit(status: 2);
		}

		lintTargets(runner: runner, view: view, rootDirs: rootDirs, files: posFiles, startMs: startMs);
	}

	local Function of Array of String is parseDirList(String is dirsRaw){
		local Array of String is out: Array();
		local Array of String is segs: dirsRaw:split(delimiter: "\n");
		times segs:length() { (Int is si)
			local Array of String is parts: segs:get(index: si):split(delimiter: ',');
			times parts:length() { (Int is pi)
				local String is d: parts:get(index: pi):trim();
				if { d != '' } then { out:add(item: d); }
			}
		}
		return out;
	}

	local Function is lintSingleFile(LintRunner is runner, LintReportView is view, String is inputPath, Int is startMs){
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
		view:renderReport(report: report, strict: true);
		Process:exit(status: if({ report:warnings > 0 }, { 1 }, { 0 }));
	}

	local Function is lintTargets(
		LintRunner is runner,
		LintReportView is view,
		Array of String is rootDirs,
		Array of String is files,
		Int is startMs
	){
		local LintReport is report: if({ rootDirs:length() > 0 }, { runner:lintDirectories(dirs: rootDirs) }, { LintReport(rootDir: '') });
		times files:length() { (Int is fi)
			local String is fp: files:get(index: fi, default: '');
			if { !fileExists(path: fp) } then {
				Stderr:line("Error: Source file not found: {{fp}}");
				Process:exit(status: 1);
			}
			local LintFileResult is res: runner:lintFile(path: fp);
			report:files: report:files + 1;
			if { res:broken } then {
				report:broken: report:broken + 1;
			} else {
				report:warnings: report:warnings + res:warningCount;
				report:notices: report:notices + res:noticeCount;
			}
			report:fileResults:add(item: res);
		}
		report:elapsedMs: Time:monotonicMs() - startMs;
		view:renderReport(report: report, strict: false);
		Process:exit(status: if({ (report:warnings + report:broken) == 0 }, { 0 }, { 1 }));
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
			if { single:hasChanges() } then { results:push(item: single); }
		} else {
			results: runner:planFixesForDirectories(dirs: dirs, ruleFilter: ruleFilter);
		}

		if { results:length() == 0 } then {
			Output:line('No fixable lint issues found.');
			return;
		}

		if { patchOutPath != '' } then {
			local Array of String is patchParts: Array();
			times results:length() { (Int is ri)
				patchParts:add(item: results:get(index: ri):patch:toUnifiedString());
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
						if { answer == 'y' || answer == 'yes' } then { accept: true; }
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
