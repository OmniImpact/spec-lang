#! Package base:tooling:lint:rules
#! Suggests `ClassName(...)` shorthand instead of explicit `ClassName:init(...)`.

Class of LintRule is InitShorthandRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', Parameter],
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [LintRule, SourceMasker]]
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
		local SourceMasker is masker: ();
		times srcLines:length() { (Int is i)
			maskedLines:push(item: masker:maskLine(line: srcLines:get(index: i)));
		}

		local Int is ii: 0;
		while { ii < issues:length() } {
			local LintIssue is iss: issues:get(index: ii);
			if { iss:line >= 1 && iss:line <= maskedLines:length() } then {
				local String is mline: maskedLines:get(index: iss:line - 1);
				local Int is idx: mline:indexOf(search: ':init(', default: -1);
				if { idx > 0 } then {
					fixes:push(item: LintFix(
						ruleId: id(),
						title: 'Use constructor shorthand',
						safe: true,
						edits: [TextEdit(startLine: iss:line, startCol: idx, endLine: iss:line, endCol: idx + 5, newText: '')]
					));
				}
			}
			ii++;
		}
		return fixes;
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then {
			currentLine: stmt:line;
		}
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local String is saved: curClassName;
		curClassName: classDef:name;
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:hasInit } then {
				if { classDef:baseClass != 'Enum' } then {
					local Int is prevLine: currentLine;
					if { m:line > 0 } then { currentLine: m:line; }
					checkExpression(expr: m:initExpr, issues: issues);
					currentLine: prevLine;
				}
			}
			if { m:kind == MemberKind:METHOD } then {
				local Int is pi: 0;
				while { pi < m:params:length() } {
					local Parameter is p: m:params:get(index: pi);
					if { p:hasDefault } then {
						local Int is prevLine: currentLine;
						if { m:line > 0 } then { currentLine: m:line; }
						checkExpression(expr: p:defaultExpr, issues: issues);
						currentLine: prevLine;
					}
					pi++;
				}
				local Int is si: 0;
				while { si < m:body:length() } {
					checkStatement(stmt: m:body:get(index: si), issues: issues);
					si++;
				}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		}
		curClassName: saved;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { !cd:isImplicitCtor && cd:name == 'init' } then {
					match cd:target when [
						Expression:Ident: local Function(String is tname){
							if { tname != ':' && tname != curClassName } then {
								local Int is issueLine: if({ expr:line > 0 }, { expr:line }, { currentLine });
								issues:push(item: LintIssue(
									line: issueLine,
									isWarning: isWarning(),
									message: "Use constructor shorthand '{{tname}}(...)' instead of '{{tname}}:init(...)'."
								));
							}
						}
					] default {}
				}
			}
		] default {}
		traverseExpression(expr: expr, issues: issues);
	}
}
