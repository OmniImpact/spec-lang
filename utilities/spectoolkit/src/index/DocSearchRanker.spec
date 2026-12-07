#! Package spectoolkit:index
#! Weighted search scoring and deterministic result ranking for [DocIndex].
#! Combines exact/prefix/substring match quality, entity importance (titles,
#! headlines H1-H4, class names, function names, package names), and file term frequency.

Class is DocSearchRanker{
	replace [String] is namespace: ['spectoolkit', 'index'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['spectoolkit', 'model', SearchHit]
	];

	## Computes a match-quality score for [haystack] against [lowToken] given an entity [baseWeight].
	## Exact matches score `baseWeight * 4`, prefix matches `baseWeight * 2`, and substrings `baseWeight`.
	Function of Int is scoreField(String is haystack, String is lowToken, Int is baseWeight){
		if { haystack == '' || lowToken == '' } then { return 0; }
		local String is lowH: haystack:trim():toLower();
		if { lowH == lowToken } then { return baseWeight * 4; }
		if { lowH:sStartsWith(prefix: lowToken) } then { return baseWeight * 2; }
		if { lowH:sContains(needle: lowToken) } then { return baseWeight; }
		return 0;
	}

	## Computes a capped term-frequency bonus from how often [lowToken] appears in [searchTextLower].
	Function of Int is scoreTermFrequency(String is searchTextLower, String is lowToken){
		if { searchTextLower == '' || lowToken == '' } then { return 0; }
		local Int is hits: searchTextLower:sCount(needle: lowToken);
		if { hits <= 0 } then { return 0; }
		local Int is capped: if({ hits > 20 }, { 20 }, { hits });
		return capped * 8;
	}

	## Returns a weight multiplier based on Markdown heading level (`1` = H1 .. `4` = H4).
	Function of Int is headingWeight(Int is level){
		if { level == 1 } then { return 110; }
		if { level == 2 } then { return 75; }
		if { level == 3 } then { return 55; }
		return 40;
	}

	## Splits a raw search query into lowercase non-empty tokens.
	Function of Array of String is tokenizeQuery(String is query){
		local Array of String is raw: query:trim():toLower():sSplit(delimiter: ' ');
		local Array of String is out: Array();
		local Int is i: 0;
		while { i < raw:length() } {
			local String is tok: raw:get(index: i):trim();
			if { tok != '' } then { out:add(item: tok); }
			i: i + 1;
		}
		return out;
	}

	## Converts a Markdown heading into a `#anchor` slug matching [MarkdownView].
	Function of String is toAnchorSlug(String is headingText){
		local String is low: headingText:trim():toLower();
		local String is out: '';
		local Int is len: low:runeCount();
		local Int is i: 0;
		while { i < len } {
			local Int is cp: low:codePointAtRune(runeIndex: i, default: 0);
			local Boolean is isAlnum: (cp >= 97 && cp <= 122) || (cp >= 48 && cp <= 57);
			if { isAlnum || cp == 45 } then {
				out: out . low:runeAt(runeIndex: i, default: '');
			} else {
				if { cp == 32 || cp == 95 } then {
					out: "{{out}}-";
				}
			}
			i: i + 1;
		}
		return out;
	}

	## Sorts parallel [labels], [targetIds], and [scores] descending by score (ties broken by label)
	## and returns alternating `[label, targetId, ...]` capped at [maxResults] pairs.
	Function of Array of String is sortAndPack(
		Array of String is labels,
		Array of String is targetIds,
		Array of Int is scores,
		Int is maxResults
	){
		local Int is n: scores:length();
		local Int is i: 1;
		while { i < n } {
			local Int is keyScore: scores:get(index: i);
			local String is keyLabel: labels:get(index: i);
			local String is keyTarget: targetIds:get(index: i);
			local Int is j: i - 1;
			local Boolean is moving: true;
			while { moving && j >= 0 } {
				local Int is sj: scores:get(index: j);
				local String is lj: labels:get(index: j);
				local Boolean is swap: (sj < keyScore) || (sj == keyScore && lj > keyLabel);
				if { swap } then {
					scores:set(index: j + 1, item: sj);
					labels:set(index: j + 1, item: lj);
					targetIds:set(index: j + 1, item: targetIds:get(index: j));
					j: j - 1;
				} else {
					moving: false;
				}
			}
			scores:set(index: j + 1, item: keyScore);
			labels:set(index: j + 1, item: keyLabel);
			targetIds:set(index: j + 1, item: keyTarget);
			i: i + 1;
		}

		local Array of String is out: Array();
		local Int is limit: if({ n < maxResults }, { n }, { maxResults });
		local Int is k: 0;
		while { k < limit } {
			out:add(item: labels:get(index: k));
			out:add(item: targetIds:get(index: k));
			k: k + 1;
		}
		return out;
	}

	## Unwraps single source-comment line breaks within paragraphs while preserving blank-line paragraph breaks.
	Function of String is unwrapParagraphs(String is raw){
		if { raw:trim() == '' } then { return ''; }
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local String is norm: raw:sReplaceAll(search: crlf, replacement: lf);
		local Array of String is blocks: norm:sSplit(delimiter: lf . lf);
		local String is out: '';
		local Int is bi: 0;
		while { bi < blocks:length() } {
			local String is b: blocks:get(index: bi):sReplaceAll(search: lf, replacement: ' '):sReplaceAll(search: '\t', replacement: ' '):trim();
			while { b:sContains(needle: '  ') } {
				b: b:sReplaceAll(search: '  ', replacement: ' ');
			}
			if { b != '' } then {
				out: if({ out == '' }, { b }, { out . lf . lf . b });
			}
			bi: bi + 1;
		}
		return out;
	}

	## Extracts a context window of [wordsBefore]..[wordsAfter] words around the first matching token in [rawText].
	Function of String is extractContextSnippet(
		String is rawText,
		Array of String is tokens,
		Int is wordsBefore: 3,
		Int is wordsAfter: 4
	){
		if { rawText:trim() == '' } then { return ''; }
		local String is lf: String:fromCodePoint(code: 10);
		local String is cr: String:fromCodePoint(code: 13);
		local String is flat: rawText:sReplaceAll(search: cr, replacement: ' '):sReplaceAll(search: lf, replacement: ' '):sReplaceAll(search: '\t', replacement: ' ');
		local Array of String is rawWords: flat:sSplit(delimiter: ' ');
		local Array of String is words: Array();
		local Int is wi: 0;
		while { wi < rawWords:length() } {
			local String is w: rawWords:get(index: wi):trim();
			if { w != '' } then { words:add(item: w); }
			wi: wi + 1;
		}
		if { words:length() == 0 } then { return ''; }

		local Int is matchIdx: 0;
		local Boolean is found: false;
		local Int is i: 0;
		while { i < words:length() && !found } {
			local String is lowW: words:get(index: i):toLower();
			local Int is ti: 0;
			while { ti < tokens:length() && !found } {
				if { lowW:sContains(needle: tokens:get(index: ti)) } then {
					matchIdx: i;
					found: true;
				}
				ti: ti + 1;
			}
			i: i + 1;
		}

		local Int is startW: if({ found && matchIdx > wordsBefore }, { matchIdx - wordsBefore }, { 0 });
		local Int is endW: if({ found }, { matchIdx + wordsAfter + 1 }, { wordsBefore + wordsAfter + 1 });
		if { endW > words:length() } then { endW: words:length(); }

		local String is out: '';
		local Int is k: startW;
		while { k < endW } {
			if { out == '' } then { out: words:get(index: k); } else { out: "{{out}} {{words:get(index: k)}}"; }
			k: k + 1;
		}
		if { startW > 0 } then { out: "...{{out}}"; }
		if { endW < words:length() } then { out: "{{out}}..."; }
		return out;
	}

	## Sorts [hits] descending by [scores] (ties broken by [SearchHit:title]) and returns up to [maxResults].
	Function of Array of SearchHit is sortHits(
		Array of SearchHit is hits,
		Array of Int is scores,
		Int is maxResults
	){
		local Int is n: scores:length();
		local Int is i: 1;
		while { i < n } {
			local Int is keyScore: scores:get(index: i);
			local SearchHit is keyHit: hits:get(index: i);
			local Int is j: i - 1;
			local Boolean is moving: true;
			while { moving && j >= 0 } {
				local Int is sj: scores:get(index: j);
				local SearchHit is hj: hits:get(index: j);
				local Boolean is swap: (sj < keyScore) || (sj == keyScore && hj:title > keyHit:title);
				if { swap } then {
					scores:set(index: j + 1, item: sj);
					hits:set(index: j + 1, item: hj);
					j: j - 1;
				} else {
					moving: false;
				}
			}
			scores:set(index: j + 1, item: keyScore);
			hits:set(index: j + 1, item: keyHit);
			i: i + 1;
		}

		local Array of SearchHit is out: Array();
		local Int is limit: if({ n < maxResults }, { n }, { maxResults });
		local Int is k: 0;
		while { k < limit } {
			out:add(item: hits:get(index: k));
			k: k + 1;
		}
		return out;
	}
}
