#! Package base:wardrobe:highlighter
#! Syntax highlighter for Spec source files (`.spec`), inheriting [Highlighter].

Class of Highlighter is HighlighterSpec{
	replace [String] is namespace: ['base', 'wardrobe', 'highlighter'];

	merge [[String]] is using: [
		['base', 'wardrobe', 'highlighter', Highlighter]
	];

	## Computes/returns language id (`String`).
	replace Function of String is languageId(){
		return 'spec';
	}

	## Computes/returns display name (`String`).
	replace Function of String is displayName(){
		return 'Spec';
	}

	## Returns a fresh copy of this [HighlighterSpec].
	replace Function of Highlighter is clone(){
		return HighlighterSpec() as Highlighter;
	}

	## Performs matches extension ([lowPath]), returning `true` on success.
	replace Function of Boolean is matchesExtension(String is lowPath){
		return endsWith(s: lowPath, suffix: '.spec');
	}

	local Function of Boolean is isKeyword(String is w){
		return w == 'Class' || w == 'Enum' || w == 'Function' || w == 'replace' || w == 'merge'
			|| w == 'held' || w == 'local' || w == 'contained' || w == 'is' || w == 'of'
			|| w == 'as' || w == 'return' || w == 'if' || w == 'then' || w == 'else' || w == 'finally' || w == 'unless' || w == 'while' || w == 'repeat' || w == 'times' || w == 'range' || w == 'downto'
			|| w == 'match' || w == 'true' || w == 'false' || w == 'namespace' || w == 'using';
	}

	local Function of Boolean is isHexDigit(Int is b){
		return isDigit(b: b) || (b >= 97 && b <= 102) || (b >= 65 && b <= 70);
	}

	local Function of Int is scanDelimitedString(String is lineStr, Int is start, Int is len, Int is quoteByte){
		local Int is j: start + 1;
		local Boolean is closedStr: false;
		while { j < len && !closedStr } {
			local Int is ch: lineStr:byteAt(index: j) & 255;
			if { ch == 92 && j + 1 < len } then {
				j: j + 2;
			} else {
				if { ch == quoteByte } then {
					j: j + 1;
					closedStr: true;
				} else {
					j: j + 1;
				}
			}
		}
		return j;
	}

	local Function of Int is scanTripleString(String is lineStr, Int is start, Int is len, Int is quoteByte){
		local Int is j: start + 3;
		local Boolean is closedStr: false;
		while { j < len && !closedStr } {
			if { j + 2 < len
				&& (lineStr:byteAt(index: j) & 255) == quoteByte
				&& (lineStr:byteAt(index: j + 1) & 255) == quoteByte
				&& (lineStr:byteAt(index: j + 2) & 255) == quoteByte } then {
				j: j + 3;
				closedStr: true;
			} else {
				j: j + 1;
			}
		}
		return j;
	}

	local Function of Int is scanNumber(String is lineStr, Int is start, Int is len){
		local Int is j: start + 1;
		if { (lineStr:byteAt(index: start) & 255) == 48 && j < len } then {
			local Int is pfx: lineStr:byteAt(index: j) & 255;
			if { pfx == 120 || pfx == 88 || pfx == 98 || pfx == 66 || pfx == 111 || pfx == 79 } then {
				j: j + 1;
				while { j < len && (isHexDigit(b: lineStr:byteAt(index: j) & 255) || (lineStr:byteAt(index: j) & 255) == 95) } {
					j: j + 1;
				}
				return j;
			}
		}
		while { j < len && (isDigit(b: lineStr:byteAt(index: j) & 255) || (lineStr:byteAt(index: j) & 255) == 46 || (lineStr:byteAt(index: j) & 255) == 95) } {
			j: j + 1;
		}
		return j;
	}

	## Executes paint line with [ctx], [theme], [x], [y], ....
	replace Function is paintLine(DrawContext is ctx, SyntaxTheme is theme, Int is x, Int is y, String is lineStr, Int is fpx){
		local Int is len: lineStr:length();
		local Int is i: 0;
		local Int is curX: x;
		while { i < len } {
			local Int is b: lineStr:byteAt(index: i) & 255;
			if { b == 35 } then {
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: len), color: theme:synComment, fpx: fpx, bold: false, italic: true);
				return;
			}
			local Boolean is isTripleSingle: b == 39 && i + 2 < len
				&& (lineStr:byteAt(index: i + 1) & 255) == 39
				&& (lineStr:byteAt(index: i + 2) & 255) == 39;
			local Boolean is isTripleBacktick: b == 96 && i + 2 < len
				&& (lineStr:byteAt(index: i + 1) & 255) == 96
				&& (lineStr:byteAt(index: i + 2) & 255) == 96;
			if { isTripleSingle || isTripleBacktick } then {
				local Int is j: scanTripleString(lineStr: lineStr, start: i, len: len, quoteByte: b);
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: j), color: theme:synString, fpx: fpx, bold: false, italic: true);
				i: j;
			} else { if { b == 39 || b == 34 } then {
				local Int is j: scanDelimitedString(lineStr: lineStr, start: i, len: len, quoteByte: b);
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: j), color: theme:synString, fpx: fpx, bold: false, italic: true);
				i: j;
			} else { if { isDigit(b: b) } then {
				local Int is j: scanNumber(lineStr: lineStr, start: i, len: len);
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: j), color: theme:synNumber, fpx: fpx, bold: false, italic: false);
				i: j;
			} else { if { isAlpha(b: b) } then {
				local Int is j: i + 1;
				while { j < len && isIdentChar(b: lineStr:byteAt(index: j) & 255) } {
					j: j + 1;
				}
				local String is word: lineStr:substring(start: i, end: j);
				if { isKeyword(w: word) } then {
					curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: word, color: theme:synKeyword, fpx: fpx, bold: true, italic: false);
				} else {
					if { b >= 65 && b <= 90 } then {
						curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: word, color: theme:synType, fpx: fpx, bold: true, italic: false);
					} else {
						curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: word, color: theme:textPrimary, fpx: fpx, bold: false, italic: false);
					}
				}
				i: j;
			} else { if { b == 123 || b == 125 || b == 91 || b == 93 || b == 40 || b == 41 || b == 58 || b == 59 || b == 44 || b == 46 } then {
				local Int is j: i + 1;
				local Boolean is keepPunct: true;
				while { j < len && keepPunct } {
					local Int is pb: lineStr:byteAt(index: j) & 255;
					if { pb == 123 || pb == 125 || pb == 91 || pb == 93 || pb == 40 || pb == 41 || pb == 58 || pb == 59 || pb == 44 || pb == 46 } then {
						j: j + 1;
					} else {
						keepPunct: false;
					}
				}
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: j), color: theme:synPunct, fpx: fpx, bold: false, italic: false);
				i: j;
			} else {
				local Int is j: i + 1;
				local Boolean is stopPlain: false;
				while { j < len && !stopPlain } {
					local Int is nb: lineStr:byteAt(index: j) & 255;
					if { nb == 35 || nb == 39 || nb == 34 || nb == 96 || isDigit(b: nb) || isAlpha(b: nb) || nb == 123 || nb == 125 || nb == 91 || nb == 93 || nb == 40 || nb == 41 ||
						nb == 58 || nb == 59 || nb == 44 || nb == 46 } then {
						stopPlain: true;
					} else {
						j: j + 1;
					}
				}
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: j), color: theme:textPrimary, fpx: fpx, bold: false, italic: false);
				i: j;
			} } } } }
		}
	}
}
