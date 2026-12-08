#! Package base:scrap
#! Data-driven syntax highlighter base for tag-based markup languages (HTML, XML), inheriting [Highlighter].

Class of Highlighter is MarkupHighlighter{
	replace [String] is namespace: ['base', 'wardrobe', 'highlighter'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'wardrobe', 'highlighter', Highlighter]
	];

	String is langId: 'xml';
	String is langDisplay: 'XML';
	Array of String is extensions: Array();

	## Initializes a new [MarkupHighlighter] instance with [langId], [langDisplay], [extensions].
	replace Function is init(
		String is langId: 'xml',
		String is langDisplay: 'XML',
		Array of String is extensions: Array()
	){
		:langId: langId;
		:langDisplay: langDisplay;
		:extensions: extensions;
	}

	## Computes/returns language id (`String`).
	replace Function of String is languageId(){
		return langId;
	}

	## Computes/returns display name (`String`).
	replace Function of String is displayName(){
		return langDisplay;
	}

	## Performs matches extension ([lowPath]), returning `true` on success.
	replace Function of Boolean is matchesExtension(String is lowPath){
		local Int is i: 0;
		while { i < extensions:length() } {
			if { endsWith(s: lowPath, suffix: extensions:get(index: i)) } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Returns a fresh copy of this [MarkupHighlighter].
	replace Function of Highlighter is clone(){
		return MarkupHighlighter(
			langId: langId,
			langDisplay: langDisplay,
			extensions: extensions
		) as Highlighter;
	}

	local Function of Boolean is isTagNameChar(Int is b){
		return isIdentChar(b: b) || b == 45 || b == 58 || b == 46;
	}

	local Function of Int is paintTagAttributes(
		DrawContext is ctx,
		SyntaxTheme is theme,
		Int is startCurX,
		Int is y,
		String is lineStr,
		Int is startI,
		Int is fpx,
		Array of Int is outPos
	){
		local Int is len: lineStr:length();
		local Int is curX: startCurX;
		local Int is i: startI;
		local Boolean is inTag: true;
		while { i < len && inTag } {
			local Int is tb: lineStr:byteAt(index: i) & 255;
			if { tb == 62 } then {
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: '>', color: theme:synPunct, fpx: fpx, bold: false, italic: false);
				i: i + 1;
				inTag: false;
			} else { if { (tb == 47 || tb == 63) && i + 1 < len && (lineStr:byteAt(index: i + 1) & 255) == 62 } then {
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: i + 2), color: theme:synPunct, fpx: fpx, bold: false, italic: false);
				i: i + 2;
				inTag: false;
			} else { if { tb == 34 || tb == 39 } then {
				local Int is q: tb;
				local Int is sj: i + 1;
				local Boolean is closedStr: false;
				while { sj < len && !closedStr } {
					if { (lineStr:byteAt(index: sj) & 255) == q } then { closedStr: true; }
					sj: sj + 1;
				}
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: sj), color: theme:synString, fpx: fpx, bold: false, italic: true);
				i: sj;
			} else { if { isTagNameChar(b: tb) } then {
				local Int is aj: i + 1;
				while { aj < len && isTagNameChar(b: lineStr:byteAt(index: aj) & 255) } { aj: aj + 1; }
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: aj), color: theme:synType, fpx: fpx, bold: true, italic: false);
				i: aj;
			} else { if { tb == 61 } then {
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: '=', color: theme:synPunct, fpx: fpx, bold: false, italic: false);
				i: i + 1;
			} else {
				local Int is wj: i + 1;
				local Boolean is stopWs: false;
				while { wj < len && !stopWs } {
					local Int is wb: lineStr:byteAt(index: wj) & 255;
					if { wb == 62 || wb == 47 || wb == 63 || wb == 34 || wb == 39 || wb == 61 || isTagNameChar(b: wb) } then {
						stopWs: true;
					} else {
						wj: wj + 1;
					}
				}
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: wj), color: theme:textPrimary, fpx: fpx, bold: false, italic: false);
				i: wj;
			} } } } }
		}
		outPos:set(index: 0, item: i);
		return curX;
	}

	## Executes paint line with [ctx], [theme], [x], [y], ....
	replace Function is paintLine(DrawContext is ctx, SyntaxTheme is theme, Int is x, Int is y, String is lineStr, Int is fpx){
		local Int is len: lineStr:length();
		local Int is i: 0;
		local Int is curX: x;
		while { i < len } {
			local Int is b: lineStr:byteAt(index: i) & 255;
			if { b == 60 } then {
				## <!-- comment -->
				if { i + 3 < len && (lineStr:byteAt(index: i + 1) & 255) == 33 && (lineStr:byteAt(index: i + 2) & 255) == 45 &&
					(lineStr:byteAt(index: i + 3) & 255) == 45 } then {
					local Int is j: i + 4;
					local Boolean is closedCmt: false;
					while { j < len && !closedCmt } {
						if { j + 2 < len && (lineStr:byteAt(index: j) & 255) == 45 && (lineStr:byteAt(index: j + 1) & 255) == 45 &&
							(lineStr:byteAt(index: j + 2) & 255) == 62 } then {
							j: j + 3;
							closedCmt: true;
						} else {
							j: j + 1;
						}
					}
					curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: j), color: theme:synComment, fpx: fpx, bold: false, italic: true);
					i: j;
				} else {
					## Opening bracket: <, </, <?, <!
					local Int is openEnd: i + 1;
					if { openEnd < len } then {
						local Int is nb: lineStr:byteAt(index: openEnd) & 255;
						if { nb == 47 || nb == 63 || nb == 33 } then {
							openEnd: openEnd + 1;
						}
					}
					curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: openEnd), color: theme:synPunct, fpx: fpx, bold: false, italic: false);
					i: openEnd;

					## Tag name
					if { i < len && isTagNameChar(b: lineStr:byteAt(index: i) & 255) } then {
						local Int is tj: i + 1;
						while { tj < len && isTagNameChar(b: lineStr:byteAt(index: tj) & 255) } {
							tj: tj + 1;
						}
						curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: tj), color: theme:synKeyword, fpx: fpx, bold: true, italic: false);
						i: tj;
					}

					## Attributes until > or end of line
					local Array of Int is posOut: Array([i]);
					curX: paintTagAttributes(ctx: ctx, theme: theme, startCurX: curX, y: y, lineStr: lineStr, startI: i, fpx: fpx, outPos: posOut);
					i: posOut:get(index: 0);
				}
			} else { if { b == 38 } then {
				local Int is ej: i + 1;
				while { ej < len && ej < i + 16 && (isIdentChar(b: lineStr:byteAt(index: ej) & 255) || (lineStr:byteAt(index: ej) & 255) == 35) } {
					ej: ej + 1;
				}
				if { ej < len && (lineStr:byteAt(index: ej) & 255) == 59 } then {
					ej: ej + 1;
					curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: ej), color: theme:synNumber, fpx: fpx, bold: false, italic: false);
					i: ej;
				} else {
					curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: '&', color: theme:textPrimary, fpx: fpx, bold: false, italic: false);
					i: i + 1;
				}
			} else {
				local Int is pj: i + 1;
				local Boolean is stopPlain: false;
				while { pj < len && !stopPlain } {
					local Int is pb: lineStr:byteAt(index: pj) & 255;
					if { pb == 60 || pb == 38 } then {
						stopPlain: true;
					} else {
						pj: pj + 1;
					}
				}
				curX: drawSpan(ctx: ctx, curX: curX, y: y, seg: lineStr:substring(start: i, end: pj), color: theme:textPrimary, fpx: fpx, bold: false, italic: false);
				i: pj;
			} }
		}
	}
}
