#! Package base:compiler:parser
#! Recursive-descent expression parser (precedence climbing, unary/postfix/primary,
#! function blocks, array/map literals, and declaration lists).

Class is ExprParser{
	replace [String] is namespace: ['base', 'compiler', 'parser'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', [Token, TokenKind, Keyword, Punctuation, Operator]],
		['base', 'compiler', 'ast', [Type, Expression, CallData, Statement, Parameter, NamedArg, ClassInfo, Member, MemberKind]],
		['base', 'compiler', [ErrorText, WellKnown]],
		['base', 'compiler', 'parser', [Parser, PrecedenceLevel, InfixSignature]],
		['base', 'struct', Array]
	];

	Parser is parser;
	local WellKnown is names: ();
	local ErrorText is errText: ();
	local Boolean is inInfixArg: false;

	replace Function is init(Parser is parser){
		:parser: parser;
		inInfixArg: false;
	}

	## Parses one full expression (entry at the loosest precedence).
	##
	## @return: The expression node.
	Function of Expression is parseExpression(){
		return parseLevel(level: PrecedenceLevel:LOGICAL_OR);
	}

	## Parses one binary precedence level via the parameterized fold loop.
	##
	## @param level: The level to fold.
	## @return: The folded expression.
	Function of Expression is parseLevel(PrecedenceLevel is level){
		return match(on: level, when: [
			PrecedenceLevel:MULTIPLICATIVE: { foldBinary(ops: Array(['*', '/', '%']), next: PrecedenceLevel:NONE) },
			PrecedenceLevel:ADDITIVE: { foldBinary(ops: Array(['+', '-']), next: PrecedenceLevel:MULTIPLICATIVE) },
			PrecedenceLevel:SHIFT: { foldBinary(ops: Array(['<<', '>>']), next: PrecedenceLevel:ADDITIVE) },
			PrecedenceLevel:CONCAT: { foldBinary(ops: Array(['.']), next: PrecedenceLevel:SHIFT) },
			PrecedenceLevel:RELATIONAL: { foldBinary(ops: Array(['<', '<=', '>', '>=']), next: PrecedenceLevel:CONCAT) },
			PrecedenceLevel:EQUALITY: { foldBinary(ops: Array(['==', '!=', 'is']), next: PrecedenceLevel:RELATIONAL) },
			PrecedenceLevel:BIT_AND: { foldBinary(ops: Array(['&']), next: PrecedenceLevel:EQUALITY) },
			PrecedenceLevel:BIT_XOR: { foldBinary(ops: Array(['^']), next: PrecedenceLevel:BIT_AND) },
			PrecedenceLevel:BIT_OR: { foldBinary(ops: Array(['|']), next: PrecedenceLevel:BIT_XOR) },
			PrecedenceLevel:LOGICAL_AND: { foldBinary(ops: Array(['&&']), next: PrecedenceLevel:BIT_OR) },
			PrecedenceLevel:LOGICAL_OR: { foldBinary(ops: Array(['||']), next: PrecedenceLevel:LOGICAL_AND) },
			PrecedenceLevel:NONE: { parseUnary() }
		]);
	}

	## Folds one level: parse the next-lower level for the left operand,
	## then run [BinaryFoldLoop] over the operator set.
	##
	## @param ops: This level's operator lexemes.
	## @param next: The next-lower level (NONE descends to unary).
	## @return: The folded expression.
	Function of Expression is foldBinary(Array of String is ops, PrecedenceLevel is next){
		local Expression is left: Expression:Unknown;
		if { next == PrecedenceLevel:NONE } then {
			left: parseUnary();
		} else {
			left: parseLevel(level: next);
		}
		while { ops:indexOf(search: parser:peek():getValue(), default: -1) >= 0 } {
			local Token is opTok: parser:advance();
			local String is op: opTok:getValue();
			local Expression is right: Expression:Unknown;
			if { next == PrecedenceLevel:NONE } then {
				right: parseUnary();
			} else {
				right: parseLevel(level: next);
			}
			# Real-syntax binaries carry the operator token's line —
			# lint rules key source lines off it. The template-string
			# desugar's synthetic concat chains stay line-0 (exempt).
			local Expression is bin: Expression:Binary(op: op, left: left, right: right);
			bin:setLine(line: opTok:getLine(), col: opTok:getCol(), length: op:length());
			left: bin;
		}
		return left;
	}

	## Parses unary operators (~, -, !) or descends to casts.
	##
	## @return: The expression node.
	Function of Expression is parseUnary(){
		local String is op: match(when: [
			{ parser:checkSymbol(value: '++') }: { '++' },
			{ parser:checkSymbol(value: '--') }: { '--' },
			{ parser:checkSymbol(value: '~') }: { '~' },
			{ parser:checkSymbol(value: '-') }: { '-' },
			{ parser:checkSymbol(value: '!') }: { '!' },
			else: { '' }
		]);
		if { op == '' } then {
			return parseAs();
		}
		local Token is uTok: parser:advance();
		local Expression is expr: parseUnary();
		return Expression:Unary(op: op, operand: expr):setLine(line: uTok:getLine(), col: uTok:getCol(), length: uTok:getValue():length());
	}

	## Parses the instance-import form `as ClassName(args)` — a using-entry
	## terminator (§2.1). Arguments must be direct literal
	## values (E1); parentheses are required so the form can
	## never be confused with the postfix cast.
	##
	## @return: The USING_AS expression node.
	Function of Expression is parseUsingAs(){
		parser:advance();
		local Token is clsTok: parser:peek();
		if { clsTok:getTokenKind() != TokenKind:IDENTIFIER } then {
			parser:addError(tok: clsTok, message: errText:errUsingAsRequiresClass());
			return Expression:Unknown;
		}
		parser:advance();
		local String is clsName: clsTok:getValue();
		local [NamedArg] is args: [];
		if { parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
			parser:advance();
			if { !parser:checkPunct(p: Punctuation:GROUP_CLOSE) } then {
				args: parser:parseArgs();
				local Int is ai: 0;
				while { ai < args:length() } {
					local NamedArg is arg: args:get(index: ai);
					local Boolean is isLiteral: match(on: arg:value, when: [
						Expression:StringLit: local Function of Boolean(String is value){ return true; },
						Expression:NumberLit: local Function of Boolean(Int is value, String is text){ return true; },
						Expression:FloatLit: local Function of Boolean(String is text){ return true; },
						Expression:BoolLit: local Function of Boolean(Boolean is value){ return true; },
						else: { false }
					]);
					if { !isLiteral } then {
						parser:addError(tok: clsTok, message: errText:errInstanceImportLiteralArgs());
					}
					ai++;
				}
			}
			parser:matchPunct(p: Punctuation:GROUP_CLOSE);
		} else {
			parser:addError(tok: clsTok, message: errText:errInstanceImportParens(target: clsName));
		}
		local String is alias: '';
		if { parser:checkKeyword(kw: Keyword:IS) } then {
			parser:advance();
			local Token is aliasTok: parser:peek();
			if { aliasTok:getTokenKind() != TokenKind:IDENTIFIER } then {
				parser:addError(tok: aliasTok, message: 'Instance-import alias after \'is\' must be an identifier.');
				return Expression:Unknown;
			}
			parser:advance();
			alias: aliasTok:getValue();
		}
		local Expression is node: Expression:UsingAs(className: clsName, args: args);
		node:usingAsAlias: alias;
		return node;
	}

	## Parses a type cast: `value as Target`, `value as Target(width)`, or
	## `value as ParameterizedType` (e.g. `as Map of Any`, `as [String]`).
	## Binding is tighter than every binary operator; chaining
	## (`x as A as B`) is rejected.
	##
	## @return: The expression node.
	Function of Expression is parseAs(){
		local Expression is left: parsePostfix();
		if { parser:checkKeyword(kw: Keyword:AS) } then {
			parser:advance();
			local [Expression] is args: [];
			local String is curVal: parser:peek():getValue();
			local Boolean is isFormat: curVal == 'Hex' || curVal == 'Bin' || curVal == 'Oct';
			local Expression is castExpr: Expression:Unknown;
			if { isFormat } then {
				local Token is targetTok: parser:advance();
				if { parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
					parser:advance();
					if { !parser:checkPunct(p: Punctuation:GROUP_CLOSE) } then {
						args:push(item: parseExpression());
					}
					parser:matchPunct(p: Punctuation:GROUP_CLOSE);
				}
				castExpr: Expression:Cast(inner: left, target: targetTok:getValue(), args: args);
				castExpr:setLine(line: targetTok:getLine(), col: targetTok:getCol(), length: targetTok:getValue():length());
			} else {
				local Token is tStart: parser:peek();
				local Type is castT: parser:parseType();
				if { parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
					parser:advance();
					if { !parser:checkPunct(p: Punctuation:GROUP_CLOSE) } then {
						args:push(item: parseExpression());
					}
					parser:matchPunct(p: Punctuation:GROUP_CLOSE);
				}
				castExpr: Expression:Cast(inner: left, target: castT:name, args: args);
				castExpr:castTargetType: castT;
				castExpr:setLine(line: tStart:getLine(), col: tStart:getCol(), length: castT:name:length());
			}
			if { parser:checkKeyword(kw: Keyword:AS) } then {
				parser:addError(tok: parser:peek(), message: errText:errChainedAsUnsupported());
			}
			return castExpr;
		}
		return left;
	}

	local Function of Boolean is isSelfIdentExpr(Expression is e){
		return match(on: e, when: [
			Expression:Ident: local Function of Boolean(String is nm){ return nm == names:selfIdent(); },
			else: { false }
		]);
	}

	## Returns whether the next token starts a postfix operator or access.
	Function of Boolean is atPostfix(Expression is currentExpr){
		if { parser:checkPunct(p: Punctuation:GROUP_OPEN) || parser:checkPunct(p: Punctuation:BRACKET_OPEN) } then {
			# Inside a bare infix argument (e.g. `range 0 (n - 1)` or `myInfix a [1, 2]`),
			# whitespace before `(` or `[` begins the next infix argument, not a postfix call/index.
			if { inInfixArg && parser:hasWhitespaceBeforeCurrent() } then {
				return false;
			}
			return true;
		}
		if { parser:checkSymbol(value: '++') || parser:checkSymbol(value: '--') } then {
			return true;
		}
		if { parser:checkPunct(p: Punctuation:ACCESSOR) } then {
			# Whitespace after ':' means assignment context, not a path.
			if { parser:hasWhitespaceAfter(offset: 0) } then {
				return false;
			}
			# A newline before ':' starts a new ':selfMethod()' statement after a block `}`,
			# but allows multiline method chaining (`expr\n\t:method(...)`) on unclosed expressions.
			if { !isSelfIdentExpr(e: currentExpr) && parser:isNewLineBeforeCurrent() } then {
				if { parser:prevTokenWasBlockClose() } then {
					return false;
				}
				local Token is afterIdent: parser:peekAhead(offset: 2);
				if { afterIdent:getValue() != Punctuation:GROUP_OPEN:value() } then {
					return false;
				}
			}
			local Token is nextTok: parser:peekAhead(offset: 1);
			return nextTok:getTokenKind() == TokenKind:IDENTIFIER || nextTok:getTokenKind() == TokenKind:KEYWORD || nextTok:getValue() == names:wildcard();
		}
		return false;
	}

	## Parses postfix trailers (calls, indexes, colon-paths) after a
	## primary expression.
	##
	## @return: The expression node.
	Function of Expression is parsePostfix(){
		local Expression is currentExpr: parsePrimary();
		while { atPostfix(currentExpr: currentExpr) } {
			match [
				{ parser:checkPunct(p: Punctuation:GROUP_OPEN) }: {
					parser:advance();
					local [NamedArg] is args: parser:parseArgs();
					parser:matchPunct(p: Punctuation:GROUP_CLOSE);

					local CallData is cd: match(on: currentExpr, when: [
						Expression:Ident: local Function of CallData(String is name){
							if { name == 'Loops' } then {
								return CallData(target: currentExpr, name: 'loop', args: args);
							}
							local CallData is bareCd: (target: Expression:Ident(name: names:selfIdent()), name: name, args: args);
							bareCd:isBareCall: true;
							return bareCd;
						},
						else: {
							CallData(target: currentExpr, name: '', args: args)
						}
					]);
					local Int is baseLine: currentExpr:line;
					local Int is baseCol: currentExpr:col;
					local Int is baseLen: currentExpr:length;
					currentExpr: Expression:Call(call: cd):setLine(line: baseLine, col: baseCol, length: baseLen);
				},
				{ parser:checkPunct(p: Punctuation:BRACKET_OPEN) }: {
					local Token is brTok: parser:advance();
					local Expression is idxExpr: parseExpression();
					parser:matchPunct(p: Punctuation:BRACKET_CLOSE);

					currentExpr: Expression:Index(target: currentExpr, index: idxExpr):setLine(line: brTok:getLine(), col: brTok:getCol(), length: 1);
				},
				{ parser:checkSymbol(value: '++') }: {
					local Token is opTok: parser:advance();
					currentExpr: Expression:Unary(op: 'post++', operand: currentExpr):setLine(line: opTok:getLine(), col: opTok:getCol(), length: 2);
				},
				{ parser:checkSymbol(value: '--') }: {
					local Token is opTok: parser:advance();
					currentExpr: Expression:Unary(op: 'post--', operand: currentExpr):setLine(line: opTok:getLine(), col: opTok:getCol(), length: 2);
				},
				{ parser:checkPunct(p: Punctuation:ACCESSOR) }: {
					parser:advance();
					local Token is mTok: parser:advance();
					local String is method: mTok:getValue();

					if { parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
						parser:advance();
						local [NamedArg] is args: parser:parseArgs();
						parser:matchPunct(p: Punctuation:GROUP_CLOSE);

						currentExpr: Expression:Call(call: CallData(target: currentExpr, name: method, args: args)):setLine(
							line: mTok:getLine(), col: mTok:getCol(), length: method:length()
						);
					} else {
						local Boolean is isPathOrIdent: match(on: currentExpr, when: [
							Expression:Path: local Function of Boolean([String] is segments){ return true; },
							Expression:Ident: local Function of Boolean(String is name){ return true; },
							else: { false }
						]);
						if { !isPathOrIdent } then {
							currentExpr: Expression:FieldAccess(target: currentExpr, fieldName: method):setLine(
								line: mTok:getLine(), col: mTok:getCol(), length: method:length()
							);
						} else {
							local [String] is segs: [];
							match currentExpr when [
								Expression:Path: local Function([String] is segments){
									each segments { (String is s)
										segs:push(item: s);
									}
								},
								Expression:Ident: local Function(String is name){
									segs:push(item: name);
								},
								else: {}
							]
							segs:push(item: method);
							currentExpr: Expression:Path(segments: segs):setLine(
								line: mTok:getLine(), col: mTok:getCol(), length: method:length()
							);
						}
					}
				},
				else: {}
			]
		}
		return currentExpr;
	}

	## Parses a primary expression: literals, identifiers, parenthesized
	## expressions, array/map literals, `when`, inline `if`, and anonymous
	## functions. Template strings desugar here.
	##
	## @return: The expression node.
	Function of Expression is parsePrimary(){
		# Anonymous function: `Function of T is (params) { ... }` or its
		# `local`-prefixed form.
		local Boolean is isAnonFn: false;
		if { parser:checkKeyword(kw: Keyword:LOCAL) && parser:peekAhead(offset: 1):getValue() == names:fnName() } then {
			isAnonFn: true;
		}
		if { parser:peek():getValue() == names:fnName()
			&& (parser:peekAhead(offset: 1):getValue() == Punctuation:GROUP_OPEN:value()
				|| parser:peekAhead(offset: 1):getValue() == Keyword:OF:value()) } then {
			isAnonFn: true;
		}

		if { isAnonFn } then {
			local Token is fnTok: parser:peek();
			if { parser:checkKeyword(kw: Keyword:LOCAL) } then {
				parser:advance();
			}
			parser:advance();
			local Type is returnType: (name: names:voidName());
			if { parser:checkKeyword(kw: Keyword:OF) } then {
				parser:advance();
				returnType: parser:parseType();
			}
			parser:matchPunct(p: Punctuation:GROUP_OPEN);
			local [Parameter] is params: parser:parseParams();
			parser:matchPunct(p: Punctuation:GROUP_CLOSE);
			local [Statement] is body: parser:parseMethodBody(params: params);

			return Expression:AnonFn(returnType: returnType, params: params, body: body):setLine(
				line: fnTok:getLine(), col: fnTok:getCol(), length: fnTok:getValue():length()
			);
		}


		local Token is tok: parser:peek();

		return match(on: tok:getTokenKind(), when: [
			TokenKind:STRING: {
				parser:advance();
				Expression:StringLit(value: tok:getValue()):setLine(line: tok:getLine(), col: tok:getCol(), length: tok:getValue():length() + 2)
			},
			TokenKind:RAWSTRING: {
				parser:advance();
				Expression:StringLit(value: tok:getValue()):setLine(line: tok:getLine(), col: tok:getCol(), length: tok:getValue():length() + 2)
			},
			TokenKind:TEMPLATESTRING: {
				parser:advance();
				local Expression is expE: parser:expandFancyString(raw: tok:getValue(), originTok: tok, depth: parser:getTemplateDepth());
				if { expE:line <= 0 } then { expE:setLine(line: tok:getLine(), col: tok:getCol(), length: tok:getValue():length() + 2); }
				expE
			},
			TokenKind:INT: {
				parser:advance();
				Expression:NumberLit(value: 0, text: tok:getValue()):setLine(line: tok:getLine(), col: tok:getCol(), length: tok:getValue():length())
			},
			TokenKind:FLOAT: {
				parser:advance();
				Expression:FloatLit(text: tok:getValue()):setLine(line: tok:getLine(), col: tok:getCol(), length: tok:getValue():length())
			},
			TokenKind:BOOL: {
				parser:advance();
				Expression:BoolLit(value: tok:getValue() == names:boolTrue()):setLine(line: tok:getLine(), col: tok:getCol(), length: tok:getValue():length())
			},
			TokenKind:IDENTIFIER: {
				local Boolean is wsAfter: parser:hasWhitespaceAfter(offset: 0);
				parser:advance();
				local String is idName: tok:getValue();
				if { idName == 'Class' && (parser:checkKeyword(kw: Keyword:OF) || parser:checkPunct(p: Punctuation:BLOCK_OPEN)) } then {
					return parseAnonClass(startLine: tok:getLine(), startCol: tok:getCol());
				}
				local [InfixSignature] is infixSigs: parser:lookupInfix(name: idName);
				if { infixSigs:length() > 0 && canStartInfixArg(wsAfter: wsAfter) } then {
					return parseInfixCall(name: idName, sigs: infixSigs):setLine(line: tok:getLine(), col: tok:getCol(), length: idName:length());
				}
				Expression:Ident(name: idName):setLine(line: tok:getLine(), col: tok:getCol(), length: idName:length())
			},
			TokenKind:KEYWORD: {
				# Expression-initial `as` is the instance-import form
				# `as ClassName()` (§2.1); `as` never begins any
				# other expression (casts are postfix, scoped regions are
				# statement-initial).
				if { parser:checkKeyword(kw: Keyword:AS) } then {
					return parseUsingAs();
				}
				parser:addError(tok: tok, message: errText:errUnexpectedTokenInExpression(token: tok:getValue()));
				parser:advance();
				Expression:Unknown
			},
			else: {
				if { parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
					if { isParenNormalCall() } then {
						local Int is openLine: tok:getLine();
						parser:advance();
						local [NamedArg] is ctorArgs: [];
						if { !parser:checkPunct(p: Punctuation:GROUP_CLOSE) } then {
							ctorArgs: parser:parseArgs();
						}
						parser:matchPunct(p: Punctuation:GROUP_CLOSE);
						local CallData is cd: (target: Expression:Unknown, name: '', args: ctorArgs);
						cd:isImplicitCtor: true;
						return Expression:Call(call: cd):setLine(line: openLine);
					}
					parser:advance();
					local Expression is inner: parseExpression();
					parser:matchPunct(p: Punctuation:GROUP_CLOSE);
					inner:parenthesized: true;
					return inner;
				}

				if { parser:checkPunct(p: Punctuation:BRACKET_OPEN) } then {
					return parseArrayOrMap();
				}

				if { parser:checkPunct(p: Punctuation:BLOCK_OPEN) } then {
					return parseFunctionBlock();
				}

				if { parser:checkPunct(p: Punctuation:ACCESSOR) } then {
					local Token is nextTok: parser:peekAhead(offset: 1);
					local Boolean is isMemberStart: !parser:hasWhitespaceAfter(offset: 0)
						&& (nextTok:getTokenKind() == TokenKind:IDENTIFIER
							|| nextTok:getTokenKind() == TokenKind:KEYWORD
							|| nextTok:getValue() == names:wildcard());
					if { !isMemberStart } then {
						parser:advance();
					}
					return Expression:Ident(name: names:selfIdent());
				}

				parser:addError(tok: tok, message: errText:errUnexpectedTokenInExpression(token: tok:getValue()));
				parser:advance();
				Expression:Unknown
			}
		]);
	}

	## Returns true when the parenthesized group starting at offset 0 looks like
	## a normal function call argument list (empty `()`, multi-arg `(a, b)`, or
	## named-arg `(k: v)`) rather than a single grouped expression `(a - b)`.
	local Function of Boolean is isParenNormalCall(){
		if { parser:peekAhead(offset: 1):getValue() == ')' } then {
			return true;
		}
		local Int is depth: 0;
		local Int is off: 0;
		while { true } {
			local Token is t: parser:peekAhead(offset: off);
			local String is v: t:getValue();
			if { t:getTokenKind() == TokenKind:EOF } then { return true; }
			if { v == '(' || v == '[' || v == '{' } then {
				depth: depth + 1;
			} else {
				if { v == ')' || v == ']' || v == '}' } then {
					depth: depth - 1;
					if { depth == 0 } then {
						return false;
					}
				} else {
					if { depth == 1 } then {
						if { v == ',' } then { return true; }
						if { v == ':' && parser:hasWhitespaceAfter(offset: off) && off >= 2 } then {
							local TokenKind is pk: parser:peekAhead(offset: off - 1):getTokenKind();
							if { pk == TokenKind:IDENTIFIER || pk == TokenKind:KEYWORD } then {
								return true;
							}
						}
					}
				}
			}
			off: off + 1;
		}
		return false;
	}

	## Returns true when the current token can begin a bare `as Function` infix
	## argument (never hijacking normal `foo(...)`, binary ops, `:`, or terminators).
	local Function of Boolean is canStartInfixArg(Boolean is wsAfter){
		local Token is nxt: parser:peek();
		local TokenKind is k: nxt:getTokenKind();
		if { k == TokenKind:INT || k == TokenKind:FLOAT || k == TokenKind:STRING
			|| k == TokenKind:RAWSTRING || k == TokenKind:TEMPLATESTRING
			|| k == TokenKind:BOOL || k == TokenKind:IDENTIFIER } then {
			return true;
		}
		if { parser:checkPunct(p: Punctuation:BLOCK_OPEN) } then {
			return true;
		}
		if { parser:checkPunct(p: Punctuation:BRACKET_OPEN) } then {
			return wsAfter;
		}
		if { parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
			return wsAfter && !isParenNormalCall();
		}
		if { parser:checkPunct(p: Punctuation:ACCESSOR) } then {
			return wsAfter && !parser:hasWhitespaceAfter(offset: 0);
		}
		if { parser:checkSymbol(value: '!') || parser:checkSymbol(value: '~') } then {
			return true;
		}
		if { parser:checkKeyword(kw: Keyword:LOCAL) && parser:peekAhead(offset: 1):getValue() == names:fnName() } then {
			return true;
		}
		return false;
	}

	local Function of Boolean is isContinuationLabel(String is label, Int is argIdx, [InfixSignature] is sigs){
		local Int is si: 0;
		while { si < sigs:length() } {
			local InfixSignature is sig: sigs:get(index: si);
			if { argIdx < sig:paramNames:length() && sig:paramNames:get(index: argIdx) == label } then {
				return true;
			}
			si++;
		}
		return false;
	}

	local Function of Boolean is paramExpectsFunction(Int is argIdx, [InfixSignature] is sigs){
		local Int is si: 0;
		while { si < sigs:length() } {
			local InfixSignature is sig: sigs:get(index: si);
			if { argIdx < sig:paramIsFunction:length() && sig:paramIsFunction:get(index: argIdx) } then {
				return true;
			}
			si++;
		}
		return false;
	}

	local Function of Boolean is exprEndsWithBlock(Expression is e){
		return match(on: e, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
			Expression:MapLit: local Function of Boolean([Expression] is _ks, [Expression] is _vs){ return true; },
			Expression:Call: local Function of Boolean(CallData is cd){ return cd:endedWithBlock; },
			else: { false }
		]);
	}

	## Parses a bare `as Function` infix call (e.g. `if { a < b } { ... } else { ... }`,
	## `repeat 5 { ... }`), producing the exact same [Expression:Call] AST node as a
	## standard parenthesized call.
	local Function of Expression is parseInfixCall(String is name, [InfixSignature] is sigs){
		local Int is baseArity: sigs:get(index: 0):minArity;
		local Int is maxArity: sigs:get(index: 0):maxArity;
		local Int is si: 1;
		while { si < sigs:length() } {
			local InfixSignature is s: sigs:get(index: si);
			if { s:minArity < baseArity } then { baseArity: s:minArity; }
			if { s:maxArity > maxArity } then { maxArity: s:maxArity; }
			si++;
		}
		if { baseArity <= 0 } then {
			return Expression:Ident(name: name);
		}

		local [NamedArg] is args: [];
		local Boolean is lastWasBlock: false;
		local Int is argIdx: 0;
		while { argIdx < baseArity } {
			# Allow optional parameter-name continuation label before block args (e.g. `attempt { ... } rescue { ... }`).
			if { argIdx >= 1 && parser:peek():getTokenKind() == TokenKind:IDENTIFIER } then {
				local String is lbl: parser:peek():getValue();
				local String is nextVal: parser:peekAhead(offset: 1):getValue();
				if { isContinuationLabel(label: lbl, argIdx: argIdx, sigs: sigs)
					&& (nextVal == '{' || nextVal == '[') } then {
					parser:advance();
				}
			}
			local Boolean is prevInInfix: inInfixArg;
			inInfixArg: true;
			local Expression is argExpr: parseExpression();
			inInfixArg: prevInInfix;
			lastWasBlock: exprEndsWithBlock(e: argExpr);
			args:push(item: NamedArg(name: '', value: argExpr));
			argIdx: argIdx + 1;
		}

		# Trailing continuation labels for higher-arity overloads (e.g. `else { ... }`,
		# `else if { ... } { ... }`, `finally { ... }`).
		local Boolean is moreCont: true;
		while { moreCont && argIdx < maxArity } {
			local Token is cur: parser:peek();
			if { cur:getTokenKind() == TokenKind:IDENTIFIER
				&& isContinuationLabel(label: cur:getValue(), argIdx: argIdx, sigs: sigs) } then {
				local Token is afterLbl: parser:peekAhead(offset: 1);
				local Boolean is isBlockOrInfix: afterLbl:getValue() == '{' || afterLbl:getValue() == '['
					|| (afterLbl:getTokenKind() == TokenKind:IDENTIFIER && parser:lookupInfix(name: afterLbl:getValue()):length() > 0);
				if { isBlockOrInfix } then {
					parser:advance();
					local Expression is contExpr: parseExpression();
					local Boolean is contBlock: exprEndsWithBlock(e: contExpr);
					if { paramExpectsFunction(argIdx: argIdx, sigs: sigs) } then {
						local Boolean is isAnon: match(on: contExpr, when: [
							Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
							else: { false }
						]);
						if { !isAnon } then {
							local Statement is wrapStmt: Statement:Expr(exprStmt: contExpr);
							contExpr: Expression:AnonFn(returnType: Type(name: names:voidName()), params: [], body: [wrapStmt]);
						}
					}
					lastWasBlock: contBlock;
					args:push(item: NamedArg(name: '', value: contExpr));
					argIdx: argIdx + 1;
				} else {
					moreCont: false;
				}
			} else {
				moreCont: false;
			}
		}

		local CallData is bareCd: (target: Expression:Ident(name: names:selfIdent()), name: name, args: args);
		bareCd:isBareCall: true;
		bareCd:isInfixCall: true;
		bareCd:endedWithBlock: lastWasBlock;
		return Expression:Call(call: bareCd);
	}

	## Parses an anonymous isolated class expression:
	## `Class [of Parent1, Parent2] { [(Type is field: expr, ...)] member* }`
	local Function of Expression is parseAnonClass(Int is startLine, Int is startCol){
		local [String] is baseClasses: [];
		local [Type] is baseTypeNodes: [];
		if { parser:checkKeyword(kw: Keyword:OF) } then {
			parser:advance();
			local Boolean is keepGoing: true;
			while { keepGoing && !parser:checkPunct(p: Punctuation:BLOCK_OPEN) && !parser:check(kind: TokenKind:EOF, value: '') } {
				local Type is bt: parser:parseSingleType();
				baseTypeNodes:push(item: bt);
				baseClasses:push(item: bt:name);
				if { parser:checkPunct(p: Punctuation:SEPARATOR) } then {
					parser:advance();
				} else {
					keepGoing: false;
				}
			}
		}
		parser:matchPunct(p: Punctuation:BLOCK_OPEN);
		local [Member] is members: [];
		local [NamedArg] is inputArgs: [];
		local [Parameter] is initParams: [];
		local [Statement] is initBody: [];
		if { parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
			parser:advance();
			local Boolean is moreInputs: true;
			while { moreInputs && !parser:checkPunct(p: Punctuation:GROUP_CLOSE) && !parser:check(kind: TokenKind:EOF, value: '') } {
				local Int is inLine: parser:peek():getLine();
				local Type is fType: parser:parseType();
				parser:matchKeyword(kw: Keyword:IS);
				local Token is nameTok: parser:advance();
				local String is fName: nameTok:getValue();
				parser:matchPunct(p: Punctuation:ASSIGN);
				local Expression is initExpr: parseExpression();
				local Member is fMem: (kind: MemberKind:FIELD);
				fMem:name: fName;
				fMem:memberType: fType;
				fMem:modifiers: [Keyword:LOCAL:value()];
				fMem:line: inLine;
				fMem:sourceFile: parser:sourceFile;
				members:push(item: fMem);
				initParams:push(item: Parameter(name: fName, paramType: fType));
				local Statement is asg: Statement:Assign(
					assignTarget: Expression:Path(segments: [':', fName]):setLine(line: inLine),
					assignValue: Expression:Ident(name: fName):setLine(line: inLine)
				);
				asg:setLine(line: inLine);
				initBody:push(item: asg);
				inputArgs:push(item: NamedArg(name: fName, value: initExpr));
				if { parser:checkPunct(p: Punctuation:SEPARATOR) } then {
					parser:advance();
				} else {
					moreInputs: false;
				}
			}
			parser:matchPunct(p: Punctuation:GROUP_CLOSE);
		}
		if { initParams:length() > 0 } then {
			local Member is initMem: (kind: MemberKind:METHOD);
			initMem:name: 'init';
			initMem:memberType: Type(name: 'Void');
			initMem:modifiers: [Keyword:REPLACE:value()];
			initMem:params: initParams;
			initMem:body: initBody;
			initMem:line: startLine;
			initMem:sourceFile: parser:sourceFile;
			members:push(item: initMem);
		}
		while { !parser:checkPunct(p: Punctuation:BLOCK_CLOSE) && !parser:check(kind: TokenKind:EOF, value: '') } {
			members:push(item: parser:parseMember());
		}
		parser:matchPunct(p: Punctuation:BLOCK_CLOSE);
		local String is synthName: "__Anon_{{startLine}}_{{startCol}}";
		local ClassInfo is anonCls: (name: synthName, baseClass: '', members: members);
		anonCls:declKind: 'Class';
		anonCls:isAnonymous: true;
		anonCls:setLine(line: startLine);
		anonCls:setSourceFile(file: parser:sourceFile);
		anonCls:withBaseClasses(name: synthName, baseClasses: baseClasses, members: members);
		anonCls:baseTypeNodes: baseTypeNodes;
		return Expression:AnonClass(cls: anonCls, inputArgs: inputArgs):setLine(line: startLine);
	}

	## Parses a function block shorthand `{ ... }` as an anonymous function.
	## Statements built here carry their source line: the shorthand bodies
	## are where user code actually lives (loop/branch arms), and both the
	## checker's diagnostics and the debug emission's #line directives
	## read Statement:line.
	##
	## @return: The ANON_FN expression.
	## Returns true when the opening `(` immediately after `{` in a function block
	## begins a typed parameter list `(Type is name, ...)` (optionally followed by
	## `of RetType`) rather than a parenthesized expression like `(a + b) * c` or `(a is b)`.
	local Function of Boolean is isBlockParamListStart(){
		if { !parser:checkPunct(p: Punctuation:GROUP_OPEN) } then {
			return false;
		}
		local Int is depth: 0;
		local Int is off: 0;
		local Boolean is segHasIs: false;
		local Boolean is allSegsHaveIs: true;
		local Boolean is segHasNonTypeOp: false;
		local Int is segCount: 0;
		local Int is closeOff: -1;
		while { closeOff < 0 } {
			local Token is t: parser:peekAhead(offset: off);
			local String is v: t:getValue();
			if { t:getTokenKind() == TokenKind:EOF } then { return false; }
			if { v == '(' || v == '[' || v == '{' } then {
				depth: depth + 1;
			} else {
				if { v == ')' || v == ']' || v == '}' } then {
					depth: depth - 1;
					if { depth == 0 } then {
						if { v != ')' } then { return false; }
						closeOff: off;
					}
				} else {
					if { depth == 1 } then {
						if { v == ',' } then {
							segCount: segCount + 1;
							if { !segHasIs || segHasNonTypeOp } then { allSegsHaveIs: false; }
							segHasIs: false;
							segHasNonTypeOp: false;
						} else {
							if { t:getTokenKind() == TokenKind:KEYWORD && v == Keyword:IS:value() } then {
								segHasIs: true;
							} else {
								if { t:getTokenKind() == TokenKind:SYMBOL
									&& v != ':' && v != '|' && v != '*'
									&& v != Operator:SHL:value() && v != Operator:SHR:value() } then {
									segHasNonTypeOp: true;
								}
							}
						}
					}
				}
			}
			off: off + 1;
		}
		if { closeOff == 1 } then {
			local Token is afterEmpty: parser:peekAhead(offset: 2);
			return afterEmpty:getTokenKind() == TokenKind:KEYWORD && afterEmpty:getValue() == Keyword:OF:value();
		}
		if { closeOff < 1 } then { return false; }
		if { !segHasIs || segHasNonTypeOp || !allSegsHaveIs } then { return false; }
		local Token is afterClose: parser:peekAhead(offset: closeOff + 1);
		local String is av: afterClose:getValue();
		# `of RetType` after `)` is unambiguously a block parameter list.
		if { afterClose:getTokenKind() == TokenKind:KEYWORD && av == Keyword:OF:value() } then {
			return true;
		}
		# If followed by a binary/postfix operator or `;`, it's a parenthesized expression (e.g. `(a is b) && c`).
		# Note: `:` with whitespace/newline before it is a leading-colon self-call statement (`:foo()`), not a postfix accessor.
		if { av == ';' || av == '&&' || av == '||' || av == '==' || av == '!='
			|| av == '+' || av == '-' || av == '*' || av == '/' || av == '%'
			|| av == '<' || av == '<=' || av == '>' || av == '>=' || av == '.'
			|| av == '&' || av == '^' || av == '|' || av == '[' } then {
			return false;
		}
		if { av == ':' && !parser:hasWhitespaceAfter(offset: closeOff) } then {
			return false;
		}
		# If the block body is empty (`{ (Int is i) }`), require the first token inside `(`
		# to be a type-like token (`[` or uppercase identifier) so `{ (a is b) }` stays equality.
		if { av == '}' } then {
			local Token is firstIn: parser:peekAhead(offset: 1);
			local String is fv: firstIn:getValue();
			if { fv == '[' } then { return true; }
			if { firstIn:getTokenKind() == TokenKind:IDENTIFIER && fv:length() > 0 } then {
				local String is c0: fv:charAt(index: 0, default: '');
				return c0 >= 'A' && c0 <= 'Z';
			}
			return false;
		}
		return true;
	}

	local Function of Boolean is anonFnEndsInReturn(Expression is e){
		return match(on: e, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				if { bd:length() == 0 } then { return false; }
				return match(on: bd:get(index: bd:length() - 1), when: [
					Statement:Return: local Function of Boolean(Expression is _re, Boolean is hr){ return hr; },
					else: { false }
				]);
			},
			else: { false }
		]);
	}

	## True when a block-terminated infix call (e.g. `if { cond } { 1 } else { 2 }`)
	## is a value-yielding expression rather than a Void control-flow statement.
	local Function of Boolean is isValueYieldingBlockCall(Expression is e){
		return match(on: e, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				if { !cd:endedWithBlock } then { return true; }
				if { (cd:name == 'if' || cd:name == 'unless') && cd:args:length() == 3 } then {
					return anonFnEndsInReturn(e: cd:args:get(index: 1):value)
						&& anonFnEndsInReturn(e: cd:args:get(index: 2):value);
				}
				return false;
			},
			else: { true }
		]);
	}

	Function of Expression is parseFunctionBlock(){
		parser:matchPunct(p: Punctuation:BLOCK_OPEN);
		local [Statement] is body: [];
		local [Parameter] is params: [];
		local Type is returnType: (name: names:voidName());

		if { isBlockParamListStart() } then {
			parser:advance();
			params: parser:parseParams();
			parser:matchPunct(p: Punctuation:GROUP_CLOSE);
			if { parser:checkKeyword(kw: Keyword:OF) } then {
				parser:advance();
				returnType: parser:parseType();
			}
		}

		while { !parser:checkPunct(p: Punctuation:BLOCK_CLOSE) && !parser:check(kind: TokenKind:EOF, value: '') } {
			local Int is stmtLine: parser:peek():getLine();
			local Int is stmtCol: parser:peek():getCol();
			if { !parser:checkKeyword(kw: Keyword:RETURN) && !parser:checkKeyword(kw: Keyword:LOCAL) && !parser:checkKeyword(kw: Keyword:AS) } then {
				local Expression is expr: parseExpression();
				local Boolean is blockTerm: exprEndsWithBlock(e: expr);
				if { !blockTerm && parser:checkPunct(p: Punctuation:ASSIGN) } then {
					parser:advance();
					local Expression is val: parseExpression();
					parser:matchPunct(p: Punctuation:TERMINATOR);
					local Statement is s: Statement:Assign(assignTarget: expr, assignValue: val);
					s:setLine(line: stmtLine, col: stmtCol);
					body:push(item: s);
				} else {
					if { parser:checkPunct(p: Punctuation:BLOCK_CLOSE) } then {
						if { isValueYieldingBlockCall(e: expr) } then {
							local Statement is retS: Statement:Return(returnExpr: expr, hasReturnExpr: true);
							retS:setLine(line: stmtLine, col: stmtCol);
							body:push(item: retS);
						} else {
							local Statement is exprS: Statement:Expr(exprStmt: expr);
							exprS:setLine(line: stmtLine, col: stmtCol);
							body:push(item: exprS);
						}
					} else {
						if { blockTerm } then {
							if { parser:checkPunct(p: Punctuation:TERMINATOR) } then {
								parser:advance();
							}
						} else {
							parser:matchPunct(p: Punctuation:TERMINATOR);
						}
						local Statement is exprS: Statement:Expr(exprStmt: expr);
						exprS:setLine(line: stmtLine, col: stmtCol);
						body:push(item: exprS);
					}
				}
			} else {
				body:push(item: parser:parseStatement());
			}
		}
		parser:matchPunct(p: Punctuation:BLOCK_CLOSE);

		return Expression:AnonFn(returnType: returnType, params: params, body: body);
	}

	## Parses a bracketed `[...]` literal: array, map, or their empty
	## forms (distinguished by `:]` for an empty map).
	##
	## @return: The ARRAY or MAP node.
	Function of Expression is parseArrayOrMap(){
		local Token is openTok: parser:peek();
		parser:advance();
		if { parser:checkPunct(p: Punctuation:BRACKET_CLOSE) } then {
			parser:advance();
			if { parser:getPlugins():listType() == '' } then {
				parser:addError(tok: openTok, message: "List literal shorthand '[...]' requires the 'specstruct' plugin.");
			}
			local [Expression] is emptyItems: [];
			return Expression:ArrayLit(items: emptyItems);
		}
		if { parser:checkPunct(p: Punctuation:PAIR) && parser:peekAhead(offset: 1):getValue() == Punctuation:BRACKET_CLOSE:value() } then {
			local Token is colonTok: parser:peek();
			parser:addError(tok: colonTok, message: "Empty map literal '[:]' has been removed; use 'Table()' or 'Map()' instead.");
			parser:advance();
			parser:matchPunct(p: Punctuation:BRACKET_CLOSE);
			return Expression:Unknown;
		}
		local Expression is firstItem: parseExpression();
		if { parser:checkPunct(p: Punctuation:PAIR) } then {
			parser:advance();
			local Expression is firstVal: parseExpression();
			local [Expression] is mKeys: [firstItem];
			local [Expression] is mVals: [firstVal];
			if { parser:checkPunct(p: Punctuation:SEPARATOR) } then {
				parser:advance();
				local Boolean is keepGoing: true;
				while { keepGoing && !parser:checkPunct(p: Punctuation:BRACKET_CLOSE) && !parser:check(kind: TokenKind:EOF, value: '') } {
					local Expression is k: parseExpression();
					parser:matchPunct(p: Punctuation:PAIR);
					local Expression is v: parseExpression();
					mKeys:push(item: k);
					mVals:push(item: v);
					if { parser:checkPunct(p: Punctuation:SEPARATOR) } then {
						parser:advance();
					} else {
						keepGoing: false;
					}
				}
			}
			parser:matchPunct(p: Punctuation:BRACKET_CLOSE);
			if { parser:getPlugins():tableType() == '' } then {
				parser:addError(tok: openTok, message: "Table literal shorthand '['k': v]' requires the 'specstruct' plugin.");
			}
			return Expression:MapLit(keys: mKeys, values: mVals);
		}
		local [Expression] is items: [firstItem];
		if { parser:checkPunct(p: Punctuation:SEPARATOR) } then {
			parser:advance();
			local Boolean is keepGoing: true;
			while { keepGoing && !parser:checkPunct(p: Punctuation:BRACKET_CLOSE) && !parser:check(kind: TokenKind:EOF, value: '') } {
				items:push(item: parseExpression());
				if { parser:checkPunct(p: Punctuation:SEPARATOR) } then {
					parser:advance();
				} else {
					keepGoing: false;
				}
			}
		}
		parser:matchPunct(p: Punctuation:BRACKET_CLOSE);
		if { parser:getPlugins():listType() == '' } then {
			parser:addError(tok: openTok, message: "List literal shorthand '[...]' requires the 'specstruct' plugin.");
		}
		return Expression:ArrayLit(items: items);
	}
}
