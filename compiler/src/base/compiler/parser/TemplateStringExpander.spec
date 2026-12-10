#! Package base:compiler:parser
#! Expands template-family strings ("..." and backtick heredocs): handles
#! escape sequences (`\n`, `\uXXXX`, `\u{...}`) and `{{expr}}` interpolation
#! holes by sub-lexing/sub-parsing each hole expression.

Class is TemplateStringExpander{
	replace [String] is namespace: ['base', 'compiler', 'parser'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', [Lexer, Token, TokenKind]],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'parser', [Parser, TemplateEscapes]],
		['base', 'compiler', ErrorText],
		['base', 'struct', Array],
		['base', 'iterator']
	];

	local ErrorText is errText: ();
	local Int is unicodeEscEndPos: 0;
	local Int is holeScanEndPos: 0;
	local Boolean is holeScanClosed: false;

	## Maps a single hex character to 0..15, or -1 if not hex.
	Function of Int is hexDigitVal(String is ch){
		if { ch:length() == 0 } then { return -1; }
		local Int is b: ch:charCodeAt(index: 0, default: -1);
		if { b >= 48 && b <= 57 } then { return b - 48; }
		if { b >= 97 && b <= 102 } then { return b - 97 + 10; }
		if { b >= 65 && b <= 70 } then { return b - 65 + 10; }
		return -1;
	}

	## Parses `\u{...}` starting at [uPos] (where `raw[uPos] == '{'`).
	local Function of String is expandBracedUnicode(String is raw, Int is uPos, Token is originTok, Parser is parser){
		local Int is rlen: raw:length();
		local Int is p: uPos + 1;
		local Int is digits: 0;
		local Int is val: 0;
		local Boolean is closed: false;
		local Boolean is badChar: false;
		while { p < rlen && !closed && !badChar } {
			local String is ch: raw:charAt(index: p, default: '');
			if { ch == '}' } then {
				closed: true;
				p: p + 1;
			} else {
				local Int is d: hexDigitVal(ch: ch);
				if { d < 0 } then {
					badChar: true;
				} else {
					digits: digits + 1;
					if { digits <= 6 } then { val: (val * 16) + d; }
					p: p + 1;
				}
			}
		}
		unicodeEscEndPos: p;
		if { !closed || badChar || digits == 0 || digits > 6 } then {
			parser:addError(tok: originTok, message: "Invalid Unicode escape: \\u{...} requires 1 to 6 hexadecimal digits.");
			return '';
		}
		if { val > 1114111 } then {
			parser:addError(tok: originTok, message: "Invalid Unicode escape: code point exceeds maximum U+10FFFF.");
			return '';
		}
		if { val >= 55296 && val <= 57343 } then {
			parser:addError(tok: originTok, message: "Invalid Unicode escape: lone surrogate code points (U+D800..U+DFFF) are not valid Unicode scalar values.");
			return '';
		}
		return String:fromCodePoint(code: val);
	}

	## Parses `\uXXXX` or `\u{...}` starting immediately after `\u` at [uPos].
	Function of String is expandUnicodeEscape(String is raw, Int is uPos, Token is originTok, Parser is parser){
		local Int is rlen: raw:length();
		if { uPos >= rlen } then {
			unicodeEscEndPos: uPos;
			parser:addError(tok: originTok, message: "Invalid Unicode escape: expected 4 hex digits (\\uXXXX) or braced hex (\\u{...}).");
			return '';
		}
		if { raw:charAt(index: uPos, default: '') == '{' } then {
			return expandBracedUnicode(raw: raw, uPos: uPos, originTok: originTok, parser: parser);
		}
		if { uPos + 4 > rlen } then {
			unicodeEscEndPos: rlen;
			parser:addError(tok: originTok, message: "Invalid Unicode escape: \\uXXXX requires 4 hexadecimal digits.");
			return '';
		}
		local Int is val4: 0;
		local Int is k: 0;
		local Boolean is ok4: true;
		while { k < 4 } {
			local Int is d: hexDigitVal(ch: raw:charAt(index: uPos + k, default: ''));
			if { d < 0 } then { ok4: false; } else { val4: (val4 * 16) + d; }
			k: k + 1;
		}
		unicodeEscEndPos: uPos + 4;
		if { !ok4 } then {
			parser:addError(tok: originTok, message: "Invalid Unicode escape: \\uXXXX requires 4 hexadecimal digits.");
			return '';
		}
		if { val4 >= 55296 && val4 <= 57343 } then {
			parser:addError(tok: originTok, message: "Invalid Unicode escape: lone surrogate code points (U+D800..U+DFFF) are not valid Unicode scalar values.");
			return '';
		}
		return String:fromCodePoint(code: val4);
	}

	## Expands escape sequences without interpolating `{{...}}` holes (used at template depth > 0).
	Function of String is expandEscapesOnly(String is raw, Token is originTok, Parser is parser){
		local Array of String is parts: Array();
		local Int is pos: 0;
		local Int is rlen: raw:length();
		local TemplateEscapes is esc: ();
		while { pos < rlen } {
			local String is ch: raw:charAt(index: pos, default: '');
			pos: pos + 1;
			if { ch == "\\" } then {
				if { pos < rlen } then {
					local String is nextCh: raw:charAt(index: pos, default: '');
					pos: pos + 1;
					if { nextCh == 'u' } then {
						parts:add(item: expandUnicodeEscape(raw: raw, uPos: pos, originTok: originTok, parser: parser));
						pos: unicodeEscEndPos;
					} else {
						parts:add(item: esc:expand(escaped: nextCh));
					}
				} else {
					parts:add(item: "\\");
				}
			} else {
				parts:add(item: ch);
			}
		}
		return parts:join(separator: '');
	}

	## Scans from just after `{{` at [startPos] to the matching `}}`, respecting nested braces and quotes.
	local Function of String is scanHole(String is raw, Int is startPos){
		local Array of String is holeParts: Array();
		local Int is pos: startPos;
		local Int is rlen: raw:length();
		local String is quoteCh: '';
		local Int is braceDepth: 0;
		holeScanClosed: false;
		while { pos < rlen && !holeScanClosed } {
			local String is ch: raw:charAt(index: pos, default: '');
			if { quoteCh != '' } then {
				holeParts:add(item: ch);
				pos: pos + 1;
				if { ch == "\\" && pos < rlen } then {
					holeParts:add(item: raw:charAt(index: pos, default: ''));
					pos: pos + 1;
				} else { if { ch == quoteCh } then {
					quoteCh: '';
				} }
			} else { if { ch == '\'' || ch == '"' } then {
				quoteCh: ch;
				holeParts:add(item: ch);
				pos: pos + 1;
			} else { if { ch == "{" } then {
				braceDepth: braceDepth + 1;
				holeParts:add(item: ch);
				pos: pos + 1;
			} else { if { ch == "}" && braceDepth > 0 } then {
				braceDepth: braceDepth - 1;
				holeParts:add(item: ch);
				pos: pos + 1;
			} else { if { ch == "}" && pos + 1 < rlen && raw:charAt(index: pos + 1, default: '') == "}" } then {
				holeScanClosed: true;
				pos: pos + 2;
			} else {
				holeParts:add(item: ch);
				pos: pos + 1;
			} } } } }
		}
		holeScanEndPos: pos;
		return holeParts:join(separator: '');
	}

	## Desugars template-family string content ("..." and backtick heredocs).
	Function of Expression is expandFancyString(String is raw, Token is originTok, Int is depth, Parser is parser){
		if { depth > 0 } then {
			return Expression:StringLit(value: expandEscapesOnly(raw: raw, originTok: originTok, parser: parser));
		}

		local Int is sPos: 0;
		local Int is rlen: raw:length();
		local Array of String is litParts: Array();
		local Array of String is lits: Array();
		local Array of String is holes: Array();
		local TemplateEscapes is esc: ();

		while { sPos < rlen } {
			local String is ch: raw:charAt(index: sPos, default: '');
			if { ch == "{" && sPos + 1 < rlen && raw:charAt(index: sPos + 1, default: '') == "{" } then {
				lits:add(item: litParts:join(separator: ''));
				litParts: Array();
				local String is holeTxt: scanHole(raw: raw, startPos: sPos + 2);
				sPos: holeScanEndPos;
				if { !holeScanClosed } then {
					parser:addError(tok: originTok, message: errText:errUnterminatedTemplateHole());
					return Expression:StringLit(value: '');
				}
				holes:add(item: holeTxt);
			} else { if { ch == "\\" } then {
				if { sPos + 1 < rlen } then {
					local String is nextCh: raw:charAt(index: sPos + 1, default: '');
					if { nextCh == 'u' } then {
						litParts:add(item: expandUnicodeEscape(raw: raw, uPos: sPos + 2, originTok: originTok, parser: parser));
						sPos: unicodeEscEndPos;
					} else {
						litParts:add(item: esc:expand(escaped: nextCh));
						sPos: sPos + 2;
					}
				} else {
					litParts:add(item: "\\");
					sPos: sPos + 1;
				}
			} else {
				litParts:add(item: ch);
				sPos: sPos + 1;
			} }
		}

		lits:add(item: litParts:join(separator: ''));
		if { holes:length() == 0 } then { return Expression:StringLit(value: lits:get(index: 0)); }

		local [Expression] is parts: [];
		local String is lead: lits:get(index: 0);
		if { lead:length() > 0 } then {
			parts:push(item: Expression:StringLit(value: lead));
		}
		local Int is k: 0;
		repeat holes:length() {
			parts:push(item: parseTemplateExpression(text: holes:get(index: k), parser: parser));
			local String is seg: lits:get(index: k + 1);
			if { seg:length() > 0 } then {
				parts:push(item: Expression:StringLit(value: seg));
			}
			k: k + 1;
		}
		if { parts:length() == 1 } then {
			return Expression:Binary(op: '.', left: Expression:StringLit(value: ''), right: parts:get(index: 0));
		}
		local Expression is acc: parts:get(index: 0);
		local Int is pi: 1;
		while { pi < parts:length() } {
			acc: Expression:Binary(op: '.', left: acc, right: parts:get(index: pi));
			pi: pi + 1;
		}
		return acc;
	}

	## Parses one template hole's text as a full Spec expression.
	Function of Expression is parseTemplateExpression(String is text, Parser is parser){
		local Expression is emptyE: Expression:StringLit(value: '');
		if { text:trim():length() == 0 } then {
			parser:addError(tok: parser:peek(), message: errText:errEmptyTemplateExpression());
			return emptyE;
		}
		local Lexer is subLexer: (source: text);
		local [Token] is subTokens: subLexer:tokenize();
		if { subLexer:hasErrors() } then {
			parser:addError(tok: parser:peek(), message: errText:errInvalidTemplateExpression());
			return emptyE;
		}
		local Parser is subParser: (tokens: subTokens);
		subParser:setTemplateDepth(depth: 1);
		local Expression is e: subParser:parseExpression();
		if { subParser:hasErrors() || subParser:peek():getTokenKind() != TokenKind:EOF } then {
			parser:addError(tok: parser:peek(), message: errText:errInvalidTemplateExpression());
			return emptyE;
		}
		return e;
	}
}
