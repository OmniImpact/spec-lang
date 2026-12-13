#! Package spechook
#! Runs in-process lex/parse, base:tooling:lint, and AST architecture checks on `.spec` files.

## Analyzes modified `.spec` files in-process using the Spec compiler's [Lexer]/[Parser],
## [Linter] (`base:tooling:lint`), and [AstArchChecker], returning exact `file:line:col`
## diagnostics formatted for LLM reviewers.
Class is SpecFileAnalyzer{
	replace [String] is namespace: ['spechook'];

	merge [[String]] is using: [
		['base', 'compiler', Error],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'struct', List],
		['base', 'sys', SourceLocation],
		['base', 'sys', as File()],
		['base', 'tooling', 'analysis', ProjectSourceResolver],
		['base', 'tooling', 'lint', [Linter, LintIssue]],
		['spechook', [AstArchChecker, HookDiagnostic]]
	];

	## Maximum number of formatted diagnostics included in a single hook message.
	held Int is MAX_DIAGNOSTICS: 25;

	## Analyzes every existing `.spec` file in [paths] and returns all diagnostics.
	Function of [HookDiagnostic] is analyze([String] is paths){
		local [HookDiagnostic] is out: [];
		local Linter is linter: ();
		local AstArchChecker is astChecker: ();

		each paths { (String is path)
			if { File:fileExists(path: path) } then {
				analyzeFile(path: path, linter: linter, astChecker: astChecker, out: out);
			}
		}
		return out;
	}

	## Formats [diagnostics] as a compact newline-separated list capped at [MAX_DIAGNOSTICS].
	Function of String is formatSummary([HookDiagnostic] is diagnostics){
		if { diagnostics:isEmpty() } then { return ''; }
		local [Byte] is out: [];
		local Int is total: diagnostics:length();
		local Int is limit: if({ total > SpecFileAnalyzer:MAX_DIAGNOSTICS }, { SpecFileAnalyzer:MAX_DIAGNOSTICS }, { total });
		times limit { (Int is i)
			if { i > 0 } then { out:appendString(value: "\n"); }
			out:appendString(value: diagnostics:get(index: i):format());
		}
		if { total > limit } then {
			local Int is extra: total - limit;
			out:appendString(value: "\n- ... and {{extra}} more diagnostic(s)");
		}
		return out:toString();
	}

	local Function is analyzeFile(
		String is path,
		Linter is linter,
		AstArchChecker is astChecker,
		[HookDiagnostic] is out
	){
		local String is source: File:fileRead(path: path, default: '');
		if { source == '' } then { return; }

		local Lexer is lexer: (source: source);
		local Parser is parser: (tokens: []);
		parser:setPlugins(plugins: ProjectSourceResolver():defaultPlugins());
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: path);
		local ProgramNode is program: parser:parseProgram();

		if { lexer:hasErrors() } then {
			collectErrors(file: path, errs: lexer:getErrors(), rule: 'lexer', out: out);
			return;
		}
		if { parser:hasErrors() } then {
			collectErrors(file: path, errs: parser:getErrors(), rule: 'syntax', out: out);
			return;
		}

		local [String] is srcLines: splitLines(source: source);
		local [LintIssue] is lintIssues: linter:lint(source: source, program: program);
		each lintIssues { (LintIssue is li)
			local String is sev: if({ li:isWarning }, { 'WARNING' }, { 'NOTICE' });
			local Int is col: firstContentCol(srcLines: srcLines, line: li:line);
			local String is rid: if({ li:ruleId != '' }, { "lint:{{li:ruleId}}" }, { 'lint' });
			out:push(item: HookDiagnostic(
				file: path,
				line: li:line,
				col: col,
				severity: sev,
				rule: rid,
				message: li:message
			));
		}

		astChecker:check(file: path, srcLines: srcLines, program: program, out: out);
	}

	local Function is collectErrors(String is file, [Error] is errs, String is rule, [HookDiagnostic] is out){
		each errs { (Error is e)
			local SourceLocation is loc: e:getLocation();
			out:push(item: HookDiagnostic(
				file: file,
				line: loc:getLine(),
				col: loc:getCol(),
				severity: 'ERROR',
				rule: rule,
				message: e:getMessage()
			));
		}
	}

	local Function of [String] is splitLines(String is source){
		local [String] is out: [];
		local Int is start: 0;
		local Int is len: source:length();
		times len { (Int is i)
			if { source:charCodeAt(index: i) == 10 } then {
				out:push(item: source:substring(start: start, end: i));
				start: i + 1;
			}
		}
		if { start <= len } then {
			out:push(item: source:substring(start: start, end: len));
		}
		return out;
	}

	local Function of Int is firstContentCol([String] is srcLines, Int is line){
		if { line <= 0 || line > srcLines:length() } then { return 1; }
		local String is text: srcLines:get(index: line - 1);
		local Int is col: 1;
		local Boolean is scanning: true;
		times text:length() { (Int is i)
			if { scanning } then {
				local Int is ch: text:charCodeAt(index: i);
				if { ch == 9 || ch == 32 } then {
					col: col + 1;
				} else {
					scanning: false;
				}
			}
		}
		return col;
	}
}
