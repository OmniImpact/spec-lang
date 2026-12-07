#! Package base:tooling:lint:rules
#! Permanent lint rule encouraging bare infix notation (`if { ... } { ... } else { ... }`,
#! `while { ... } { ... }`, `repeat 5 { ... }`, `times n { (Int is i) ... }`) when calling
#! an in-scope `as Function`.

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

	## True when all arguments are positional, OR every named argument matches
	## an overload's formal parameter names in exact declaration order.
	local Function of Boolean is argsMatchInfixOrder(CallData is cd, [InfixSignature] is sigs){
		local Int is argc: cd:args:length();
		local Boolean is allPos: true;
		local Int is ai: 0;
		while({ allPos && ai < argc }, {
			if({ cd:args:get(index: ai):name != '' }, { allPos: false; });
			ai: ai + 1;
		});
		if({ allPos }, { return true; });
		local Int is si: 0;
		while({ si < sigs:length() }, {
			local InfixSignature is sig: sigs:get(index: si);
			if({ argc >= sig:minArity && argc <= sig:maxArity }, {
				local Boolean is ok: true;
				local Int is k: 0;
				while({ ok && k < argc }, {
					local String is an: cd:args:get(index: k):name;
					if({ an != '' && (k >= sig:paramNames:length() || sig:paramNames:get(index: k) != an) }, {
						ok: false;
					});
					k: k + 1;
				});
				if({ ok }, { return true; });
			});
			si: si + 1;
		});
		return false;
	}

	local Function of String is formatSuggestion(String is name, Int is argCount){
		if({ name == 'if' && argCount == 2 }, { return 'if { ... } then { ... }'; });
		if({ name == 'if' && argCount == 3 }, { return 'if { ... } then { ... } else { ... }'; });
		if({ name == 'if' && argCount == 4 }, { return 'if { ... } then { ... } else { ... } finally { ... }'; });
		if({ name == 'unless' && argCount == 2 }, { return 'unless { ... } then { ... }'; });
		if({ name == 'unless' && argCount == 3 }, { return 'unless { ... } then { ... } else { ... }'; });
		if({ name == 'while' && argCount == 2 }, { return 'while { ... } { ... }'; });
		if({ name == 'until' && argCount == 2 }, { return 'until { ... } { ... }'; });
		if({ name == 'repeat' && argCount == 2 }, { return 'repeat <count> { ... }'; });
		if({ name == 'times' && argCount == 2 }, { return 'times <count> { (Int is i) ... }'; });
		if({ name == 'range' && argCount == 3 }, { return 'range <start> <end> { (Int is i) ... }'; });
		if({ name == 'downto' && argCount == 3 }, { return 'downto <start> <end> { (Int is i) ... }'; });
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
				if({ !cd:isBareCall || cd:isInfixCall }, {
					return;
				});
				local [InfixSignature] is sigs: lookupInfixSigs(name: cd:name);
				local Boolean is knownInfix: sigs:length() > 0 || localInfixes:has(key: cd:name);
				if({ !knownInfix }, { return; });
				if({ !argsMatchInfixOrder(cd: cd, sigs: sigs) }, { return; });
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

	local Function of Boolean is hasTopLevelBinaryOp([Token] is toks, Int is sIdx, Int is eIdx){
		local Int is depth: 0;
		local Int is k: sIdx;
		while({ k <= eIdx }, {
			local Token is t: toks:get(index: k);
			local String is v: t:getValue();
			if({ v == '(' || v == '[' || v == '{' }, {
				depth: depth + 1;
			}, {
				if({ v == ')' || v == ']' || v == '}' }, {
					depth: depth - 1;
				}, {
					if({ depth == 0 }, {
						if({ v == '+' || v == '-' || v == '*' || v == '/' || v == '%'
							|| v == '<<' || v == '>>' || v == '.' || v == '<' || v == '<='
							|| v == '>' || v == '>=' || v == '==' || v == '!=' || v == '&'
							|| v == '^' || v == '|' || v == '&&' || v == '||'
							|| v == 'is' || v == 'as' }, {
							return true;
						});
					});
				});
			});
			k: k + 1;
		});
		return false;
	}

	local Function of Boolean is isAlreadyGrouped([Token] is toks, Int is sIdx, Int is eIdx){
		if({ sIdx >= eIdx || toks:get(index: sIdx):getValue() != '(' || toks:get(index: eIdx):getValue() != ')' }, {
			return false;
		});
		local Int is depth: 0;
		local Int is k: sIdx;
		while({ k <= eIdx }, {
			local String is v: toks:get(index: k):getValue();
			if({ v == '(' }, { depth: depth + 1; });
			if({ v == ')' }, {
				depth: depth - 1;
				if({ depth == 0 && k < eIdx }, { return false; });
			});
			k: k + 1;
		});
		return depth == 0;
	}

	local Function of String is extractSlice(Array of String is srcLines, Token is fromTok, Token is toTok){
		local Int is l1: fromTok:getLine();
		local Int is l2: toTok:getLine();
		local Int is c1: fromTok:getCol() - 1;
		local Int is c2: toTok:getCol() - 1 + toTok:getValue():length();
		if({ l1 == l2 && l1 >= 1 && l1 <= srcLines:length() }, {
			local String is ln: srcLines:get(index: l1 - 1, default: '');
			return ln:substring(start: c1, end: c2);
		});
		return '';
	}

	## Produces safe token-level auto-fixes for statement-level `if`, `unless`,
	## `while`, `until`, `repeat`, `times`, `range`, and `downto` calls (both
	## positional and declaration-order named args, single-line and multi-line,
	## converting `[local] Function(params){ ... }` workers to `{ (params) ... }`).
	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		if({ issues:length() == 0 }, { return fixes; });
		local Map[Int, Boolean] is targetLineSet: Map();
		times(count: issues:length(), worker: local Function(Int is ii){
			targetLineSet:set(key: issues:get(index: ii):line, value: true);
		});
		local Array of String is srcLines: source:lines();
		local Lexer is lex: Lexer(source: source);
		local [Token] is toks: lex:tokenize();
		local Int is n: toks:length();
		local Int is i: 0;
		while({ i + 2 < n }, {
			local Token is nameTok: toks:get(index: i);
			local String is nm: nameTok:getValue();
			local [InfixSignature] is sigs: lookupInfixSigs(name: nm);
			if({ nameTok:getTokenKind() == TokenKind:IDENTIFIER
				&& targetLineSet:has(key: nameTok:getLine())
				&& sigs:length() > 0
				&& (nm == 'if' || nm == 'unless' || nm == 'while' || nm == 'until'
					|| nm == 'repeat' || nm == 'times' || nm == 'range' || nm == 'downto')
				&& toks:get(index: i + 1):getValue() == '(' }, {
				local [Int] is argStarts: [i + 2];
				local [Int] is argEnds: [];
				local Int is depth: 1;
				local Int is bDepth: 0;
				local Int is brDepth: 0;
				local Int is j: i + 2;
				while({ j < n && depth > 0 }, {
					local Token is tj: toks:get(index: j);
					if({ tj:getTokenKind() == TokenKind:SYMBOL }, {
						local String is vj: tj:getValue();
						if({ vj == '(' }, { depth: depth + 1; });
						if({ vj == ')' }, { depth: depth - 1; });
						if({ vj == '{' }, { bDepth: bDepth + 1; });
						if({ vj == '}' }, { bDepth: bDepth - 1; });
						if({ vj == '[' }, { brDepth: brDepth + 1; });
						if({ vj == ']' }, { brDepth: brDepth - 1; });
						if({ depth == 1 && bDepth == 0 && brDepth == 0 && vj == ',' }, {
							argEnds:push(item: j - 1);
							argStarts:push(item: j + 1);
						});
					});
					j: j + 1;
				});
				local Int is closeIdx: j - 1;
				local Boolean is trailingSemi: closeIdx + 1 < n && toks:get(index: closeIdx + 1):getValue() == ';';
				if({ depth == 0 && closeIdx > i + 2 && trailingSemi }, {
					argEnds:push(item: closeIdx - 1);
					local Int is argc: argStarts:length();
					# Find matching signature for argc.
					local Int is matchSigIdx: -1;
					local Int is si: 0;
					while({ matchSigIdx < 0 && si < sigs:length() }, {
						local InfixSignature is candSig: sigs:get(index: si);
						if({ argc >= candSig:minArity && argc <= candSig:maxArity }, {
							matchSigIdx: si;
						});
						si: si + 1;
					});
					if({ matchSigIdx >= 0 }, {
						local InfixSignature is sig: sigs:get(index: matchSigIdx);
						local [Int] is valStarts: [];
						local [Boolean] is wrapParens: [];
						local Boolean is canRewrite: true;
						local Int is nameLine: nameTok:getLine();
						local Int is nameTabs: if({ nameLine >= 1 && nameLine <= srcLines:length() }, {
							srcLines:get(index: nameLine - 1, default: ''):countLeading(search: "\t")
						}, { 0 });

						local Int is k: 0;
						while({ canRewrite && k < argc }, {
							local Int is aStart: argStarts:get(index: k);
							local Int is aEnd: argEnds:get(index: k);
							if({ aStart > aEnd }, {
								canRewrite: false;
							}, {
								local Int is vStart: aStart;
								# Strip matching declaration-order named-arg label `paramName:`.
								if({ aStart + 2 <= aEnd
									&& toks:get(index: aStart):getTokenKind() == TokenKind:IDENTIFIER
									&& toks:get(index: aStart + 1):getValue() == ':'
									&& k < sig:paramNames:length()
									&& toks:get(index: aStart):getValue() == sig:paramNames:get(index: k) }, {
									vStart: aStart + 2;
								});
								valStarts:push(item: vStart);
								local Boolean is expectsFn: k < sig:paramIsFunction:length() && sig:paramIsFunction:get(index: k);
								if({ expectsFn }, {
									wrapParens:push(item: false);
									local Token is endTok: toks:get(index: aEnd);
									if({ endTok:getValue() == '}' && endTok:getLine() != nameLine }, {
										local Int is closeLine: endTok:getLine();
										local Int is closeTabs: if({ closeLine >= 1 && closeLine <= srcLines:length() }, {
											srcLines:get(index: closeLine - 1, default: ''):countLeading(search: "\t")
										}, { 0 });
										# Keep closing-brace alignment clean: skip if block closer is indented deeper than call line.
										if({ closeTabs != nameTabs }, {
											canRewrite: false;
										});
									});
								}, {
									local Boolean is needsP: hasTopLevelBinaryOp(toks: toks, sIdx: vStart, eIdx: aEnd)
										&& !isAlreadyGrouped(toks: toks, sIdx: vStart, eIdx: aEnd);
									wrapParens:push(item: needsP);
								});
							});
							k: k + 1;
						});

						if({ canRewrite }, {
							local [TextEdit] is edits: [];
							local Token is openTok: toks:get(index: i + 1);
							local Token is v0Tok: toks:get(index: valStarts:get(index: 0));
							local String is openRep: if({ wrapParens:get(index: 0) }, { ' (' }, { ' ' });
							edits:push(item: TextEdit(
								startLine: openTok:getLine(),
								startCol: openTok:getCol() - 1,
								endLine: v0Tok:getLine(),
								endCol: v0Tok:getCol() - 1,
								newText: openRep
							));

							local Int is ak: 0;
							while({ ak < argc }, {
								local Int is vs: valStarts:get(index: ak);
								local Int is ae: argEnds:get(index: ak);
								local Boolean is isFnSlot: ak < sig:paramIsFunction:length() && sig:paramIsFunction:get(index: ak);

								# Convert `[local] Function [of Ret] (params){ ... }` -> `{ (params)[ of Ret] ... }`.
								if({ isFnSlot }, {
									local Int is fnIdx: vs;
									if({ fnIdx <= ae && toks:get(index: fnIdx):getValue() == 'local' }, {
										fnIdx: fnIdx + 1;
									});
									if({ fnIdx + 2 <= ae && toks:get(index: fnIdx):getValue() == 'Function' }, {
										local Int is pOpen: fnIdx + 1;
										local Int is retStart: -1;
										local Int is retEnd: -1;
										if({ pOpen <= ae && toks:get(index: pOpen):getValue() == 'of' }, {
											retStart: pOpen;
											while({ pOpen <= ae && toks:get(index: pOpen):getValue() != '(' }, {
												pOpen: pOpen + 1;
											});
											retEnd: pOpen - 1;
										});
										if({ pOpen <= ae && toks:get(index: pOpen):getValue() == '(' }, {
											local Int is pClose: pOpen + 1;
											local Int is pD: 1;
											while({ pClose <= ae && pD > 0 }, {
												local String is pv: toks:get(index: pClose):getValue();
												if({ pv == '(' }, { pD: pD + 1; });
												if({ pv == ')' }, { pD: pD - 1; });
												pClose: pClose + 1;
											});
											pClose: pClose - 1;
											if({ pD == 0 && pClose + 1 <= ae && toks:get(index: pClose + 1):getValue() == '{' }, {
												local String is paramTxt: if({ pClose > pOpen + 1 }, {
													extractSlice(srcLines: srcLines, fromTok: toks:get(index: pOpen), toTok: toks:get(index: pClose))
												}, { '' });
												local String is retTxt: if({ retStart >= 0 && retEnd >= retStart }, {
													extractSlice(srcLines: srcLines, fromTok: toks:get(index: retStart), toTok: toks:get(index: retEnd))
												}, { '' });
												local Token is startFnTok: toks:get(index: vs);
												local Token is braceTok: toks:get(index: pClose + 1);
												local String is hdrRep: '{';
												if({ paramTxt != '' }, {
													hdrRep: "{ {{paramTxt}}";
													if({ retTxt != '' }, {
														hdrRep: "{{hdrRep}} {{retTxt}}";
													});
												});
												if({ paramTxt == '' || paramTxt != '' }, {
													if({ paramTxt != '' || retTxt == '' }, {
														edits:push(item: TextEdit(
															startLine: startFnTok:getLine(),
															startCol: startFnTok:getCol() - 1,
															endLine: braceTok:getLine(),
															endCol: braceTok:getCol(),
															newText: hdrRep
														));
													});
												});
											});
										});
									});
								});

								if({ ak + 1 < argc }, {
									local Token is prevEndTok: toks:get(index: ae);
									local Token is nextStartTok: toks:get(index: valStarts:get(index: ak + 1));
									local String is sep: ' ';
									if({ (nm == 'if' || nm == 'unless') && ak + 1 == 1 }, {
										sep: ' then ';
									}, {
										if({ (nm == 'if' || nm == 'unless') && ak + 1 == 2 }, {
											sep: ' else ';
										}, {
											if({ nm == 'if' && ak + 1 == 3 }, {
												sep: ' finally ';
											});
										});
									});
									local String is pre: if({ wrapParens:get(index: ak) }, { ')' }, { '' });
									local String is post: if({ wrapParens:get(index: ak + 1) }, { '(' }, { '' });
									edits:push(item: TextEdit(
										startLine: prevEndTok:getLine(),
										startCol: prevEndTok:getCol() - 1 + prevEndTok:getValue():length(),
										endLine: nextStartTok:getLine(),
										endCol: nextStartTok:getCol() - 1,
										newText: "{{pre}}{{sep}}{{post}}"
									));
								});
								ak: ak + 1;
							});

							local Token is lastArgEndTok: toks:get(index: argEnds:get(index: argc - 1));
							local Token is closeTok: toks:get(index: closeIdx);
							local Token is semiTok: toks:get(index: closeIdx + 1);
							local Boolean is lastIsBlock: lastArgEndTok:getValue() == '}';
							local String is tailClose: if({ wrapParens:get(index: argc - 1) }, { ')' }, { '' });
							local Boolean is isExprPos: i > 0 && (toks:get(index: i - 1):getValue() == 'return' || toks:get(index: i - 1):getValue() == ':');
							if({ lastIsBlock && !isExprPos }, {
								edits:push(item: TextEdit(
									startLine: lastArgEndTok:getLine(),
									startCol: lastArgEndTok:getCol() - 1 + lastArgEndTok:getValue():length(),
									endLine: semiTok:getLine(),
									endCol: semiTok:getCol(),
									newText: ''
								));
							}, {
								edits:push(item: TextEdit(
									startLine: lastArgEndTok:getLine(),
									startCol: lastArgEndTok:getCol() - 1 + lastArgEndTok:getValue():length(),
									endLine: closeTok:getLine(),
									endCol: closeTok:getCol(),
									newText: tailClose
								));
							});

							fixes:push(item: LintFix(
								ruleId: id(),
								title: "Convert '{{nm}}(...)' to infix notation",
								safe: true,
								edits: edits
							));
						});
					});
				});
			});
			i: i + 1;
		});
		return fixes;
	}
}
