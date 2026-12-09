#! Package base:tooling:lint
#! Library-style lint runner reusing a single [Linter] instance per worker thread.

Class is LintRunner{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, ProgramNode]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', Error],
		['base', 'struct', Array],
		['base', 'sys', SpinLock],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Time()],
		['base', 'sys', 'thread', [ThreadScope, Task, ReadOnly]],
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
		local PluginRegistry is reg: ();
		reg:register(plugin: SpecObjPlugin());
		return reg;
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

	## Lints a single `.spec` file at [path] using [activeLinter].
	Function of LintFileResult is lintFileWith(Linter is activeLinter, String is path){
		local LintFileResult is res: (path: path);
		local String is source: fileRead(path: path, default: '');
		local Lexer is lexer: (source: source);
		local Parser is parser: (tokens: []);
		parser:setPlugins(plugins: defaultPlugins());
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
			return res;
		}
		if { parser:hasErrors() } then {
			res:broken: true;
			local [Error] is parseErrs: parser:getErrors();
			local Int is pi: 0;
			while { pi < parseErrs:length() } {
				res:syntaxErrors:add(item: parseErrs:get(index: pi):toString());
				pi: pi + 1;
			}
			return res;
		}
		local [LintIssue] is issues: activeLinter:lint(source: source, program: program);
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
		return res;
	}

	## Lints a single `.spec` file at [path] using the shared [linter] instance.
	Function of LintFileResult is lintFile(String is path){
		return lintFileWith(activeLinter: linter, path: path);
	}

	## Computes non-overlapping fixes and a unified [Patch] for [path] without modifying disk.
	Function of LintFixFileResult is planFixesForFile(String is path, String is ruleFilter: ''){
		local String is source: fileRead(path: path, default: '');
		local LintFixFileResult is res: (
			path: path,
			originalSource: source,
			updatedSource: source
		);
		local Lexer is lexer: (source: source);
		local Parser is parser: (tokens: []);
		parser:setPlugins(plugins: defaultPlugins());
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: path);
		local ProgramNode is program: parser:parseProgram();
		if { lexer:hasErrors() || parser:hasErrors() } then {
			res:broken: true;
			if { lexer:hasErrors() } then {
				local [Error] is lexErrors: lexer:getErrors();
				local Int is li: 0;
				while { li < lexErrors:length() } {
					res:syntaxErrors:push(item: lexErrors:get(index: li):toString());
					li++;
				}
			}
			if { parser:hasErrors() } then {
				local [Error] is parseErrs: parser:getErrors();
				local Int is pi: 0;
				while { pi < parseErrs:length() } {
					res:syntaxErrors:push(item: parseErrs:get(index: pi):toString());
					pi++;
				}
			}
			return res;
		}
		return linter:fixSource(path: path, source: source, program: program, ruleFilter: ruleFilter);
	}

	## Plans fixes across all `.spec` files under [dirs], returning only files with changes.
	Function of [LintFixFileResult] is planFixesForDirectories(Array of String is dirs, String is ruleFilter: ''){
		local Array of String is files: Array();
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
			di++;
		}
		local [LintFixFileResult] is out: [];
		local Int is fi: 0;
		while { fi < files:length() } {
			local LintFixFileResult is res: planFixesForFile(path: files:get(index: fi), ruleFilter: ruleFilter);
			if { !res:broken && res:hasChanges() } then {
				out:push(item: res);
			}
			fi++;
		}
		return out;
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

		local Int is total: files:length();
		local Int is threads: defaultThreadCount();
		if { threads > total } then { threads: total; }

		if { threads <= 1 } then {
			local Int is i: 0;
			while { i < total } {
				report:fileResults:add(item: lintFile(path: files:get(index: i)));
				i: i + 1;
			}
		} else {
			local Array of LintFileResult is results: Array();
			local Int is ri: 0;
			while { ri < total } {
				results:add(item: LintFileResult());
				ri: ri + 1;
			}
			local SpinLock is qLock: ();
			local Array of Int is nextIdx: Array([0]);
			local ReadOnly of LintRunner is roSelf: (value: :);
			local ReadOnly of Array of String is roFiles: (value: files);
			local ReadOnly of Array of LintFileResult is roResults: (value: results);
			local ReadOnly of SpinLock is roLock: (value: qLock);
			local ReadOnly of Array of Int is roNext: (value: nextIdx);
			ThreadScope:open(
				onError: local Function of Boolean(Any is _e){ return false; },
				body: local Function(ThreadScope is scope){
					local Array of Task of Void is tasks: Array();
					local Int is ti: 0;
					while { ti < threads } {
						tasks:add(item: scope:spawn(task: local Function(){
							local Linter is threadLinter: ();
							local Boolean is more: true;
							while { more } {
								roLock:get():lock();
								local Int is idx: roNext:get():get(index: 0);
								if { idx < total } then {
									roNext:get():set(index: 0, item: idx + 1);
								}
								roLock:get():unlock();
								if { idx >= total } then {
									more: false;
								} else {
									local String is fpath: roFiles:get():get(index: idx);
									local LintFileResult is fRes: roSelf:get():lintFileWith(activeLinter: threadLinter, path: fpath);
									roResults:get():set(index: idx, item: fRes);
								}
							}
						}));
						ti: ti + 1;
					}
					local Int is wi: 0;
					while { wi < tasks:length() } {
						tasks:get(index: wi):await();
						wi: wi + 1;
					}
				}
			);
			local Int is ci: 0;
			while { ci < total } {
				report:fileResults:add(item: results:get(index: ci));
				ci: ci + 1;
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

	## Lints all `.spec` files under [dir] using up to half-cores (max 4 threads).
	Function of LintReport is lintDirectory(String is dir){
		return lintDirectories(dirs: Array([dir]));
	}
}
