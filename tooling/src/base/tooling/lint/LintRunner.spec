#! Package base:tooling:lint
#! Library-style lint runner reusing a single [Linter] instance per worker thread.

Class is LintRunner{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, ProgramNode]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', Error],
		['base', 'struct', Array],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Time()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'tooling', 'analysis', [ProjectSourceResolver, WorkspaceIndex]],
		['base', 'tooling', 'lint', [Linter, LintIssue, LintFileResult, LintFixFileResult, LintReport]]
	];

	held String is SPEC_EXT: '.spec';
	held String is DOT_PREFIX: '.';

	Linter is linter: ();

	replace Function is init(){
		linter: Linter();
	}

	## True when [source] is an intentionally invalid compiler rejection fixture
	## (marked with `#! expect:` or `#! specunit: helper`).
	local Function of Boolean is isNegativeFixture(String is source){
		local Array of String is lines: source:lines();
		local Int is limit: if({ lines:length() < 12 }, { lines:length() }, { 12 });
		local Int is i: 0;
		while { i < limit } {
			local String is t: lines:get(index: i, default: ''):trim();
			if { t:startsWith(prefix: '#! expect:') || t:startsWith(prefix: '#! specunit: helper') } then {
				return true;
			}
			i++;
		}
		return false;
	}

	## Recursively collects non-empty `.spec` file paths under [absDir].
	Function is collectTreeFiles(String is absDir, Array of String is files){
		local Array of String is entries: Dir:dirList(path: absDir);
		local Int is i: 0;
		while { i < entries:length() } {
			local String is name: entries:get(index: i);
			if { !name:startsWith(prefix: LintRunner:DOT_PREFIX) } then {
				local String is childAbs: "{{absDir}}/{{name}}";
				local Array of String is children: Dir:dirList(path: childAbs);
				if { children:length() > 0 } then {
					collectTreeFiles(absDir: childAbs, files: files);
				} else {
					if { name:endsWith(suffix: LintRunner:SPEC_EXT) } then {
						local String is content: fileRead(path: childAbs, default: '');
						if { content != '' && !isNegativeFixture(source: content) } then {
							files:add(item: childAbs);
						}
					}
				}
			}
			i: i + 1;
		}
	}

	local Function of PluginRegistry is defaultPlugins(){
		return ProjectSourceResolver():defaultPlugins();
	}

	local Function is registerInfixFromFile(Parser is parser, String is sibPath){
		local String is sibSrc: fileRead(path: sibPath, default: '');
		if { !sibSrc:contains(needle: 'as Function') } then { return; }
		local Lexer is sibLex: (source: sibSrc);
		local Parser is sibParser: (tokens: []);
		sibParser:setPlugins(plugins: defaultPlugins());
		sibParser:setLexer(lexer: sibLex);
		sibParser:setSourceFile(file: sibPath);
		local ProgramNode is sibProg: sibParser:parseProgram();
		times sibProg:classes:length() { (Int is ci)
			local ClassInfo is cls: sibProg:classes:get(index: ci);
			times cls:members:length() { (Int is mi)
				local Member is m: cls:members:get(index: mi);
				if { m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:AS) } then {
					parser:registerStandaloneInfix(m: m);
				}
			}
		}
	}

	## Pre-registers custom `as Function` infix signatures declared in sibling
	## `.spec` files within the same directory so standalone parsing handles
	## cross-file custom infix DSLs (e.g. `TestInfixFunctions.spec`).
	local Function is registerSiblingInfix(Parser is parser, String is path, String is source){
		if { !source:contains(needle: 'as ') } then { return; }
		local Int is slashIdx: -1;
		times path:length() { (Int is pi)
			if { path:charAt(index: pi, default: '') == '/' } then { slashIdx: pi; }
		}
		if { slashIdx <= 0 } then { return; }
		local String is dirPath: path:substring(start: 0, end: slashIdx);
		local Array of String is entries: Dir:dirList(path: dirPath);
		times entries:length() { (Int is ei)
			local String is entry: entries:get(index: ei);
			local String is sibPath: "{{dirPath}}/{{entry}}";
			if { entry:endsWith(suffix: LintRunner:SPEC_EXT) && sibPath != path } then {
				registerInfixFromFile(parser: parser, sibPath: sibPath);
			}
		}
	}

	local Function of ProgramNode is parseForLint(String is path, String is source, LintFileResult is res){
		local Lexer is lexer: (source: source);
		local Parser is parser: (tokens: []);
		parser:setPlugins(plugins: ProjectSourceResolver():pluginsForFile(filePath: path));
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: path);
		registerSiblingInfix(parser: parser, path: path, source: source);
		local ProgramNode is program: parser:parseProgram();
		if { lexer:hasErrors() } then {
			res:broken: true;
			local [Error] is lexErrors: lexer:getErrors();
			local Int is li: 0;
			while { li < lexErrors:length() } {
				res:syntaxErrors:add(item: lexErrors:get(index: li):toString());
				li: li + 1;
			}
			return program;
		}
		if { parser:hasErrors() } then {
			res:broken: true;
			local [Error] is parseErrs: parser:getErrors();
			local Int is pi: 0;
			while { pi < parseErrs:length() } {
				res:syntaxErrors:add(item: parseErrs:get(index: pi):toString());
				pi: pi + 1;
			}
		}
		return program;
	}

	local Function is applyIssuesToResult(LintFileResult is res, [LintIssue] is issues){
		local Int is ii: 0;
		while { ii < issues:length() } {
			local LintIssue is issue: issues:get(index: ii);
			res:issues:add(item: issue);
			if { issue:isWarning } then {
				res:warningCount: res:warningCount + 1;
			} else {
				res:noticeCount: res:noticeCount + 1;
			}
			ii: ii + 1;
		}
	}

	## Lints a single `.spec` file at [path] using [activeLinter] and optional [index].
	Function of LintFileResult is lintFileWith(Linter is activeLinter, String is path, WorkspaceIndex is index: ()){
		local LintFileResult is res: (path: path);
		local String is source: fileRead(path: path, default: '');
		local ProgramNode is program: parseForLint(path: path, source: source, res: res);
		if { res:broken } then { return res; }
		local WorkspaceIndex is activeIdx: index;
		if { activeIdx:isEmpty() } then {
			activeIdx: WorkspaceIndex();
			activeIdx:indexFromLoader(filePath: path);
		}
		local [LintIssue] is issues: activeLinter:lintWithIndex(source: source, program: program, index: activeIdx);
		applyIssuesToResult(res: res, issues: issues);
		return res;
	}

	## Lints a single `.spec` file at [path] using the shared [linter] instance.
	Function of LintFileResult is lintFile(String is path){
		return lintFileWith(activeLinter: linter, path: path);
	}

	## Computes non-overlapping fixes and a unified [Patch] for [path] without modifying disk.
	Function of LintFixFileResult is planFixesForFile(String is path, String is ruleFilter: '', WorkspaceIndex is index: ()){
		local String is source: fileRead(path: path, default: '');
		local LintFixFileResult is res: (
			path: path,
			originalSource: source,
			updatedSource: source
		);
		local LintFileResult is parseRes: (path: path);
		local ProgramNode is program: parseForLint(path: path, source: source, res: parseRes);
		if { parseRes:broken } then {
			res:broken: true;
			times parseRes:syntaxErrors:length() { (Int is si)
				res:syntaxErrors:push(item: parseRes:syntaxErrors:get(index: si));
			}
			return res;
		}
		local WorkspaceIndex is activeIdx: index;
		if { activeIdx:isEmpty() } then {
			activeIdx: WorkspaceIndex();
			activeIdx:indexFromLoader(filePath: path);
		}
		return linter:fixSourceWithIndex(path: path, source: source, program: program, index: activeIdx, ruleFilter: ruleFilter);
	}

	## Plans fixes across all `.spec` files under [dirs], returning only files with changes.
	Function of [LintFixFileResult] is planFixesForDirectories(Array of String is dirs, String is ruleFilter: ''){
		local Array of String is files: Array();
		collectFilesFromDirs(dirs: dirs, files: files);
		local WorkspaceIndex is sharedIdx: ();
		if { files:length() > 1 } then {
			times files:length() { (Int is i)
				local String is fp: files:get(index: i);
				local String is src: fileRead(path: fp, default: '');
				local LintFileResult is pr: (path: fp);
				local ProgramNode is prog: parseForLint(path: fp, source: src, res: pr);
				if { !pr:broken } then {
					sharedIdx:indexProgram(program: prog);
				}
			}
			if { sharedIdx:findClass(name: 'Object'):name == '' } then {
				sharedIdx:indexFromLoader(filePath: files:get(index: 0));
			}
		}
		local [LintFixFileResult] is out: [];
		local Int is fi: 0;
		while { fi < files:length() } {
			local LintFixFileResult is res: planFixesForFile(path: files:get(index: fi), ruleFilter: ruleFilter, index: sharedIdx);
			if { !res:broken && res:hasChanges() } then {
				out:push(item: res);
			}
			fi++;
		}
		return out;
	}

	local Function is collectFilesFromDirs(Array of String is dirs, Array of String is files){
		local Int is di: 0;
		while { di < dirs:length() } {
			local String is dir: dirs:get(index: di);
			if { dir != '' } then {
				if { Dir:dirList(path: dir):length() > 0 } then {
					collectTreeFiles(absDir: dir, files: files);
				} else {
					if { fileExists(path: dir) } then {
						files:add(item: dir);
					}
				}
			}
			di: di + 1;
		}
	}

	## Returns worker thread count: half of available cores, clamped to [1, 4].
	Function of Int is defaultThreadCount(){
		local Int is cores: Process:threadCount();
		local Int is threads: cores / 2;
		if { threads < 1 } then { threads: 1; }
		if { threads > 4 } then { threads: 4; }
		return threads;
	}

	## Lints all `.spec` files under [dirs] in parallel and returns an aggregated [LintReport].
	Function of LintReport is lintDirectories(Array of String is dirs){
		local Int is startMs: Time:monotonicMs();
		local String is rootLabel: if({ dirs:length() > 0 }, { dirs:get(index: 0) }, { '' });
		local LintReport is report: (rootDir: rootLabel);
		local Array of String is files: Array();
		collectFilesFromDirs(dirs: dirs, files: files);

		local Int is total: files:length();
		local Int is threads: defaultThreadCount();
		if { threads > total } then { threads: total; }

		if { total <= 1 } then {
			if { total == 1 } then {
				report:fileResults:add(item: lintFile(path: files:get(index: 0)));
			}
		} else {
			local Array of String is sources: Array();
			local Array of ProgramNode is programs: Array();
			local Array of LintFileResult is results: Array();
			times total { (Int is ri)
				sources:add(item: '');
				programs:add(item: ProgramNode());
				results:add(item: LintFileResult(path: files:get(index: ri)));
			}
			parseFilesInParallel(files: files, sources: sources, programs: programs, results: results, threads: threads);
			local WorkspaceIndex is sharedIdx: ();
			times total { (Int is ii)
				if { !results:get(index: ii):broken } then {
					sharedIdx:indexProgram(program: programs:get(index: ii));
				}
			}
			if { sharedIdx:findClass(name: 'Object'):name == '' } then {
				sharedIdx:indexFromLoader(filePath: files:get(index: 0));
			}
			lintParsedInParallel(sources: sources, programs: programs, results: results, index: sharedIdx, threads: threads);
			times total { (Int is ci)
				report:fileResults:add(item: results:get(index: ci));
			}
		}

		local Int is agg: 0;
		while { agg < report:fileResults:length() } {
			local LintFileResult is fRes: report:fileResults:get(index: agg);
			if { fRes:broken } then {
				report:broken: report:broken + 1;
			} else {
				report:files: report:files + 1;
				report:warnings: report:warnings + fRes:warningCount;
				report:notices: report:notices + fRes:noticeCount;
			}
			agg: agg + 1;
		}
		report:elapsedMs: Time:monotonicMs() - startMs;
		return report;
	}

	local Function is parseFilesInParallel(
		Array of String is files,
		Array of String is sources,
		Array of ProgramNode is programs,
		Array of LintFileResult is results,
		Int is threads
	){
		local Int is total: files:length();
		if { threads <= 1 } then {
			times total { (Int is i)
				local String is fp: files:get(index: i);
				local String is src: fileRead(path: fp, default: '');
				sources:set(index: i, item: src);
				programs:set(index: i, item: parseForLint(path: fp, source: src, res: results:get(index: i)));
			}
			return;
		}
		local |Int| is nextIdx: 0;
		local >>LintRunner<< is selfQ: ();
		local >>Array of String<< is filesQ: ();
		local >>Array of String<< is sourcesQ: ();
		local >>Array of ProgramNode<< is programsQ: ();
		local >>Array of LintFileResult<< is resultsQ: ();
		times threads { (Int is _pi)
			selfQ:push(item: :);
			filesQ:push(item: files);
			sourcesQ:push(item: sources);
			programsQ:push(item: programs);
			resultsQ:push(item: results);
		}
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local Array of Task of Void is tasks: Array();
				times threads { (Int is _ti)
					tasks:add(item: scope:spawn(task: local Function(){
						local LintRunner is wSelf: selfQ:pop(default: LintRunner());
						local Array of String is wFiles: filesQ:pop(default: Array());
						local Array of String is wSources: sourcesQ:pop(default: Array());
						local Array of ProgramNode is wPrograms: programsQ:pop(default: Array());
						local Array of LintFileResult is wResults: resultsQ:pop(default: Array());
						local Boolean is more: true;
						while { more } {
							local Int is idx: nextIdx:add(delta: 1);
							if { idx >= total } then {
								more: false;
							} else {
								local String is fp: wFiles:get(index: idx);
								local String is src: fileRead(path: fp, default: '');
								wSources:set(index: idx, item: src);
								local ProgramNode is prog: wSelf:parseForLint(path: fp, source: src, res: wResults:get(index: idx));
								wPrograms:set(index: idx, item: prog);
							}
						}
					}));
				}
				times tasks:length() { (Int is wi)
					tasks:get(index: wi):await();
				}
			}
		);
	}

	local Function is lintParsedInParallel(
		Array of String is sources,
		Array of ProgramNode is programs,
		Array of LintFileResult is results,
		WorkspaceIndex is index,
		Int is threads
	){
		local Int is total: results:length();
		if { threads <= 1 } then {
			times total { (Int is i)
				local LintFileResult is res: results:get(index: i);
				if { !res:broken } then {
					local [LintIssue] is issues: linter:lintWithIndex(
						source: sources:get(index: i),
						program: programs:get(index: i),
						index: index
					);
					applyIssuesToResult(res: res, issues: issues);
				}
			}
			return;
		}
		local |Int| is nextIdx: 0;
		local >>LintRunner<< is selfQ: ();
		local >>Array of String<< is sourcesQ: ();
		local >>Array of ProgramNode<< is programsQ: ();
		local >>Array of LintFileResult<< is resultsQ: ();
		local >>WorkspaceIndex<< is indexQ: ();
		times threads { (Int is _pi)
			selfQ:push(item: :);
			sourcesQ:push(item: sources);
			programsQ:push(item: programs);
			resultsQ:push(item: results);
			indexQ:push(item: index);
		}
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local Array of Task of Void is tasks: Array();
				times threads { (Int is _ti)
					tasks:add(item: scope:spawn(task: local Function(){
						local LintRunner is wSelf: selfQ:pop(default: LintRunner());
						local Array of String is wSources: sourcesQ:pop(default: Array());
						local Array of ProgramNode is wPrograms: programsQ:pop(default: Array());
						local Array of LintFileResult is wResults: resultsQ:pop(default: Array());
						local WorkspaceIndex is wIndex: indexQ:pop(default: WorkspaceIndex());
						local Linter is threadLinter: ();
						local Boolean is more: true;
						while { more } {
							local Int is idx: nextIdx:add(delta: 1);
							if { idx >= total } then {
								more: false;
							} else {
								local LintFileResult is res: wResults:get(index: idx);
								if { !res:broken } then {
									local [LintIssue] is issues: threadLinter:lintWithIndex(
										source: wSources:get(index: idx),
										program: wPrograms:get(index: idx),
										index: wIndex
									);
									wSelf:applyIssuesToResult(res: res, issues: issues);
								}
							}
						}
					}));
				}
				times tasks:length() { (Int is wi)
					tasks:get(index: wi):await();
				}
			}
		);
	}

	## Lints all `.spec` files under [dir] using up to half-cores (max 4 threads).
	Function of LintReport is lintDirectory(String is dir){
		return lintDirectories(dirs: Array([dir]));
	}
}
