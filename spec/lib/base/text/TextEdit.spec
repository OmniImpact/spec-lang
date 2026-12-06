#! Package base:text
#! Source-span text edit and safe bottom-up batch applier.

## Represents a single source replacement spanning 1-based lines and 0-based columns.
##
## ```spec
## local TextEdit is edit: TextEdit(startLine: 1, startCol: 0, endLine: 1, endCol: 5, newText: 'hello');
## ```
Class is TextEdit{
	replace [String] is namespace: ['base', 'text'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'core', SpecError],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	## 1-based start line.
	Int is startLine: 1;

	## 0-based start column (character index within [startLine]).
	Int is startCol: 0;

	## 1-based end line.
	Int is endLine: 1;

	## 0-based end column (exclusive character index within [endLine]).
	Int is endCol: 0;

	## Replacement text to insert in place of the span.
	String is newText: '';

	## Compares two edits in document order (returns negative if [a] precedes [b]).
	Function of Int is compare(TextEdit is a, TextEdit is b){
		if({ a:startLine != b:startLine }, {
			return a:startLine - b:startLine;
		});
		if({ a:startCol != b:startCol }, {
			return a:startCol - b:startCol;
		});
		if({ a:endLine != b:endLine }, {
			return a:endLine - b:endLine;
		});
		return a:endCol - b:endCol;
	}

	## Returns `true` when [a] and [b] (with `compare(a, b) <= 0`) overlap.
	Function of Boolean is overlaps(TextEdit is a, TextEdit is b){
		if({ a:endLine > b:startLine }, { return true; });
		if({ a:endLine == b:startLine && a:endCol > b:startCol }, { return true; });
		return false;
	}

	## Applies a list of non-overlapping [TextEdit]s to [source] in a single pass.
	##
	## @param source: Original source text.
	## @param edits: Edits to apply (may be in any order).
	## @return: `Result:Ok(updatedSource)` or `Result:Err(SpecError)` on overlap/bounds error.
	Function of Result of String to String is applyAll(String is source, [TextEdit] is edits){
		if({ edits:length() == 0 }, {
			return Result:Ok(value: source);
		});

		# Copy and sort ascending by document position
		local [TextEdit] is sorted: [];
		times(count: edits:length(), worker: local Function(Int is i){
			sorted:push(item: edits:get(index: i));
		});
		local Int is n: sorted:length();
		local Int is i: 1;
		while({ i < n }, {
			local TextEdit is key: sorted:get(index: i);
			local Int is j: i - 1;
			while({ j >= 0 && :compare(a: sorted:get(index: j), b: key) > 0 }, {
				sorted:set(index: j + 1, item: sorted:get(index: j));
				j--;
			});
			sorted:set(index: j + 1, item: key);
			i++;
		});

		# Validate non-overlapping spans
		local Int is k: 0;
		while({ k + 1 < n }, {
			local TextEdit is cur: sorted:get(index: k);
			local TextEdit is nxt: sorted:get(index: k + 1);
			if({ :overlaps(a: cur, b: nxt) }, {
				return Result:Err(error: SpecError(
					kind: 'edit-overlap',
					description: "Overlapping text edits near line {{cur:startLine}} and line {{nxt:startLine}}."
				));
			});
			k++;
		});

		# Compute 0-based character offset of the start of each 1-based line
		local [Int] is lineStarts: [0];
		local Int is slen: source:length();
		times(count: slen, worker: local Function(Int is idx){
			if({ source:charAt(index: idx, default: '') == "\n" }, {
				lineStarts:push(item: idx + 1);
			});
		});
		local Int is lineCount: lineStarts:length();

		# Apply bottom-up so earlier character offsets remain valid
		local String is out: source;
		local Int is ei: n - 1;
		while({ ei >= 0 }, {
			local TextEdit is ed: sorted:get(index: ei);
			if({ ed:startLine < 1 || ed:endLine < ed:startLine || ed:endLine > lineCount }, {
				return Result:Err(error: SpecError(
					kind: 'edit-bounds',
					description: "Edit line range {{ed:startLine}}..{{ed:endLine}} out of bounds (1..{{lineCount}})."
				));
			});
			local Int is sLineOff: lineStarts:get(index: ed:startLine - 1);
			local Int is eLineOff: lineStarts:get(index: ed:endLine - 1);
			local Int is startOff: sLineOff + ed:startCol;
			local Int is endOff: eLineOff + ed:endCol;
			if({ startOff < 0 || endOff < startOff || endOff > out:length() }, {
				return Result:Err(error: SpecError(
					kind: 'edit-bounds',
					description: "Edit column range out of bounds at line {{ed:startLine}}."
				));
			});
			local String is before: out:substring(start: 0, end: startOff);
			local String is after: out:substring(start: endOff, end: out:length());
			out: before . ed:newText . after;
			ei--;
		});

		return Result:Ok(value: out);
	}
}
