#! Package base:tooling:lint:rules
#! Suggests `ClassName(...)` shorthand instead of explicit `ClassName:init(...)`.

Class of LintRule is InitShorthandRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	replace [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'tooling', 'lint', LintIssue],
		['base', 'tooling', 'lint', LintFix],
		['base', 'tooling', 'lint', SourceMasker],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', MemberKind],
		['base', 'compiler', 'ast', Statement],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'ast', CallData],
		['base', 'struct', Array],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	local String is curClassName: '';
	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'init-shorthand';
	}

	replace Function of String is description(){
		return 'Suggests `ClassName(...)` constructor shorthand instead of `ClassName:init(...)`.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		local [String] is maskedLines: [];
		local SourceMasker is masker: SourceMasker:init();
		times(count: srcLines:length(), worker: local Function(Int is i){
			maskedLines:push(item: masker:maskLine(line: srcLines:get(index: i)));
		});

		local Int is ii: 0;
		while({ ii < issues:length() }, {
			local LintIssue is iss: issues:get(index: ii);
			if({ iss:line >= 1 && iss:line <= maskedLines:length() }, {
				local String is mline: maskedLines:get(index: iss:line - 1);
				local Int is idx: mline:indexOf(search: ':init(', default: -1);
				if({ idx > 0 }, {
					fixes:push(item: LintFix(
						ruleId: :id(),
						title: 'Use constructor shorthand',
						safe: true,
						edits: [TextEdit(startLine: iss:line, startCol: idx, endLine: iss:line, endCol: idx + 5, newText: '')]
					));
				});
			});
			ii++;
		});
		return fixes;
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: :currentLine;
		if({ stmt:line > 0 }, {
			:currentLine: stmt:line;
		});
		:traverseStatement(stmt: stmt, issues: issues);
		:currentLine: prevLine;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local String is saved: :curClassName;
		:curClassName: classDef:name;
		while([Int is mi: 0], { mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD }, {
				if({ m:name != 'init' }, {
					while([Int is si: 0], { si < m:body:length() }, {
						:checkStatement(stmt: m:body:get(index: si), issues: issues);
						si++;
					});
				});
			});
			if({ m:kind == MemberKind:CLASS }, {
				:checkClass(classDef: m:nestedClass, issues: issues);
			});
			mi++;
		});
		:curClassName: saved;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ cd:name == 'init' }, {
					match(on: cd:target, when: [
						Expression:Ident: local Function(String is tname){
							if({ tname != ':' && tname != :curClassName }, {
								local Int is issueLine: if({ expr:line > 0 }, { expr:line }, { :currentLine });
								issues:push(item: LintIssue:init(
									line: issueLine,
									isWarning: :isWarning(),
									message: "Use constructor shorthand '" . tname . "(...)' instead of '" . tname . ":init(...)'."
								));
							});
						}
					], default: {});
				});
			}
		], default: {});
		:traverseExpression(expr: expr, issues: issues);
	}
}
