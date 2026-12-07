#! Package base:tooling:lint:rules
#! Permanent lint rule encouraging bare infix notation (`if { ... } { ... } else { ... }`,
#! `while { ... } { ... }`, `repeat 5 { ... }`) when calling an in-scope `as Function`.

Class of LintRule is EncourageInfixNotationRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'compiler', 'lexer', [Lexer, Token, TokenKind, Keyword]],
		['base', 'compiler', 'parser', [InfixRegistry, InfixSignature]],
		['base', 'struct', Map]
	];

	local String is currentClass: '';
	local Int is currentLine: 0;
	local InfixRegistry is registry: InfixRegistry();
	local Map of Boolean is localInfixes: Map();

	replace Function is init(){
		currentClass: '';
		currentLine: 0;
		registry: InfixRegistry();
		localInfixes: Map();
	}

	replace Function of String is id(){
		return 'encourage-infix-notation';
	}

	replace Function of String is description(){
		return 'Encourages bare infix notation when calling in-scope `as Function` methods.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	local Function is collectFileInfixes(ClassInfo is c){
		times(count: c:members:length(), worker: local Function(Int is mi){
			local Member is m: c:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:AS) }, {
				localInfixes:set(key: m:name, value: true);
			});
			if({ m:kind == MemberKind:CLASS }, {
				collectFileInfixes(c: m:nestedClass);
			});
		});
	}

	local Function of [InfixSignature] is lookupInfixSigs(String is name){
		return registry:lookupBuiltinInfix(name: name);
	}

	local Function of Boolean is hasNonContinuationNamedArgs(CallData is cd){
		local Int is ai: 0;
		while({ ai < cd:args:length() }, {
			local String is an: cd:args:get(index: ai):name;
			if({ an != '' }, {
				return true;
			});
			ai: ai + 1;
		});
		return false;
	}

	local Function of String is formatSuggestion(String is name, Int is argCount){
		if({ name == 'if' && argCount == 2 }, { return 'if { ... } { ... }'; });
		if({ name == 'if' && argCount == 3 }, { return 'if { ... } { ... } else { ... }'; });
		if({ name == 'if' && argCount == 4 }, { return 'if { ... } { ... } else { ... } finally { ... }'; });
		if({ name == 'unless' && argCount == 2 }, { return 'unless { ... } { ... }'; });
		if({ name == 'unless' && argCount == 3 }, { return 'unless { ... } { ... } else { ... }'; });
		if({ name == 'while' && argCount == 2 }, { return 'while { ... } { ... }'; });
		if({ name == 'until' && argCount == 2 }, { return 'until { ... } { ... }'; });
		if({ name == 'repeat' && argCount == 2 }, { return 'repeat <count> { ... }'; });
		return "{{name}} ...";
	}

	replace Function is checkProgram(ProgramNode is program, [LintIssue] is issues){
		localInfixes: Map();
		times(count: program:classes:length(), worker: local Function(Int is ci){
			collectFileInfixes(c: program:classes:get(index: ci));
		});
		times(count: program:classes:length(), worker: local Function(Int is ci){
			checkClass(classDef: program:classes:get(index: ci), issues: issues);
		});
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local String is saved: currentClass;
		currentClass: classDef:name;
		if({ currentClass != 'Conditional' && currentClass != 'Loops' && classDef:baseClass != 'Enum' }, {
			times(count: classDef:members:length(), worker: local Function(Int is mi){
				local Member is m: classDef:members:get(index: mi);
				if({ m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:HELD) }, {
					times(count: m:body:length(), worker: local Function(Int is si){
						checkStatement(stmt: m:body:get(index: si), issues: issues);
					});
				});
				if({ m:kind == MemberKind:CLASS }, {
					checkClass(classDef: m:nestedClass, issues: issues);
				});
			});
		});
		currentClass: saved;
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if({ stmt:line > 0 }, {
			currentLine: stmt:line;
		});
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is exprStmt){
				checkTopLevelCall(expr: exprStmt, issues: issues);
			}
		], default: {});
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}

	local Function is checkTopLevelCall(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ !cd:isBareCall || cd:isInfixCall || hasNonContinuationNamedArgs(cd: cd) }, {
					return;
				});
				local [InfixSignature] is sigs: lookupInfixSigs(name: cd:name);
				local Boolean is knownInfix: sigs:length() > 0 || localInfixes:has(key: cd:name);
				if({ !knownInfix }, { return; });
				local Int is argc: cd:args:length();
				# Exempt scoped-vars `while([Int is i: 0], { ... }, { ... })` (3-arg form).
				if({ cd:name == 'while' && argc != 2 }, { return; });
				if({ argc < 1 }, { return; });
				local Int is issLine: if({ expr:line > 0 }, { expr:line }, { currentLine });
				local String is sug: formatSuggestion(name: cd:name, argCount: argc);
				issues:push(item: LintIssue(
					line: issLine,
					isWarning: false,
					message: "Infix 'as Function' '{{cd:name}}(...)' can be written with infix notation: '{{sug}}'."
				));
			}
		], default: {});
	}

	## Produces safe token-level auto-fixes for statement-level `if({ ... }, { ... })`,
	## `if({ ... }, { ... }, { ... })`, `unless({ ... }, { ... })`, and `while({ ... }, { ... })`.
	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		if({ issues:length() == 0 }, { return fixes; });
		local Map[Int, Boolean] is targetLines: Map();
		times(count: issues:length(), worker: local Function(Int is ii){
			targetLines:set(key: issues:get(index: ii):line, value: true);
		});
		local Lexer is lex: Lexer(source: source);
		local [Token] is toks: lex:tokenize();
		local Int is n: toks:length();
		local Int is i: 0;
		while({ i + 2 < n }, {
			local Token is nameTok: toks:get(index: i);
			local String is nm: nameTok:getValue();
			if({ nameTok:getTokenKind() == TokenKind:IDENTIFIER
				&& targetLines:has(key: nameTok:getLine())
				&& (nm == 'if' || nm == 'unless' || nm == 'while' || nm == 'until')
				&& toks:get(index: i + 1):getValue() == '('
				&& toks:get(index: i + 2):getValue() == '{' }, {
				local [Int] is commaIndices: [];
				local Int is depth: 1;
				local Int is bDepth: 0;
				local Int is j: i + 2;
				local Boolean is ok: true;
				while({ j < n && depth > 0 && ok }, {
					local String is vj: toks:get(index: j):getValue();
					if({ vj == '(' }, { depth: depth + 1; });
					if({ vj == ')' }, { depth: depth - 1; });
					if({ vj == '{' }, { bDepth: bDepth + 1; });
					if({ vj == '}' }, { bDepth: bDepth - 1; });
					if({ depth == 1 && bDepth == 0 && vj == ',' }, {
						commaIndices:push(item: j);
					});
					j: j + 1;
				});
				local Int is closeIdx: j - 1;
				local Int is argc: commaIndices:length() + 1;
				local Boolean is trailingSemi: closeIdx + 1 < n && toks:get(index: closeIdx + 1):getValue() == ';';
				if({ depth == 0 && closeIdx > i + 2 && trailingSemi && (argc == 2 || ((nm == 'if' || nm == 'unless') && argc == 3)) }, {
					local Token is openTok: toks:get(index: i + 1);
					local Token is closeTok: toks:get(index: closeIdx);
					local Token is semiTok: toks:get(index: closeIdx + 1);
					local [TextEdit] is edits: [];
					edits:push(item: TextEdit(
						startLine: openTok:getLine(),
						startCol: openTok:getCol() - 1,
						endLine: openTok:getLine(),
						endCol: openTok:getCol(),
						newText: ' '
					));
					local Token is c0: toks:get(index: commaIndices:get(index: 0));
					edits:push(item: TextEdit(
						startLine: c0:getLine(),
						startCol: c0:getCol() - 1,
						endLine: c0:getLine(),
						endCol: c0:getCol(),
						newText: ''
					));
					if({ argc == 3 }, {
						local Token is c1: toks:get(index: commaIndices:get(index: 1));
						edits:push(item: TextEdit(
							startLine: c1:getLine(),
							startCol: c1:getCol() - 1,
							endLine: c1:getLine(),
							endCol: c1:getCol(),
							newText: ' else'
						));
					});
					edits:push(item: TextEdit(
						startLine: closeTok:getLine(),
						startCol: closeTok:getCol() - 1,
						endLine: semiTok:getLine(),
						endCol: semiTok:getCol(),
						newText: ''
					));
					fixes:push(item: LintFix(
						ruleId: id(),
						title: "Convert '{{nm}}(...)' to infix notation",
						safe: true,
						edits: edits
					));
				});
			});
			i: i + 1;
		});
		return fixes;
	}
}
