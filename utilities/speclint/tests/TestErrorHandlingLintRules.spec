#! specunit: suite
#! Unit tests for the unified error-handling speclint rules:
#! prefer-result-try, discarded-result, prefer-result-over-callback,
#! raise-error-for-control-flow, and unawaited-fallible-task.

Class of SpecUnitTest is TestErrorHandlingLintRules{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'tooling', 'lint', [Linter, LintIssue]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'ast', ProgramNode]
	];

	replace [Str] is testGroup: ['utilities', 'speclint'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of [LintIssue] is lintSource(String is src){
		local Lexer is lexer: (source: src);
		local Parser is parser: (tokens: []);
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: 'fixture.spec');
		local ProgramNode is program: parser:parseProgram();
		local Linter is linter: ();
		return linter:lint(source: src, program: program);
	}

	local Function of Boolean is hasMessageContaining([LintIssue] is issues, String is needle){
		local Boolean is found: false;
		times issues:length() { (Int is i)
			if { issues:get(index: i):message:contains(needle: needle) } then {
				found: true;
			}
		}
		return found;
	}

	Function is testPreferResultTryTriggersOnManualForward(){
		local String is src: "Class is Sample{\n\tFunction of Result[Int, Any] is work(Result[Int, Any] is r){\n\t\tlocal Int is v: match(on: r, when: [\n\t\t\tResult:Ok: local Function of Int(Int is x){ return x; },\n\t\t\tResult:Err: local Function of Int(SpecError is e){ return Result:Err(error: e); }\n\t\t]);\n\t\treturn Result:Ok(value: v);\n\t}\n}\n";
		local [LintIssue] is issues: lintSource(src: src);
		Assert:isTrue(hasMessageContaining(issues: issues, needle: "prefer ':try()'"));
	}

	Function is testDiscardedResultTriggersOnBareCall(){
		local String is src: "Class is Sample{\n\tFunction is work(){\n\t\tparseMapResult(text: '{}');\n\t}\n}\n";
		local [LintIssue] is issues: lintSource(src: src);
		Assert:isTrue(hasMessageContaining(issues: issues, needle: "Discarded Result from 'parseMapResult'"));
	}

	Function is testPreferResultOverCallbackTriggersOnMethodAndCall(){
		local String is src: "Class is Sample{\n\tFunction is load(Function is onError){\n\t\tlocal String is s: fileRead(path: 'a.txt', onError: onError, default: '');\n\t}\n}\n";
		local [LintIssue] is issues: lintSource(src: src);
		Assert:isTrue(hasMessageContaining(issues: issues, needle: "declares an 'onError:' callback"));
		Assert:isTrue(hasMessageContaining(issues: issues, needle: "Legacy 'onError:' callback on 'fileRead'"));
	}

	Function is testRaiseErrorForControlFlowTriggersOnDomainError(){
		local String is src: "Class is Sample{\n\tFunction is work(){\n\t\traiseError(error: SpecError(kind: JsonError:SYNTAX_ERROR, description: 'bad'));\n\t}\n}\n";
		local [LintIssue] is issues: lintSource(src: src);
		Assert:isTrue(hasMessageContaining(issues: issues, needle: "Recoverable domain error passed to 'raiseError'"));
	}

	Function is testUnawaitedFallibleTaskTriggersOnBareHttpCall(){
		local String is src: "Class is Sample{\n\tFunction is work(){\n\t\tHttp:get(scope: s, url: 'https://example.com');\n\t}\n}\n";
		local [LintIssue] is issues: lintSource(src: src);
		Assert:isTrue(hasMessageContaining(issues: issues, needle: "Discarded async Task from 'get'"));
	}

	Function is testCleanResultTryStyleHasNoErrorHandlingIssues(){
		local String is src: "Class is Sample{\n\tFunction of Result[Int, Any] is work(Result[Int, Any] is r){\n\t\tlocal Int is v: r:try();\n\t\treturn Result:Ok(value: v);\n\t}\n}\n";
		local [LintIssue] is issues: lintSource(src: src);
		Assert:isFalse(hasMessageContaining(issues: issues, needle: "prefer ':try()'"));
		Assert:isFalse(hasMessageContaining(issues: issues, needle: "Discarded Result"));
		Assert:isFalse(hasMessageContaining(issues: issues, needle: "onError:"));
		Assert:isFalse(hasMessageContaining(issues: issues, needle: "Recoverable domain error"));
		Assert:isFalse(hasMessageContaining(issues: issues, needle: "Discarded async Task"));
	}
}
