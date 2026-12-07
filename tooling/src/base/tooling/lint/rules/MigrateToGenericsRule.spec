#! Package base:tooling:lint:rules
#! TEMPORARY migration rule (Step 4 -> removed in Step 6): rewrites legacy
#! `of ... to ...` generic types and declarations to `Map of V` (when key is
#! `String`) or `Type[A, B]`.

Class of LintRule is MigrateToGenericsRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'compiler', 'lexer', [Lexer, Token, TokenKind, Keyword]]
	];

	replace Function of String is id(){
		return 'migrate-to-generics';
	}

	replace Function of String is description(){
		return 'Temporary migration rule: rewrites `Map of String to V` -> `Map of V` and `X of A to B` -> `X[A, B]`.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	## Scans forward from [startIdx] over one single-type expression (`parseSingleType`),
	## returning the inclusive index of its last token, or -1 if it contains a nested `to`
	## (which will be fixed on an inner pass first).
	local Function of Int is scanSingleTypeEnd([Token] is toks, Int is startIdx){
		local Int is n: toks:length();
		if({ startIdx >= n }, { return -1; });
		local Token is t0: toks:get(index: startIdx);
		local String is v0: t0:getValue();
		if({ v0 == '[' || v0 == '(' }, {
			local String is openCh: v0;
			local String is closeCh: if({ v0 == '[' }, { ']' }, { ')' });
			local Int is depth: 1;
			local Int is j: startIdx + 1;
			while({ j < n && depth > 0 }, {
				local Token is tj: toks:get(index: j);
				if({ tj:getTokenKind() == TokenKind:KEYWORD && tj:getValue() == Keyword:TO:value() }, {
					return -1;
				});
				local String is vj: tj:getValue();
				if({ vj == openCh }, { depth: depth + 1; });
				if({ vj == closeCh }, { depth: depth - 1; });
				j: j + 1;
			});
			if({ depth != 0 }, { return -1; });
			return j - 1;
		});
		if({ t0:getTokenKind() != TokenKind:IDENTIFIER }, {
			return -1;
		});
		local Int is cur: startIdx;
		# Consume glued `:Sub` nested-type segments.
		while({ cur + 2 < n
			&& toks:get(index: cur + 1):getValue() == ':'
			&& toks:get(index: cur + 2):getTokenKind() == TokenKind:IDENTIFIER
			&& toks:get(index: cur + 1):getLine() == toks:get(index: cur):getLine()
			&& toks:get(index: cur + 1):getCol() == toks:get(index: cur):getCol() + toks:get(index: cur):getValue():length() }, {
			cur: cur + 2;
		});
		# Consume trailing bracketed args `[T1, T2, ...]`.
		if({ cur + 1 < n && toks:get(index: cur + 1):getValue() == '[' }, {
			local Int is bEnd: scanSingleTypeEnd(toks: toks, startIdx: cur + 1);
			if({ bEnd < 0 }, { return -1; });
			return bEnd;
		});
		# Consume trailing `of <SingleType>` (if not followed by nested `to`).
		if({ cur + 1 < n
			&& toks:get(index: cur + 1):getTokenKind() == TokenKind:KEYWORD
			&& toks:get(index: cur + 1):getValue() == Keyword:OF:value() }, {
			local Int is innerEnd: scanSingleTypeEnd(toks: toks, startIdx: cur + 2);
			if({ innerEnd < 0 }, { return -1; });
			if({ innerEnd + 1 < n
				&& toks:get(index: innerEnd + 1):getTokenKind() == TokenKind:KEYWORD
				&& toks:get(index: innerEnd + 1):getValue() == Keyword:TO:value() }, {
				return -1;
			});
			return innerEnd;
		});
		return cur;
	}

	## Finds the matching `of` token index before `toIdx`, or -1 if not a `X of A to B` form.
	local Function of Int is findMatchingOf([Token] is toks, Int is toIdx){
		local Int is depth: 0;
		local Int is j: toIdx - 1;
		while({ j >= 1 }, {
			local Token is tj: toks:get(index: j);
			local String is vj: tj:getValue();
			if({ vj == ']' || vj == ')' }, {
				depth: depth + 1;
			}, {
				if({ vj == '[' || vj == '(' }, {
					depth: depth - 1;
					if({ depth < 0 }, { return -1; });
				}, {
					if({ depth == 0 }, {
						if({ tj:getTokenKind() == TokenKind:KEYWORD && vj == Keyword:OF:value() }, {
							return j;
						});
						if({ vj == ';' || vj == '{' || vj == '}' || vj == ',' }, {
							return -1;
						});
					});
				});
			});
			j: j - 1;
		});
		return -1;
	}

	replace Function is checkSource(String is source, [LintIssue] is issues){
		local Lexer is lex: Lexer(source: source);
		local [Token] is toks: lex:tokenize();
		local Int is n: toks:length();
		local Int is i: 0;
		while({ i < n }, {
			local Token is t: toks:get(index: i);
			if({ t:getTokenKind() == TokenKind:KEYWORD && t:getValue() == Keyword:TO:value() }, {
				local Int is ofIdx: findMatchingOf(toks: toks, toIdx: i);
				if({ ofIdx >= 1 }, {
					local String is baseName: toks:get(index: ofIdx - 1):getValue();
					issues:push(item: LintIssue(
						line: t:getLine(),
						isWarning: false,
						message: "Legacy 'of ... to ...' generic syntax on '{{baseName}}'; migrate to '{{baseName}} of V' or '{{baseName}}[A, B]'."
					));
				});
			});
			i: i + 1;
		});
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Lexer is lex: Lexer(source: source);
		local [Token] is toks: lex:tokenize();
		local Int is n: toks:length();
		local Int is i: 0;
		while({ i < n }, {
			local Token is toTok: toks:get(index: i);
			if({ toTok:getTokenKind() == TokenKind:KEYWORD && toTok:getValue() == Keyword:TO:value() }, {
				local Int is ofIdx: findMatchingOf(toks: toks, toIdx: i);
				if({ ofIdx >= 1 && ofIdx + 1 < i && i + 1 < n }, {
					local Token is baseTok: toks:get(index: ofIdx - 1);
					local Token is aStartTok: toks:get(index: ofIdx + 1);
					local Token is aEndTok: toks:get(index: i - 1);
					local Token is bStartTok: toks:get(index: i + 1);
					local Boolean is isDecl: ofIdx >= 2
						&& toks:get(index: ofIdx - 2):getTokenKind() == TokenKind:KEYWORD
						&& toks:get(index: ofIdx - 2):getValue() == Keyword:IS:value()
						&& ((ofIdx >= 3 && (toks:get(index: ofIdx - 3):getValue() == 'Class' || toks:get(index: ofIdx - 3):getValue() == 'Enum'))
							|| (ofIdx >= 5 && toks:get(index: ofIdx - 4):getValue() == 'of'));

					if({ !isDecl && baseTok:getValue() == 'Map' && ofIdx + 1 == i - 1 && aStartTok:getValue() == 'String' }, {
						# Fast-path default: `Map of String to V` -> `Map of V`.
						# Delete from start of `String` through start of `V`.
						local Int is delStartCol: aStartTok:getCol() - 1;
						local Int is delEndCol: bStartTok:getCol() - 1;
						fixes:push(item: LintFix(
							ruleId: id(),
							title: 'Simplify Map of String to V -> Map of V',
							safe: true,
							edits: [TextEdit(
								startLine: aStartTok:getLine(),
								startCol: delStartCol,
								endLine: bStartTok:getLine(),
								endCol: delEndCol,
								newText: ''
							)]
						));
					}, {
						local Int is bEndIdx: scanSingleTypeEnd(toks: toks, startIdx: i + 1);
						if({ bEndIdx >= i + 1 }, {
							local Token is bEndTok: toks:get(index: bEndIdx);
							local Int is e1Start: baseTok:getCol() - 1 + baseTok:getValue():length();
							local Int is e1End: aStartTok:getCol() - 1;
							local Int is e2Start: aEndTok:getCol() - 1 + aEndTok:getValue():length();
							local Int is e2End: bStartTok:getCol() - 1;
							local Int is e3Col: bEndTok:getCol() - 1 + bEndTok:getValue():length();
							fixes:push(item: LintFix(
								ruleId: id(),
								title: "Migrate '{{baseTok:getValue()}} of A to B' -> '{{baseTok:getValue()}}[A, B]'",
								safe: true,
								edits: [
									TextEdit(startLine: baseTok:getLine(), startCol: e1Start, endLine: aStartTok:getLine(), endCol: e1End, newText: '['),
									TextEdit(startLine: aEndTok:getLine(), startCol: e2Start, endLine: bStartTok:getLine(), endCol: e2End, newText: ', '),
									TextEdit(startLine: bEndTok:getLine(), startCol: e3Col, endLine: bEndTok:getLine(), endCol: e3Col, newText: ']')
								]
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
