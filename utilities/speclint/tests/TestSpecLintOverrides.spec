#! SpecUnit tests for `SpecLintOverrides` (`LintRuleId`, `LintTarget`, `LintOverride`)
#! centralized filtering in `Linter`.

Class of SpecUnitTest is TestSpecLintOverrides{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'tooling', 'lint', [Linter, LintIssue]]
	];

	replace [Str] is testGroup: ['utilities', 'speclint'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of [LintIssue] is lintSrc(String is src){
		local Lexer is lex: (source: src);
		local Parser is p: (tokens: []);
		p:setLexer(lexer: lex);
		local ProgramNode is prog: p:parseProgram();
		local Linter is l: ();
		return l:lint(source: src, program: prog);
	}

	local Function of Int is countRule([LintIssue] is issues, String is ruleId){
		local Int is n: 0;
		times issues:length() { (Int is i)
			if { issues:get(index: i):ruleId == ruleId } then { n++; }
		}
		return n;
	}

	Function is testAllTargetSuppressesRuleAcrossClass(){
		local String is src: "Class of SpecUnitTest, SpecLintOverrides is Sample{\n"
			. "\tmerge [[String]] is using: [\n"
			. "\t\t['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]]\n"
			. "\t];\n"
			. "\treplace [LintOverride] is lintOverrides: [\n"
			. "\t\tLintOverride(rule: LintRuleId:UNUSED_LOCAL, targets: [LintTarget:All])\n"
			. "\t];\n"
			. "\tFunction is demo(){\n"
			. "\t\tlocal Int is deadA: 1;\n"
			. "\t\tlocal Int is deadB: 2;\n"
			. "\t}\n"
			. "}\n";
		local [LintIssue] is issues: lintSrc(src: src);
		Assert:areEqualInt(0, countRule(issues: issues, ruleId: 'unused-local'));
	}

	Function is testLocalTargetSuppressesOnlyNamedLocal(){
		local String is src: "Class of SpecLintOverrides is Sample{\n"
			. "\tmerge [[String]] is using: [\n"
			. "\t\t['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]]\n"
			. "\t];\n"
			. "\treplace [LintOverride] is lintOverrides: [\n"
			. "\t\tLintOverride(rule: LintRuleId:UNUSED_LOCAL, targets: [LintTarget:Local(name: 'keepIgnored')])\n"
			. "\t];\n"
			. "\tFunction is demo(){\n"
			. "\t\tlocal Int is keepIgnored: 1;\n"
			. "\t\tlocal Int is stillFlagged: 2;\n"
			. "\t}\n"
			. "}\n";
		local [LintIssue] is issues: lintSrc(src: src);
		Assert:areEqualInt(1, countRule(issues: issues, ruleId: 'unused-local'));
	}

	Function is testMemberTargetSuppressesOnlyNamedMethod(){
		local String is src: "Class of SpecLintOverrides is Sample{\n"
			. "\tmerge [[String]] is using: [\n"
			. "\t\t['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]]\n"
			. "\t];\n"
			. "\treplace [LintOverride] is lintOverrides: [\n"
			. "\t\tLintOverride(rule: LintRuleId:PREFER_RESULT_OVER_CALLBACK, targets: [LintTarget:Member(name: 'okLegacy')])\n"
			. "\t];\n"
			. "\tFunction is okLegacy(Function is onError){}\n"
			. "\tFunction is badLegacy(Function is onError){}\n"
			. "}\n";
		local [LintIssue] is issues: lintSrc(src: src);
		Assert:areEqualInt(1, countRule(issues: issues, ruleId: 'prefer-result-over-callback'));
	}

	Function is testLineTargetSuppressesSpecificLine(){
		local String is src: "Class of SpecLintOverrides is Sample{\n"
			. "\tmerge [[String]] is using: [\n"
			. "\t\t['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]]\n"
			. "\t];\n"
			. "\treplace [LintOverride] is lintOverrides: [\n"
			. "\t\tLintOverride(rule: LintRuleId:UNUSED_LOCAL, targets: [LintTarget:Line(line: 9)])\n"
			. "\t];\n"
			. "\tFunction is demo(){\n"
			. "\t\tlocal Int is line9Var: 1;\n"
			. "\t\tlocal Int is line10Var: 2;\n"
			. "\t}\n"
			. "}\n";
		local [LintIssue] is issues: lintSrc(src: src);
		Assert:areEqualInt(1, countRule(issues: issues, ruleId: 'unused-local'));
	}
}
