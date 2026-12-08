#! Package base:tooling:lint:rules
#! Encourages Result[T, E] / Task of Result[T, E] (or never-null default: overloads)
#! instead of legacy onError:/onSuccess: callback parameters.

Class of LintRule is PreferResultOverCallbackRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'compiler', 'ast', Parameter]
	];

	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'prefer-result-over-callback';
	}

	replace Function of String is description(){
		return "Promotes Result[T, E] / Task of Result[T, E] over legacy 'onError:' callback APIs.";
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
		local Int is lineNum: 0;
		srcLines:each(action: local Function(String is line){
			lineNum: lineNum + 1;
			local Int is frPos: line:indexOf(search: 'fileRead(', default: -1);
			if { frPos < 0 } then { return; }
			local String is emptyCbs: ', onSuccess: {}, onError: {}';
			local Int is cbPos: line:indexOf(search: emptyCbs, default: -1);
			if { cbPos < 0 } then { return; }
			local Int is closePos: line:indexOfFrom(search: ')', from: cbPos + emptyCbs:length(), default: -1);
			local Int is defPos: line:indexOfFrom(search: ', default: ', from: frPos, default: -1);
			if { closePos > cbPos && defPos > frPos && defPos < cbPos } then {
				local String is pathPart: line:substring(start: frPos + 9, end: defPos);
				local String is defPart: line:substring(start: defPos + 11, end: cbPos);
				local String is repl: "fileReadResult({{pathPart}}):unwrapOr(default: {{defPart}})";
				fixes:push(item: LintFix(
					ruleId: id(),
					title: "Replace empty-callback fileRead with fileReadResult(...):unwrapOr(...)",
					safe: true,
					edits: [TextEdit(startLine: lineNum, startCol: frPos, endLine: lineNum, endCol: closePos + 1, newText: repl)]
				));
			}
		});
		return fixes;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			match m:kind when [
				MemberKind:METHOD: {
					times m:params:length() { (Int is pi)
						local Parameter is p: m:params:get(index: pi);
						if { p:name == 'onError' && p:paramType:name == 'Function' && m:name != 'open' } then {
							local Int is ln: if({ m:line > 0 }, { m:line }, { 1 });
							issues:push(item: LintIssue(
								line: ln,
								isWarning: isWarning(),
								message: "Method '{{m:name}}' declares an 'onError:' callback; prefer returning 'Result[T, E]' or 'Task of Result[T, E]'."
							));
						}
					}
					times m:body:length() { (Int is si)
						checkStatement(stmt: m:body:get(index: si), issues: issues);
					}
				},
				MemberKind:CLASS: {
					checkClass(classDef: m:nestedClass, issues: issues);
				},
				else: {}
			]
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
				local Boolean is isMigratedIo: cd:name == 'fileRead' || cd:name == 'fileWrite'
					|| cd:name == 'fileAppend' || cd:name == 'get' || cd:name == 'post' || cd:name == 'request';
				if { isMigratedIo } then {
					local Boolean is hasOnError: false;
					times cd:args:length() { (Int is ai)
						if { cd:args:get(index: ai):name == 'onError' } then {
							hasOnError: true;
						}
					}
					if { hasOnError } then {
						local Int is ln: if({ expr:line > 0 }, { expr:line }, { currentLine });
						issues:push(item: LintIssue(
							line: ln,
							isWarning: isWarning(),
							message: "Legacy 'onError:' callback on '{{cd:name}}'; prefer a 'Result[T, E]' / 'Task of Result[T, E]' API or a 'default:' overload."
						));
					}
				}
			}
		] default {}
		traverseExpression(expr: expr, issues: issues);
	}
}
