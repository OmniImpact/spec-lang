#! Package base:wardrobe
#! Pure, headless text document buffer and selection/span-editing model backing [TextView].
#! Contains zero UI or rendering dependencies so editing semantics can be unit-tested directly.

Class is TextDocument{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array]
	];

	Array of String is lines: Array(['']);

	## Initializes a [TextDocument] from raw UTF-8 [text].
	replace Function is init(String is text: ''){
		setText(raw: text);
	}

	## Replaces the document contents by splitting [raw] on `\n` (stripping trailing `\r`).
	Function is setText(String is raw){
		lines: Array();
		local Int is start: 0;
		local Int is i: 0;
		local Int is n: raw:length();
		while { i < n } {
			if { raw:byteAt(index: i) == 10 } then {
				local Int is endIdx: i;
				if { endIdx > start && raw:byteAt(index: endIdx - 1) == 13 } then { endIdx: endIdx - 1; }
				lines:add(item: raw:substring(start: start, end: endIdx));
				start: i + 1;
			}
			i: i + 1;
		}
		lines:add(item: raw:substring(start: start, end: n));
		if { lines:length() == 0 } then { lines:add(item: ''); }
	}

	## Joins all lines with `\n`.
	Function of String is toText(){
		return lines:join(separator: "\n");
	}

	## Returns the number of lines (always >= 1).
	Function of Int is lineCount(){
		return lines:length();
	}

	## Returns line [index] or `''` if out of bounds.
	Function of String is lineAt(Int is index){
		if { index < 0 || index >= lines:length() } then { return ''; }
		return lines:get(index: index, default: '');
	}

	## Orders an anchor/cursor pair into `[startLine, startCol, endLine, endCol]`.
	Function of Array of Int is orderedRange(Int is anchorLine, Int is anchorCol, Int is curLine, Int is curCol){
		if { anchorLine > curLine || (anchorLine == curLine && anchorCol > curCol) } then {
			return Array([curLine, curCol, anchorLine, anchorCol]);
		}
		return Array([anchorLine, anchorCol, curLine, curCol]);
	}

	## Extracts the text between ([sl], [sc]) and ([el], [ec]).
	Function of String is extractRange(Int is sl, Int is sc, Int is el, Int is ec){
		if { sl < 0 || el >= lines:length() || sl > el } then { return ''; }
		if { sl == el } then {
			return lines:get(index: sl):substring(start: sc, end: ec);
		}
		local Array of String is outLines: Array();
		local String is first: lines:get(index: sl);
		outLines:add(item: first:substring(start: sc, end: first:length()));
		local Int is i: sl + 1;
		while { i < el } {
			outLines:add(item: lines:get(index: i));
			i: i + 1;
		}
		outLines:add(item: lines:get(index: el):substring(start: 0, end: ec));
		return outLines:join(separator: "\n");
	}

	## Computes the ending `[line, col]` position after inserting [text] at ([startLine], [startCol]).
	Function of Array of Int is spanEndForText(Int is startLine, Int is startCol, String is text){
		local Int is nlCount: 0;
		local Int is lastNl: -1;
		local Int is k: 0;
		while { k < text:length() } {
			if { text:byteAt(index: k) == 10 } then {
				nlCount: nlCount + 1;
				lastNl: k;
			}
			k: k + 1;
		}
		local Int is endLine: startLine + nlCount;
		local Int is endCol: if({ nlCount == 0 }, { startCol + text:length() }, { text:length() - (lastNl + 1) });
		return Array([endLine, endCol]);
	}

	## Replaces the span `([sl],[sc])..([el],[ec])` with [replacement] and returns `[newLine, newCol, clampedStartLine, clampedEndLine]`.
	Function of Array of Int is applySpanEdit(Int is sl, Int is sc, Int is el, Int is ec, String is replacement){
		local Int is maxL: Math:max(a: lines:length() - 1, b: 0);
		local Int is csl: Math:clamp(val: sl, minVal: 0, maxVal: maxL);
		local Int is cel: Math:clamp(val: el, minVal: csl, maxVal: maxL);
		local String is startStr: lines:get(index: csl);
		local String is endStr: lines:get(index: cel);
		local Int is csc: Math:clamp(val: sc, minVal: 0, maxVal: startStr:length());
		local Int is cec: Math:clamp(val: ec, minVal: 0, maxVal: endStr:length());
		local String is prefix: startStr:substring(start: 0, end: csc);
		local String is suffix: endStr:substring(start: cec, end: endStr:length());
		local String is combined: prefix . replacement . suffix;

		local Int is repLines: 0;
		local Int is lastNl: -1;
		local Int is k: 0;
		while { k < replacement:length() } {
			if { replacement:byteAt(index: k) == 10 } then {
				repLines: repLines + 1;
				lastNl: k;
			}
			k: k + 1;
		}

		if { csl == cel && repLines == 0 } then {
			lines:set(index: csl, item: combined);
		} else {
			local Array of String is nextRaw: Array();
			local Int is i: 0;
			while { i < csl } {
				nextRaw:add(item: lines:get(index: i));
				i: i + 1;
			}
			local Int is start: 0;
			local Int is j: 0;
			while { j < combined:length() } {
				if { combined:byteAt(index: j) == 10 } then {
					local Int is endIdx: j;
					if { endIdx > start && combined:byteAt(index: endIdx - 1) == 13 } then { endIdx: endIdx - 1; }
					nextRaw:add(item: combined:substring(start: start, end: endIdx));
					start: j + 1;
				}
				j: j + 1;
			}
			nextRaw:add(item: combined:substring(start: start, end: combined:length()));
			i: cel + 1;
			while { i < lines:length() } {
				nextRaw:add(item: lines:get(index: i));
				i: i + 1;
			}
			lines: nextRaw;
		}

		local Int is newLine: csl + repLines;
		local Int is newCol: if({ repLines == 0 }, { csc + replacement:length() }, { replacement:length() - (lastNl + 1) });
		return Array([newLine, newCol, csl, cel]);
	}
}
