#! Package base:compiler:parser
#! Turns the token stream into the AST.
##
## The parser is a recursive-descent engine: a token cursor, a precedence
## chain for expressions ([PrecedenceLevel] + [BinaryFoldLoop]), and
## dedicated productions for statements, members, classes, and enums.
## Template strings desugar into ordinary concat chains at parse time, so
## the checker and generator never see template nodes.
##
## Parse errors are [Error] values carrying provenance (file plus the
## offending token's coordinates); the parser keeps going where it can to
## report more than one problem per run.

Class is Parser{
	replace [String] is namespace: ['base', 'compiler', 'parser'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', [Token, TokenKind, Keyword, Punctuation, Operator, Lexer]],
		['base', 'compiler', 'ast', [AstMetadata, Type, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, NamedArg, ProgramNode]],
		['base', 'compiler', [Error, ErrorCode, ErrorText, WellKnown]],
		['base', 'sys', SourceLocation],
		['base', 'compiler', 'parser', [ExprParser, TemplateStringExpander, InfixRegistry, InfixSignature]],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'compiler', 'utils', Chars],
		['base', 'struct', Array],
		['base', 'iterator']
	];

	local [Token] is tokens: [];
	local Int is pos: 0;
	local Int is length: 0;
	local String is sourceFile: '';
	local [Error] is errors: [];
	local ErrorText is errText: ();

	local Lexer is lexer: (source: '');
	local [Token] is lookahead: [];
	local Int is lookaheadHead: 0;
	local Boolean is streaming: false;

	# Two-pass parsing state:
	# - When [headersOnly] is true (Pass 1), method bodies are skipped via balanced
	#   brace scanning and retained as raw tokens on [Member:deferredBodyTokens].
	# - During Pass 2, [infixRegistry] and [currentClassKey] provide the resolved
	#   `as Class()` -> `as Function` infix signatures in scope for the class.
	local Boolean is headersOnly: false;
	local InfixRegistry is infixRegistry: ();
	local String is currentClassKey: '';
	local Int is prevTokLine: 0;
	local Int is prevTokEndCol: 0;

	# Nesting depth of template desugaring: 0 at statement level, >= 1
	# inside a template hole (inner strings stay plain — no nested
	# template expansion).
	local Int is templateDepth: 0;
	local TemplateStringExpander is tplExpander: ();

	## Well-known names (builtin types, sentinels).
	local WellKnown is names: ();

	## Character classifier (for named-argument uppercase heuristic).
	local Chars is chars: ();

	## Statically linked compiler plugin registry for declaration headers and desugaring.
	local PluginRegistry is plugins: ();

	## Sets the [PluginRegistry] used to recognize declaration headers.
	Function is setPlugins(PluginRegistry is plugins){
		:plugins: plugins;
	}

	## Returns the active [PluginRegistry] for this parser.
	Function of PluginRegistry is getPlugins(){
		return plugins;
	}

	## Initializes a parser over a token stream.
	##
	## @param tokens: Tokens from [Lexer].
	replace Function is init([Token] is tokens){
		:tokens: tokens;
		length: tokens:length();
		pos: 0;
		sourceFile: '';
		errors: [];
		templateDepth: 0;
		streaming: false;
		lookahead: [];
		lookaheadHead: 0;
		headersOnly: false;
		infixRegistry: InfixRegistry();
		currentClassKey: '';
		prevTokLine: 0;
		prevTokEndCol: 0;
	}

	## Configures the parser to stream tokens on-demand from a lexer.
	##
	## @param lexer: The active lexer instance.
	Function is setLexer(Lexer is lexer){
		:lexer: lexer;
		streaming: true;
		lookahead: [];
		lookaheadHead: 0;
	}

	## Attaches the declaring file for provenance.
	##
	## @param file: Source file path.
	Function is setSourceFile(String is file){
		sourceFile: file;
	}

	## Attaches the resolved Pass 1 [InfixRegistry] and current class key for Pass 2.
	##
	## @param registry: Frozen [InfixRegistry] built after Pass 1.
	## @param classKey: Qualified key (`ns:ClassName`) of the enclosing class.
	Function is setInfixContext(InfixRegistry is registry, String is classKey){
		infixRegistry: registry;
		currentClassKey: classKey;
	}

	## Returns the active [InfixRegistry] (empty in standalone single-pass mode).
	Function of InfixRegistry is getInfixRegistry(){
		return infixRegistry;
	}

	## Returns the qualified key of the class currently being parsed in Pass 2.
	Function of String is getCurrentClassKey(){
		return currentClassKey;
	}

	## Resolves [name] against the active [InfixRegistry] (Pass 2) or the
	## standalone same-file / built-in fallback signatures (single-pass mode).
	Function of [InfixSignature] is lookupInfix(String is name){
		if { currentClassKey != '' } then {
			return infixRegistry:lookupInfix(classKey: currentClassKey, name: name);
		}
		local [InfixSignature] is localSigs: infixRegistry:lookupInfix(classKey: '__standalone__', name: name);
		if { localSigs:length() > 0 } then {
			return localSigs;
		}
		return infixRegistry:lookupBuiltinInfix(name: name);
	}

	Function is registerStandaloneInfix(Member is m){
		if { headersOnly || currentClassKey != '' || !m:hasModifier(kw: Keyword:AS) } then {
			return;
		}
		local Int is minArity: 0;
		local Int is maxArity: m:params:length();
		local [String] is paramNames: [];
		local [Boolean] is paramIsFn: [];
		times maxArity { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			if { !p:hasDefault && !p:isVariadic } then {
				minArity: minArity + 1;
			}
			paramNames:push(item: p:name);
			paramIsFn:push(item: p:paramType:name == 'Function');
		}
		infixRegistry:addProviderSignature(
			providerKey: '__standalone__',
			sig: InfixSignature(
				name: m:name,
				minArity: minArity,
				maxArity: maxArity,
				paramNames: paramNames,
				paramIsFunction: paramIsFn
			)
		);
		infixRegistry:setClassProviders(classKey: '__standalone__', providers: ['__standalone__']);
	}

	## Sets the template nesting depth (sub-parsers inside holes run at 1).
	##
	## @param depth: The depth to run at.
	Function is setTemplateDepth(Int is depth){
		templateDepth: depth;
	}

	## Returns whether any parse errors were recorded.
	##
	## @return: true when [errors] is non-empty.
	Function of Boolean is hasErrors(){
		return errors:length() > 0;
	}

	## Returns all recorded parse errors.
	##
	## @return: [Error] values, in discovery order.
	Function of [Error] is getErrors(){
		return errors;
	}

	## Records a parse error at the given token's coordinates.
	##
	## @param tok: The offending token.
	## @param message: What went wrong.
	Function is addError(Token is tok, String is message, String is note: ''){
		local SourceLocation is loc: (file: sourceFile, line: tok:getLine(), col: tok:getCol(), length: tok:getValue():length());
		local Error is e: (
			code: ErrorCode:SYNTAX_ERROR,
			message: message,
			location: loc,
			note: note
		);
		e:addTraceAtFile(className: 'Parser', methodName: 'parse', file: sourceFile, line: tok:getLine(), col: tok:getCol());
		errors:push(item: e);
	}

	## Returns the current token without consuming it.
	##
	## @return: The current token; EOF past the end.
	Function of Token is peek(){
		if { streaming } then {
			return peekAhead(offset: 0);
		}
		if { pos < length } then {
			return tokens:get(index: pos);
		}
		return Token(kind: TokenKind:EOF, value: '', line: 0, col: 0);
	}

	## Returns the token [offset] positions ahead.
	##
	## @param offset: Lookahead distance.
	## @return: The token; EOF past the end.
	Function of Token is peekAhead(Int is offset){
		if { streaming } then {
			local Boolean is pulling: true;
			while { pulling && (lookahead:length() - lookaheadHead) <= offset } {
				local Token is tok: lexer:nextToken();
				lookahead:push(item: tok);
				if { tok:getTokenKind() == TokenKind:EOF } then {
					pulling: false;
				}
			}
			if { (lookaheadHead + offset) < lookahead:length() } then {
				return lookahead:get(index: lookaheadHead + offset);
			}
			return Token(kind: TokenKind:EOF, value: '', line: 0, col: 0);
		}
		local Int is idx: pos + offset;
		if { idx < length } then {
			return tokens:get(index: idx);
		}
		return Token(kind: TokenKind:EOF, value: '', line: 0, col: 0);
	}

	## Consumes and returns the current token.
	##
	## @return: The consumed token.
	Function of Token is advance(){
		if { streaming } then {
			local Token is tok: peekAhead(offset: 0);
			if { lookaheadHead < lookahead:length() } then {
				lookaheadHead: lookaheadHead + 1;
				if { lookaheadHead >= lookahead:length() } then {
					lookahead: [];
					lookaheadHead: 0;
				}
			}
			prevTokLine: tok:getLine();
			prevTokEndCol: tok:getCol() + tok:getValue():length();
			return tok;
		}
		local Token is tok: peek();
		if { pos < length } then {
			pos: pos + 1;
		}
		prevTokLine: tok:getLine();
		prevTokEndCol: tok:getCol() + tok:getValue():length();
		return tok;
	}

	## True when a newline separates the previously consumed token from the current token.
	Function of Boolean is isNewLineBeforeCurrent(){
		if { prevTokLine == 0 } then { return false; }
		local Token is cur: peek();
		if { cur:getTokenKind() == TokenKind:EOF } then { return true; }
		return cur:getLine() > prevTokLine;
	}

	## True when the previously consumed token was a closing brace `}`.
	Function of Boolean is prevTokenWasBlockClose(){
		if { pos <= 0 } then { return false; }
		return tokens:get(index: pos - 1):getValue() == Punctuation:BLOCK_CLOSE:value();
	}

	## True when whitespace or a newline separates the previously consumed token
	## from the current peeked token.
	Function of Boolean is hasWhitespaceBeforeCurrent(){
		if { prevTokLine == 0 } then { return false; }
		local Token is cur: peek();
		if { cur:getTokenKind() == TokenKind:EOF } then { return true; }
		return cur:getLine() > prevTokLine || cur:getCol() > prevTokEndCol;
	}

	## True when the token [offset] ahead starts on a new line or column
	## position that implies whitespace separation.
	##
	## @param offset: Lookahead distance.
	## @return: true when whitespace separates the tokens.
	Function of Boolean is hasWhitespaceAfter(Int is offset){
		local Token is cur: peekAhead(offset: offset);
		local Token is nxt: peekAhead(offset: offset + 1);
		if { nxt:getTokenKind() == TokenKind:EOF } then {
			return true;
		}
		return nxt:getLine() > cur:getLine() || nxt:getCol() > (cur:getCol() + cur:getValue():length());
	}

	## Two-sided token test: the current token matches the given kind and,
	## when non-empty, the given value.
	##
	## @param kind: Expected token kind.
	## @param value: Expected lexeme ('' matches any).
	## @return: true on match.
	Function of Boolean is check(TokenKind is kind, String is value){
		local Token is tok: peek();
		if { tok:getTokenKind() != kind } then {
			return false;
		}
		if { value != '' && tok:getValue() != value } then {
			return false;
		}
		return true;
	}

	## Consumes the current symbol token when it matches; records an error
	## when it does not.
	##
	## @param value: Expected symbol lexeme.
	## @return: true on match.
	Function of Boolean is matchSymbol(String is value){
		if { check(kind: TokenKind:SYMBOL, value: value) } then {
			advance();
			return true;
		}
		local Token is tok: peek();
		addError(tok: tok, message: errText:errExpectedFound(expected: value, found: tok:getValue()));
		return false;
	}

	## Non-consuming symbol test.
	##
	## @param value: Expected symbol lexeme.
	## @return: true on match.
	Function of Boolean is checkSymbol(String is value){
		return check(kind: TokenKind:SYMBOL, value: value);
	}

	## Consumes the current punctuation token when it matches; records an
	## error when it does not.
	##
	## @param p: Expected punctuation.
	## @return: true on match.
	Function of Boolean is matchPunct(Punctuation is p){
		if { check(kind: TokenKind:SYMBOL, value: p:value()) } then {
			advance();
			return true;
		}
		local Token is tok: peek();
		addError(tok: tok, message: errText:errExpectedFound(expected: p:value(), found: tok:getValue()));
		return false;
	}

	## Non-consuming punctuation test.
	##
	## @param p: Expected punctuation.
	## @return: true on match.
	Function of Boolean is checkPunct(Punctuation is p){
		return check(kind: TokenKind:SYMBOL, value: p:value());
	}

	## Non-consuming reserved-word test.
	##
	## @param kw: Expected keyword.
	## @return: true on match.
	Function of Boolean is checkKeyword(Keyword is kw){
		return check(kind: TokenKind:KEYWORD, value: kw:value());
	}

	## Consumes the current reserved word when it matches; records an error
	## when it does not.
	##
	## @param kw: Expected keyword.
	## @return: true on match.
	Function of Boolean is matchKeyword(Keyword is kw){
		if { check(kind: TokenKind:KEYWORD, value: kw:value()) } then {
			advance();
			return true;
		}
		local Token is tok: peek();
		addError(tok: tok, message: errText:errExpectedFound(expected: kw:value(), found: tok:getValue()));
		return false;
	}

	## Consumes call arguments: positional or `name: value` pairs.
	Function of [NamedArg] is parseArgs(){
		local [NamedArg] is args: [];
		local Boolean is keepGoing: true;
		while { keepGoing && !checkPunct(p: Punctuation:GROUP_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
			local String is argName: '';
			local Token is tok0: peekAhead(offset: 0);
			if { tok0:getTokenKind() == TokenKind:IDENTIFIER && peekAhead(offset: 1):getValue() == Punctuation:NAMED_ARG:value() } then {
				local String is nameVal: tok0:getValue();
				local Boolean is isUpper: chars:isUpper(ch: nameVal:charAt(index: 0, default: ''));
				if { !isUpper } then {
					local Token is nextTok: peekAhead(offset: 2);
					local Boolean is isNamed: false;
					if { nextTok:getTokenKind() != TokenKind:IDENTIFIER } then {
						isNamed: true;
					} else {
						isNamed: hasWhitespaceAfter(offset: 1);
					}
					if { isNamed } then {
						local Token is aTok: advance();
						argName: aTok:getValue();
						advance();
					}
				}
			}
			local Expression is val: parseExpression();
			args:push(item: NamedArg(name: argName, value: val));
			if { checkPunct(p: Punctuation:SEPARATOR) } then {
				advance();
			} else {
				keepGoing: false;
			}
		}
		return args;
	}

	## Consumes formal parameter lists: `Type is name` and shorthand `name`
	## (Any-typed).
	Function of [Parameter] is parseParams(){
		local [Parameter] is params: [];
		local Boolean is keepGoing: true;
		while { keepGoing && !checkPunct(p: Punctuation:GROUP_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
			# Shorthand: a bare identifier is an Any-typed parameter.
			if { peekAhead(offset: 1):getValue() == Punctuation:SEPARATOR:value() || peekAhead(offset: 1):getValue() == Punctuation:GROUP_CLOSE:value() } then {
				local Token is pTok: advance();
				params:push(item: Parameter(name: pTok:getValue(), paramType: Type(name: names:anyName())));
				if { checkPunct(p: Punctuation:SEPARATOR) } then {
					advance();
				} else {
					keepGoing: false;
				}
			} else {
				local Type is pType: parseType();
				matchKeyword(kw: Keyword:IS);
				local Boolean is isVar: false;
				if { peek():getValue() == '*' } then {
					advance();
					isVar: true;
				}
				local Token is pTok: advance();
				local Parameter is param: (name: pTok:getValue(), paramType: pType);
				param:isVariadic: isVar;
				if { checkPunct(p: Punctuation:DEFAULT) } then {
					advance();
					param:setDefault(expr: parseExpression());
				}
				params:push(item: param);
				if { checkPunct(p: Punctuation:SEPARATOR) } then {
					advance();
				} else {
					keepGoing: false;
				}
			}
		}
		return params;
	}

	## Parses the token stream into a root [ProgramNode] (single-pass full parse,
	## used by standalone callers such as `speclint`, `speclsp`, and parser tests).
	##
	## @return: All top-level class definitions with parsed method bodies.
	Function of ProgramNode is parseProgram(){
		headersOnly: false;
		return parseProgramInternal();
	}

	## Pass 1 (Two-Pass Parsing): parses class/enum headers, `namespace`, `using`,
	## field declarations, and method signatures while deferring `{ ... }` method
	## bodies as raw token slices on [Member:deferredBodyTokens].
	##
	## @return: All top-level class definitions with deferred method bodies.
	Function of ProgramNode is parseProgramHeaders(){
		headersOnly: true;
		local ProgramNode is prog: parseProgramInternal();
		headersOnly: false;
		return prog;
	}

	local Function of ProgramNode is parseProgramInternal(){
		local [ClassInfo] is classes: [];
		while { !check(kind: TokenKind:EOF, value: '') } {
			local Boolean is isContainedDecl: false;
			if { checkKeyword(kw: Keyword:CONTAINED) } then {
				advance();
				isContainedDecl: true;
			}
			local ClassInfo is parsedCls: if({ atEnumHeader() }, { parseEnum() }, { parseClass() });
			if { isContainedDecl } then {
				parsedCls:isContained: true;
			}
			classes:push(item: parsedCls);
		}
		:linkNestedClasses(classes: classes);
		return ProgramNode(classes: classes);
	}

	## links nested classes to their enclosing
	## class — the qualified outer chain (outerName) and the parent link
	## (the outer appended to baseClasses), so the standard lattice walks
	## serve inner classes. Recurses through the nesting.
	##
	## @param classes: The classes at this nesting level.
	Function is linkNestedClasses([ClassInfo] is classes){
		times classes:length() { (Int is ci)
			local ClassInfo is c: classes:get(index: ci);
			local String is qualifiedOuter: c:name;
			if { c:outerName != '' } then {
				qualifiedOuter: c:outerName . ':' . c:name;
			}
			local String is outerNs: c:namespaceJoined();
			times c:members:length() { (Int is mi)
				local Member is m: c:members:get(index: mi);
				if { m:kind == MemberKind:CLASS } then {
					m:nestedClass:setOuter(name: qualifiedOuter);
					m:nestedClass:setOuterNamespace(ns: outerNs);
					m:nestedClass:baseClasses:push(item: c:name);
					linkNestedClasses(classes: [m:nestedClass]);
				}
			}
		}
	}

	## True when the cursor sits on a class declaration header. `Class` is
	## not a keyword: it is the root class every declaration derives from,
	## so the header is recognized by its canonical class name.
	##
	## @return: true when the next tokens begin a class declaration.
	local Function of Boolean is looksLikeFieldDecl(){
		if { peekAhead(offset: 1):getValue() != Keyword:IS:value() } then { return false; }
		local String is afterName: peekAhead(offset: 3):getValue();
		return afterName == Punctuation:ASSIGN:value() || afterName == Punctuation:TERMINATOR:value();
	}

	Function of Boolean is atClassHeader(){
		if { peek():getTokenKind() != TokenKind:IDENTIFIER } then { return false; }
		if { looksLikeFieldDecl() } then { return false; }
		local String is v: peek():getValue();
		if { !plugins:isDeclHeader(tok: v) } then { return false; }
		# Distinguish named class declarations (`Class [of Base] is Name { ... }`) from
		# anonymous class expressions (`Class [of Base] { ... }`): named declarations have `is` before `{`.
		local Int is off: 1;
		local Int is depth: 0;
		while { true } {
			local Token is t: peekAhead(offset: off);
			local TokenKind is tk: t:getTokenKind();
			if { tk == TokenKind:EOF } then { return true; }
			local String is tv: t:getValue();
			if { tv == '[' || tv == '(' } then {
				depth++;
			} else {
				if { tv == ']' || tv == ')' } then {
					depth--;
				} else {
					if { depth == 0 && tk == TokenKind:KEYWORD && tv == Keyword:IS:value() } then {
						return true;
					}
					if { depth == 0 && tv == '{' } then {
						return false;
					}
					if { depth == 0 && tv == ';' } then {
						return false;
					}
				}
			}
			off++;
		}
		return true;
	}

	## True when the cursor sits on an enum declaration header — same rule
	## as [atClassHeader]: `Enum` is the root class, recognized by name.
	##
	## @return: true when the next tokens begin an enum declaration.
	Function of Boolean is atEnumHeader(){
		if { peek():getTokenKind() != TokenKind:IDENTIFIER } then { return false; }
		local String is v: peek():getValue();
		return plugins:isEnumHeader(tok: v);
	}

	## Parses one class declaration: `Class of Parent is Name` with optional
	## post-name generic parameters.
	##
	## @return: The class descriptor.
	Function of ClassInfo is parseClass(){
		local String is hdrKind: peek():getValue();
		if { hdrKind == names:legacyClassSpelling() } then {
			addError(tok: peek(), message: errText:errObsoleteClassKeyword());
		} else if { !plugins:isDeclHeader(tok: hdrKind) } then {
			addError(tok: peek(), message: "Unknown declaration header '{{hdrKind}}'; enable the required compiler plugin (e.g. 'specobj').");
		}
		:advance();

		# Pre-binder `of`: parent classes (supports generic parents such as `TaskWorker of Int` or `ItemMapper[K, V]`).
		local [String] is baseClasses: [];
		local [Type] is baseTypeNodes: [];
		if { checkKeyword(kw: Keyword:OF) } then {
			advance();
			local Boolean is keepGoing: true;
			while { keepGoing && !checkPunct(p: Punctuation:BLOCK_OPEN) && !checkKeyword(kw: Keyword:IS) && !check(kind: TokenKind:EOF, value: '') } {
				local Type is bt: parseSingleType();
				baseTypeNodes:push(item: bt);
				baseClasses:push(item: bt:name);
				if { checkPunct(p: Punctuation:SEPARATOR) } then {
					advance();
				} else {
					keepGoing: false;
				}
			}
		}

		:matchKeyword(kw: Keyword:IS);
		local Token is nameTok: advance();
		local String is name: nameTok:getValue();

		# Post-name generic type parameters: bracketed `[T1, T2: Default, ...]`
		# or fast-path `of T` (plus legacy `of A to B`).
		local [String] is typeParams: [];
		local [Type] is typeParamDefaults: [];
		parseDeclTypeParams(outParams: typeParams, outDefaults: typeParamDefaults);

		matchPunct(p: Punctuation:BLOCK_OPEN);
		local [Member] is members: [];
		while { !checkPunct(p: Punctuation:BLOCK_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
			members:push(item: parseMember());
		}
		:matchPunct(p: Punctuation:BLOCK_CLOSE);

		local ClassInfo is c: (name: name, baseClass: '', members: members);
		c:declKind: hdrKind;
		c:isValueType: plugins:isValueTypeHeader(tok: hdrKind);
		c:setLine(line: nameTok:getLine());
		c:setSourceFile(file: sourceFile);
		c:setTypeParams(params: typeParams);
		c:setTypeParamDefaults(defaults: typeParamDefaults);
		c:withBaseClasses(name: name, baseClasses: baseClasses, members: members);
		c:baseTypeNodes: baseTypeNodes;
		return c;
	}

	## Parses optional generic type parameters on a `Class` or `Enum` header:
	##   - Arbitrary-length bracketed list with optional defaults: `[K: String, V]` or `[A, B, C]`
	##   - Fast-path single parameter: `of T`
	##   - [LEGACY-TO] Two-parameter `of A to B` (to be removed in Step 5)
	local Function is parseDeclTypeParams([String] is outParams, [Type] is outDefaults){
		if { checkPunct(p: Punctuation:BRACKET_OPEN) } then {
			advance();
			local Boolean is hasAnyDefault: false;
			local [Type] is rawDefaults: [];
			local Boolean is keepGoing: true;
			while { keepGoing && !checkPunct(p: Punctuation:BRACKET_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
				local Token is tpTok: advance();
				outParams:push(item: tpTok:getValue());
				if { checkPunct(p: Punctuation:DEFAULT) } then {
					advance();
					rawDefaults:push(item: parseType());
					hasAnyDefault: true;
				} else {
					rawDefaults:push(item: Type:EMPTY);
				}
				if { checkPunct(p: Punctuation:SEPARATOR) } then {
					advance();
				} else {
					keepGoing: false;
				}
			}
			:matchPunct(p: Punctuation:BRACKET_CLOSE);
			if { hasAnyDefault } then {
				times rawDefaults:length() { (Int is di)
					outDefaults:push(item: rawDefaults:get(index: di));
				}
			}
			return;
		}
		if { checkKeyword(kw: Keyword:OF) } then {
			advance();
			local Token is tp1: advance();
			outParams:push(item: tp1:getValue());
		}
	}

	local Function of Boolean is isParenFollowedByBlock(){
		local Int is depth: 1;
		local Int is i: 2;
		while { true } {
			local Token is t: peekAhead(offset: i);
			local String is tv: t:getValue();
			if { t:getTokenKind() == TokenKind:EOF || tv == '}' } then { return false; }
			if { tv == '(' } then { depth: depth + 1; }
			if { tv == ')' } then {
				depth: depth - 1;
				if { depth == 0 } then {
					return peekAhead(offset: i + 1):getValue() == '{';
				}
			}
			i: i + 1;
		}
		return false;
	}

	## True when the cursor sits on a class-body member inside an enum
	## (field, method, nested class/enum, or shorthand metadata) rather than
	## an enum variant.
	##
	## @return: true when the next tokens begin an enum member declaration.
	Function of Boolean is atEnumMember(){
		if { checkKeyword(kw: Keyword:LOCAL) || checkKeyword(kw: Keyword:CONTAINED)
			|| checkKeyword(kw: Keyword:REPLACE) || checkKeyword(kw: Keyword:MERGE)
			|| checkKeyword(kw: Keyword:HELD) || checkKeyword(kw: Keyword:AS) } then {
			return true;
		}
		if { atClassHeader() || atEnumHeader() } then {
			return true;
		}
		if { peek():getValue() == names:fnName() } then {
			return true;
		}
		if { checkPunct(p: Punctuation:BRACKET_OPEN) } then {
			return true;
		}

		# If next token is followed by '(':
		# Could be untyped method name(...) { or variant Name(...).
		if { peekAhead(offset: 1):getValue() == '(' } then {
			return isParenFollowedByBlock();
		}

		local Boolean is isMember: false;

		# For other tokens, scan ahead up to the statement/variant boundary.
		# A typed field/method has 'is' before ';', '{', or ','.
		# Shorthand metadata or a statement has ';' before ','.
		local Int is j: 1;
		local Int is bDepth: 0;
		local Int is pDepth: 0;
		local Boolean is scanning: true;
		while { scanning } {
			local Token is tok: peekAhead(offset: j);
			local String is val: tok:getValue();
			if { tok:getTokenKind() == TokenKind:EOF } then {
				scanning: false;
			} else {
				if { bDepth == 0 && pDepth == 0 && val == '}' } then {
					scanning: false;
				} else {
					if { val == '[' } then {
						bDepth: bDepth + 1;
					}
					if { val == ']' && bDepth > 0 } then {
						bDepth: bDepth - 1;
					}
					if { val == '(' } then {
						pDepth: pDepth + 1;
					}
					if { val == ')' && pDepth > 0 } then {
						pDepth: pDepth - 1;
					}
					if { bDepth == 0 && pDepth == 0 } then {
						if { tok:getTokenKind() == TokenKind:KEYWORD && val == 'is' } then {
							isMember: true;
							scanning: false;
						}
						if { !isMember && tok:getTokenKind() == TokenKind:SYMBOL && val == ';' } then {
							isMember: true;
							scanning: false;
						}
						if { !isMember && tok:getTokenKind() == TokenKind:SYMBOL && (val == ',' || val == '{') } then {
							scanning: false;
						}
					}
				}
			}
			j: j + 1;
		}

		return isMember;
	}

	## Parses one enum declaration: `Enum of Backing is Name` with tagged or
	## ordinal variants.
	##
	## @return: The enum descriptor (base class Enum).
	Function of ClassInfo is parseEnum(){
		advance();
		local String is backingType: names:intName();
		if { checkKeyword(kw: Keyword:OF) } then {
			advance();
			local Type is bt: parseType();
			backingType: bt:name;
		}
		:matchKeyword(kw: Keyword:IS);
		local Token is nameTok: advance();
		local String is name: nameTok:getValue();

		# Post-name generic type parameters: bracketed `[T, E: Any]` or `of T`
		# (plus legacy `of T to E`). The pre-name `of` keeps its meaning:
		# the value-enum backing type.
		local [String] is enumTypeParams: [];
		local [Type] is enumTypeParamDefaults: [];
		parseDeclTypeParams(outParams: enumTypeParams, outDefaults: enumTypeParamDefaults);

		matchPunct(p: Punctuation:BLOCK_OPEN);

		local [Member] is members: [];
		local Int is count: 0;
		while { !checkPunct(p: Punctuation:BLOCK_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
			# Stray terminator between body members: shorthand metadata
			# (`namespace: [...]`) may end with ';' while the variant branch
			# consumes only separators — skip it rather than reading it as
			# a variant.
			if { checkPunct(p: Punctuation:TERMINATOR) } then {
				advance();
			}
			if { atEnumMember() } then {
				members:push(item: parseMember());
			} else {
				local Token is vTok: advance();
				local String is vName: vTok:getValue();
				local [Parameter] is vParams: [];
				if { checkPunct(p: Punctuation:GROUP_OPEN) } then {
					advance();
					vParams: parseParams();
					matchPunct(p: Punctuation:GROUP_CLOSE);
				}
				local Expression is valExpr: Expression:Unknown;
				local Boolean is hasInit: false;
				if { checkPunct(p: Punctuation:TAG) } then {
					advance();
					valExpr: parseExpression();
					hasInit: true;
				} else {
					valExpr: Expression:NumberLit(value: count, text: '' . count);
					hasInit: true;
				}
				count: count + 1;

				local Member is m: (kind: MemberKind:FIELD);
				m:setLine(line: vTok:getLine());
				m:modifiers: ['static', 'local'];
				m:memberType: Type(name: backingType);
				m:name: vName;
				m:params: vParams;
				m:initExpr: valExpr;
				m:hasInit: hasInit;
				members:push(item: m);

				if { checkPunct(p: Punctuation:SEPARATOR) } then {
					advance();
				}
			}
		}
		:matchPunct(p: Punctuation:BLOCK_CLOSE);
		if { checkPunct(p: Punctuation:TERMINATOR) } then {
			advance();
		}

		# Enum desugaring is performed by the registered plugin (e.g. SpecObjPlugin).
		local ClassInfo is dc: (name: name, baseClass: names:enumHeader(), members: members);
		dc:declKind: names:enumHeader();
		dc:setTypeParams(params: enumTypeParams);
		dc:setTypeParamDefaults(defaults: enumTypeParamDefaults);
		local ClassInfo is desugared: plugins:desugarEnum(cls: dc, backingType: backingType);
		members: desugared:members;

		local ClassInfo is c: (name: name, baseClass: names:enumHeader(), members: members);
		c:declKind: names:enumHeader();
		c:setLine(line: nameTok:getLine());
		c:setSourceFile(file: sourceFile);
		c:setTypeParams(params: enumTypeParams);
		c:setTypeParamDefaults(defaults: enumTypeParamDefaults);
		c:withBaseClasses(name: name, baseClasses: [names:enumHeader()], members: members);
		c:enumBackingType: desugared:enumBackingType;
		c:enumVariantNames: desugared:enumVariantNames;
		c:enumVariantTags: desugared:enumVariantTags;
		return c;
	}

	## Parses one class-body member: method, field, nested class, or
	## shorthand metadata property.
	##
	## @return: The member descriptor.
	Function of Member is parseMember(){
		local Int is startLine: peek():getLine();
		local [String] is modifiers: [];
		while { checkKeyword(kw: Keyword:LOCAL) || checkKeyword(kw: Keyword:CONTAINED)
			|| checkKeyword(kw: Keyword:REPLACE) || checkKeyword(kw: Keyword:MERGE)
			|| checkKeyword(kw: Keyword:HELD) || checkKeyword(kw: Keyword:AS) } {
			local Token is tok: advance();
			modifiers:push(item: tok:getValue());
		}

	if { atClassHeader() } then {
		local ClassInfo is nested: parseClass();
		local Member is m: (kind: MemberKind:CLASS);
		m:setLine(line: startLine);
		# the member identifies its class — the unnamed member
		# matched other unnamed members in the override and registry walks.
		m:name: nested:name;
		m:nestedClass: nested;
		return m;
	}

	if { atEnumHeader() } then {
		local ClassInfo is edef: parseEnum();
		local Member is m: (kind: MemberKind:CLASS);
		m:setLine(line: startLine);
		m:name: edef:name;
		m:nestedClass: edef;
		return m;
	}

		# Untyped (void) method: `name(params) { ... }`.
		if { peek():getTokenKind() == TokenKind:IDENTIFIER && peek():getValue() != names:fnName()
			&& peekAhead(offset: 1):getValue() == Punctuation:GROUP_OPEN:value() } then {
			return parseUntypedMethod(modifiers: modifiers);
		}

		local Type is mType: parseType();
		matchKeyword(kw: Keyword:IS);
		local Token is nameTok: advance();
		local String is name: nameTok:getValue();

		local [String] is methodTps: [];
		if { checkPunct(p: Punctuation:BRACKET_OPEN) } then {
			local [Type] is _mTpDefs: [];
			parseDeclTypeParams(outParams: methodTps, outDefaults: _mTpDefs);
		}

		if { checkPunct(p: Punctuation:GROUP_OPEN) } then {
			advance();
			local [Parameter] is params: parseParams();
			matchPunct(p: Punctuation:GROUP_CLOSE);
			# Interface-style declaration: a `;`-terminated signature with no
			# body — the sysinternal floor-binding form.
			if { checkPunct(p: Punctuation:TERMINATOR) } then {
				advance();
				local Member is m: (kind: MemberKind:METHOD);
				m:setLine(line: nameTok:getLine());
				m:setSourceFile(file: sourceFile);
				m:modifiers: modifiers;
				m:memberType: mType;
				m:name: name;
				m:params: params;
				m:explicitTypeParams: methodTps;
				m:isAbstract: true;
				return m;
			}

			local Member is m: (kind: MemberKind:METHOD);
			m:setLine(line: nameTok:getLine());
			m:setSourceFile(file: sourceFile);
			m:modifiers: modifiers;
			m:memberType: mType;
			m:name: name;
			m:params: params;
			m:explicitTypeParams: methodTps;
			registerStandaloneInfix(m: m);
			if { headersOnly } then {
				m:deferredBodyTokens: skipMethodBody();
				m:hasDeferredBody: m:deferredBodyTokens:length() > 0;
			} else {
				m:body: parseMethodBody(params: params);
			}
			return m;
		}

		# Field
		local Expression is initExpr: Expression:Unknown;
		local Boolean is hasInit: false;
		if { checkPunct(p: Punctuation:ASSIGN) } then {
			advance();
			initExpr: parseExpression();
			if { name == 'using' || name == 'namespace' } then {
				initExpr: AstMetadata:normalizeSeqExpr(expr: initExpr);
			}
			hasInit: true;
		}
		:matchPunct(p: Punctuation:TERMINATOR);

		local Member is m: (kind: MemberKind:FIELD);
		m:setLine(line: nameTok:getLine());
		m:setSourceFile(file: sourceFile);
		m:modifiers: modifiers;
		if { m:hasModifier(kw: Keyword:AS) } then {
			addError(tok: nameTok, message: "'as' modifier is only valid on Function method declarations.");
		}
		m:memberType: mType;
		m:name: name;
		m:initExpr: initExpr;
		m:hasInit: hasInit;
		return m;
	}

	local Function of Member is parseUntypedMethod([String] is modifiers){
		local Token is nameTok: advance();
		local String is name: nameTok:getValue();
		advance();

		local [Parameter] is params: parseParams();
		matchPunct(p: Punctuation:GROUP_CLOSE);

		local Member is m: (kind: MemberKind:METHOD);
		m:setLine(line: nameTok:getLine());
		m:setSourceFile(file: sourceFile);
		m:modifiers: modifiers;
		m:memberType: Type(name: names:voidMemberType());
		m:name: name;
		m:params: params;
		if { headersOnly } then {
			m:deferredBodyTokens: skipMethodBody();
			m:hasDeferredBody: m:deferredBodyTokens:length() > 0;
		} else {
			m:body: parseMethodBody(params: params);
		}
		return m;
	}

	## Pass 1 helper: consumes a balanced `{ ... }` method body without
	## building statement/expression AST nodes, returning the raw token slice
	## for deferred Pass 2 parsing.
	##
	## @return: Raw tokens from the opening `{` through the matching `}`.
	Function of [Token] is skipMethodBody(){
		if { !checkPunct(p: Punctuation:BLOCK_OPEN) } then {
			matchPunct(p: Punctuation:BLOCK_OPEN);
			return [];
		}
		local [Token] is bodyTokens: [];
		local Token is openTok: advance();
		bodyTokens:push(item: openTok);
		local Int is depth: 1;
		while { depth > 0 && !check(kind: TokenKind:EOF, value: '') } {
			local Token is tok: advance();
			bodyTokens:push(item: tok);
			if { tok:getTokenKind() == TokenKind:SYMBOL } then {
				local String is val: tok:getValue();
				if { val == '{' } then {
					depth: depth + 1;
				} else {
					if { val == '}' } then {
						depth: depth - 1;
					}
				}
			}
		}
		return bodyTokens;
	}

	## Parses a method body.
	##
	## @param params: The method's parameters.
	## @return: The body statements.
	Function of [Statement] is parseMethodBody([Parameter] is params){
		matchPunct(p: Punctuation:BLOCK_OPEN);
		local [Statement] is body: [];
		while { !checkPunct(p: Punctuation:BLOCK_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
			body:push(item: parseStatement());
		}
		:matchPunct(p: Punctuation:BLOCK_CLOSE);
		return body;
	}

	## Parses a bracketed `[T]` list type or `[K: V]` table type.
	local Function of Type is parseBracketType(){
		local Token is openTok: peek();
		advance();
		local Type is first: parseType();
		if { checkPunct(p: Punctuation:PAIR) } then {
			advance();
			local Type is val: parseType();
			matchPunct(p: Punctuation:BRACKET_CLOSE);
			local String is tName: plugins:tableType();
			if { tName == '' } then {
				addError(tok: openTok, message: "Table type shorthand '[K: V]' requires the 'specstruct' plugin.");
				tName: 'Table';
			}
			local Type is tnode: (name: tName);
			tnode:params: [first, val];
			return tnode;
		}
		matchPunct(p: Punctuation:BRACKET_CLOSE);
		local String is lName: plugins:listType();
		if { lName == '' } then {
			addError(tok: openTok, message: "List type shorthand '[T]' requires the 'specstruct' plugin.");
			lName: 'List';
		}
		local Type is lnode: (name: lName);
		lnode:params: [first];
		return lnode;
	}

	## Parses one type reference: a base name with optional `of`/`to`
	## generic arguments, or a bracketed list/table shorthand type.
	##
	## @return: The type descriptor.
	Function of Type is parseSingleType(){
		if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == Operator:SHL:value() } then {
			advance();
			local Type is inner: parseType();
			if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == Operator:SHR:value() } then {
				advance();
			} else {
				addError(tok: peek(), message: "Expected '>>' to close read-only type, found '{{peek():getValue()}}'");
			}
			return Type:readOnly(inner: inner);
		}
		if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == Operator:SHR:value() } then {
			advance();
			local Type is elem: parseType();
			if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == Operator:SHL:value() } then {
				advance();
			} else {
				addError(tok: peek(), message: "Expected '<<' to close queue type, found '{{peek():getValue()}}'");
			}
			return Type:queue(elem: elem);
		}
		if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == Operator:OR:value() } then {
			advance();
			local Type is inner: parseType();
			if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == Operator:OR:value() } then {
				advance();
			} else {
				addError(tok: peek(), message: "Expected '||' to close locked type, found '{{peek():getValue()}}'");
			}
			return Type:locked(inner: inner);
		}
		if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == '|' } then {
			advance();
			local Type is scalar: parseSingleType();
			if { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == '|' } then {
				advance();
			} else {
				addError(tok: peek(), message: "Expected '|' to close atomic scalar type, found '{{peek():getValue()}}'");
			}
			return Type:atomic(scalar: scalar);
		}
		if { checkPunct(p: Punctuation:GROUP_OPEN) } then {
			advance();
			local Type is inner: parseType();
			matchPunct(p: Punctuation:GROUP_CLOSE);
			return inner;
		}
		if { checkPunct(p: Punctuation:BRACKET_OPEN) } then {
			return parseBracketType();
		}
		if { checkPunct(p: Punctuation:ACCESSOR) } then {
			advance();
			return Type:selfType();
		}
		local Token is baseTok: advance();
		local Array of String is typeParts: Array([baseTok:getValue()]);

		# the qualified nested-class reference —
		# `Outer:Inner` chains consume the glued colon segments into the
		# type name, so declaration positions can spell the full path.
		while { checkPunct(p: Punctuation:ACCESSOR) && hasWhitespaceAfter(offset: 0) == false && peekAhead(offset: 1):getTokenKind() == TokenKind:IDENTIFIER } {
			advance();
			local Token is segTok: advance();
			typeParts:add(item: segTok:getValue());
		}
		local String is typeName: typeParts:join(separator: ':');

		if { checkPunct(p: Punctuation:BRACKET_OPEN) } then {
			advance();
			local [Type] is bParams: [];
			local Boolean is keepGoing: true;
			while { keepGoing && !checkPunct(p: Punctuation:BRACKET_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
				bParams:push(item: parseType());
				if { checkPunct(p: Punctuation:SEPARATOR) } then {
					advance();
				} else {
					keepGoing: false;
				}
			}
			:matchPunct(p: Punctuation:BRACKET_CLOSE);
			local Type is bNode: (name: typeName);
			bNode:params: bParams;
			return bNode;
		}

		local Type is resNode: (name: typeName);
		if { checkKeyword(kw: Keyword:OF) } then {
			advance();
			local [Type] is params: [];
			if { typeName == 'Function' } then {
				params:push(item: parseType());
			} else {
				params:push(item: parseSingleType());
			}

			resNode: (name: typeName);
			resNode:params: params;
		}

		if { typeName == 'Function' && isFnTypeParamList() } then {
			advance();
			local [Type] is fnPs: [];
			local Boolean is keepFn: true;
			while { keepFn && !checkPunct(p: Punctuation:GROUP_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
				fnPs:push(item: parseType());
				if { checkPunct(p: Punctuation:SEPARATOR) } then {
					advance();
				} else {
					keepFn: false;
				}
			}
			:matchPunct(p: Punctuation:GROUP_CLOSE);
			resNode:fnParams: fnPs;
			resNode:hasFnParams: true;
		}

		return resNode;
	}

	## True when the current '(' starts a typed Function parameter list in type
	## position (e.g. `Function(Int, String) is cb`) rather than an anonymous
	## function's parameter list (`local Function of Function(Int is x){ ... }`).
	local Function of Boolean is isFnTypeParamList(){
		if { !checkPunct(p: Punctuation:GROUP_OPEN) } then { return false; }
		local Int is depth: 0;
		local Int is off: 0;
		while { true } {
			local Token is t: peekAhead(offset: off);
			if { t:getTokenKind() == TokenKind:EOF } then { return false; }
			local String is v: t:getValue();
			if { v == Punctuation:GROUP_OPEN:value() } then {
				depth++;
			} else {
				if { v == Punctuation:GROUP_CLOSE:value() } then {
					depth--;
					if { depth == 0 } then {
						local Token is after: peekAhead(offset: off + 1);
						return after:getValue() != Punctuation:BLOCK_OPEN:value();
					}
				}
			}
			off++;
		}
		return false;
	}

	Function of Type is parseType(){
		local Type is first: parseSingleType();
		if { peek():getTokenKind() != TokenKind:SYMBOL || peek():getValue() != '|' } then {
			return first;
		}
		local [Type] is members: [];
		if { first:name == '|' } then {
			times first:params:length() { (Int is i)
				members:push(item: first:params:get(index: i));
			}
		} else {
			members:push(item: first);
		}
		while { peek():getTokenKind() == TokenKind:SYMBOL && peek():getValue() == '|' } {
			advance();
			local Type is nxt: parseSingleType();
			if { nxt:name == '|' } then {
				times nxt:params:length() { (Int is i)
					members:push(item: nxt:params:get(index: i));
				}
			} else {
				members:push(item: nxt);
			}
		}
		return Type:withParams(name: '|', params: members);
	}

	## Parses one statement.
	##
	local Function of Boolean is isForwardStatementStart(){
		if { !checkPunct(p: Punctuation:GROUP_OPEN) } then {
			return false;
		}
		local Int is depth: 0;
		local Int is off: 0;
		while { true } {
			local Token is tok: peekAhead(offset: off);
			local String is val: tok:getValue();
			if { tok:getTokenKind() == TokenKind:EOF } then {
				return false;
			}
			if { val == Punctuation:GROUP_OPEN:value() } then {
				depth++;
			} else {
				if { val == Punctuation:GROUP_CLOSE:value() } then {
					depth--;
					if { depth == 0 } then {
						local Token is afterTok: peekAhead(offset: off + 1);
						local String is afterVal: afterTok:getValue();
						return afterVal == Punctuation:TERMINATOR:value() || afterVal == Punctuation:BLOCK_CLOSE:value();
					}
				}
			}
			off++;
		}
		return false;
	}

	## @return: The statement node.
	Function of Statement is parseStatement(){
		local Int is startLine: peek():getLine();
		local Int is startCol: peek():getCol();

		# Merge-forward statement: `(arg, name: arg, ...)`.
		if { isForwardStatementStart() } then {
			return parseForwardStatement(startLine: startLine):setLine(line: startLine, col: startCol);
		}

		# Scoped callback statement: `as: call;` or `as (params): call;`.
		if { checkKeyword(kw: Keyword:AS) } then {
			return parseAsStatement(startLine: startLine):setLine(line: startLine, col: startCol);
		}

		if { atClassHeader() } then {
			local ClassInfo is cls: parseClass();
			local Statement is s: Statement:ClassDecl(nestedClass: cls);
			s:setLine(line: startLine, col: startCol);
			return s;
		}

		if { atEnumHeader() } then {
			local ClassInfo is edef: parseEnum();
			local Statement is s: Statement:ClassDecl(nestedClass: edef);
			s:setLine(line: startLine, col: startCol);
			return s;
		}


		if { checkKeyword(kw: Keyword:RETURN) } then {
			advance();
			if { checkKeyword(kw: Keyword:AS) } then {
				local Statement is asStmt: parseAsStatement(startLine: startLine);
				local Expression is asExpr: match(on: asStmt, when: [
					Statement:Expr: local Function of Expression(Expression is exprStmt){
						return exprStmt;
					},
					else: { return Expression:Unknown; }
				]);
				local Statement is s: Statement:Return(returnExpr: asExpr, hasReturnExpr: true);
				s:setLine(line: startLine, col: startCol);
				return s;
			}
			local Expression is retExpr: Expression:Unknown;
			local Boolean is hasExpr: false;
			if { !checkPunct(p: Punctuation:TERMINATOR) } then {
				retExpr: parseExpression();
				hasExpr: true;
			}
			:matchPunct(p: Punctuation:TERMINATOR);

			local Statement is s: Statement:Return(returnExpr: retExpr, hasReturnExpr: hasExpr);
			s:setLine(line: startLine, col: startCol);
			return s;
		}

		if { checkKeyword(kw: Keyword:LOCAL) } then {
			advance();
			local Type is vType: parseType();
			matchKeyword(kw: Keyword:IS);
			local Token is nameTok: advance();
			local String is name: nameTok:getValue();

			local Expression is initExpr: Expression:Unknown;
			local Boolean is hasInit: false;
			if { checkPunct(p: Punctuation:ASSIGN) } then {
				advance();
				initExpr: parseExpression();
				hasInit: true;
			}
			:matchPunct(p: Punctuation:TERMINATOR);

			local Statement is s: Statement:VarDecl(modifiers: ['local'], varType: vType, varName: name, initExpr: initExpr, hasInit: hasInit);
			s:setLine(line: startLine, col: startCol);
			return s;
		}

		# Expression or assignment: `target: value;` assigns, anything else
		# evaluates for effect.
		local Expression is expr: parseExpression();

		local Boolean is blockTerm: match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				return cd:endedWithBlock;
			},
			else: { false }
		]);
		if { !blockTerm && checkPunct(p: Punctuation:ASSIGN) } then {
			advance();
			local Expression is val: parseExpression();
			matchPunct(p: Punctuation:TERMINATOR);

			local Statement is s: Statement:Assign(assignTarget: expr, assignValue: val);
			s:setLine(line: startLine, col: startCol);
			return s;
		}

		if { blockTerm } then {
			if { checkPunct(p: Punctuation:TERMINATOR) } then {
				advance();
			}
		} else {
			if { !checkPunct(p: Punctuation:BLOCK_CLOSE) } then {
				matchPunct(p: Punctuation:TERMINATOR);
			}
		}
		local Statement is s: Statement:Expr(exprStmt: expr);
		s:setLine(line: startLine, col: startCol);
		return s;
	}

	## Parses a merge-forward statement: `(arg, name: arg, ...)`.
	##
	## Valid only inside `merge` methods (enforced by the checker).
	##
	## @param startLine: Source line of the opening parenthesis.
	## @return: The FORWARD statement.
	local Function of Statement is parseForwardStatement(Int is startLine){
		advance();
		local [NamedArg] is args: parseArgs();
		matchPunct(p: Punctuation:GROUP_CLOSE);
		if { checkPunct(p: Punctuation:TERMINATOR) } then {
			advance();
		}
		local Statement is s: Statement:Forward(forwardArgs: args);
		s:setLine(line: startLine);
		return s;
	}

	## Parses an `as` statement that desugars into a trailing callback:
	##   `as: callExpr;`
	##   `as (params): callExpr;`
	##   `as (params) of Type: callExpr;`
	##
	## The remainder of the enclosing block is collected into an anonymous
	## function and appended as a trailing positional argument to callExpr.
	##
	## @param startLine: Source line of the `as` keyword.
	## @return: The desugared EXPR statement holding the call.
	local Function of Statement is parseAsStatement(Int is startLine){
		advance();
		local [Parameter] is params: [];
		local Boolean is hasParams: false;
		if { checkPunct(p: Punctuation:GROUP_OPEN) } then {
			advance();
			hasParams: true;
			params: parseParams();
			matchPunct(p: Punctuation:GROUP_CLOSE);
		}
		local Type is returnType: (name: names:voidName());
		if { checkKeyword(kw: Keyword:OF) } then {
			advance();
			returnType: parseType();
		}
		if { checkPunct(p: Punctuation:ACCESSOR) } then {
			advance();
		} else {
			if { !hasParams } then {
				matchPunct(p: Punctuation:ACCESSOR);
			}
		}
		local Expression is callExpr: parseExpression();
		matchPunct(p: Punctuation:TERMINATOR);

		local [Statement] is closureBody: [];
		while { !checkPunct(p: Punctuation:BLOCK_CLOSE) && !check(kind: TokenKind:EOF, value: '') } {
			closureBody:push(item: parseStatement());
		}

		local Expression is anonFn: Expression:AnonFn(returnType: returnType, params: params, body: closureBody);

		local CallData is cd: match(on: callExpr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: {
				local [NamedArg] is emptyArgs: [];
				local CallData is created: match(on: callExpr, when: [
					Expression:FieldAccess: local Function of CallData(Expression is target, String is fieldName){
						return CallData(target: target, name: fieldName, args: emptyArgs);
					},
					Expression:Ident: local Function of CallData(String is name){
						local CallData is bareCd: (target: Expression:Ident(name: names:selfIdent()), name: name, args: emptyArgs);
						bareCd:isBareCall: true;
						return bareCd;
					},
					else: {
						CallData(target: callExpr, name: '', args: emptyArgs)
					}
				]);
				callExpr: Expression:Call(call: created);
				created
			}
		]);

		cd:args:push(item: NamedArg(name: '', value: anonFn));
		# §as: the remainder is not an argument — it fills the
		# callable's declared-but-unbound last Function parameter. The
		# marker keeps it out of overload selection.
		cd:scopedRemainder: true;

		local Statement is s: Statement:Expr(exprStmt: callExpr);
		s:setLine(line: startLine);
		return s;
	}

	## Parses one full expression (entry at the loosest precedence).
	##
	## @return: The expression node.
	Function of Expression is parseExpression(){
		return ExprParser(parser: :):parseExpression();
	}

	## Returns the current template nesting depth.
	Function of Int is getTemplateDepth(){
		return templateDepth;
	}

	## Next byte position in `raw` after `expandUnicodeEscape` completes.
	## Desugars template-family string content ("..." and backtick heredocs).
	Function of Expression is expandFancyString(String is raw, Token is originTok, Int is depth){
		return tplExpander:expandFancyString(raw: raw, originTok: originTok, depth: depth, parser: :);
	}
}
