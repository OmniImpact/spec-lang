#! Package base:tooling:lint:rules
#! Flags explicit calls to Conditional methods, encouraging the 'as Conditional()' import.

Class of LintRule is EncourageAsConditionalRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'compiler', 'lexer', Keyword]
	];

	local String is currentClass: '';
	local Int is currentLine: 0;

	replace Function is init(){
		currentClass: '';
	}

	replace Function of String is id(){
		return 'encourage-as-conditional';
	}

	replace Function of String is description(){
		return 'Flags qualified calls to Conditional methods, encouraging bare syntax with \'as Conditional()\'.';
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
		local [LintIssue] is localIssues: [];
		checkProgram(program: program, issues: localIssues);
		times localIssues:length() { (Int is ii)
			local LintIssue is iss: localIssues:get(index: ii);
			if { iss:line >= 1 && iss:line <= srcLines:length() } then {
				local String is line: srcLines:get(index: iss:line - 1);
				local Int is pos: line:indexOf(search: 'Conditional:', default: -1);
				if { pos >= 0 } then {
					fixes:push(item: LintFix(
						ruleId: id(),
						title: "Use bare Conditional call instead of 'Conditional:' prefix",
						safe: true,
						edits: [TextEdit(startLine: iss:line, startCol: pos, endLine: iss:line, endCol: pos + 12, newText: '')]
					));
				}
			}
		}
		return fixes;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		currentClass: classDef:name;
		# Exclude Conditional definition itself, compiler-synthesized Enums, and held methods (no instance ':')
		if { currentClass != 'Conditional' && classDef:baseClass != 'Enum' } then {
			times classDef:members:length() { (Int is mi)
				local Member is m: classDef:members:get(index: mi);
				if { m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:HELD) } then {
					times m:body:length() { (Int is si)
						checkStatement(stmt: m:body:get(index: si), issues: issues);
					}
				}
				if { m:kind == MemberKind:CLASS } then {
					checkClass(classDef: m:nestedClass, issues: issues);
				}
			}
		}
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then { currentLine: stmt:line; }
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:Call: local Function(CallData is cd){
				local String is targetName: extractTargetName(target: cd:target);
				if { targetName == 'Conditional' } then {
					local Int is ln: if({ expr:line > 0 }, { expr:line }, { currentLine });
					local String is msg: "Direct call to 'Conditional:{{cd:name}}': import 'as Conditional()' in using and use bare '{{cd:name}}(...)'.";
					issues:push(item: LintIssue(line: ln, isWarning: false, message: msg));
				}
			}
		] default {}

		traverseExpression(expr: expr, issues: issues);
	}
}
