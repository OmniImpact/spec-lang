#! Package specdocbrowser:index
#! Weighted search scoring and deterministic result ranking for [DocIndex].
#! Combines exact/prefix/substring match quality, entity importance (titles,
#! headlines H1-H4, class names, function names, package names), and file term frequency.

Class is DocSearchRanker{
	replace [String] is namespace: ['specdocbrowser', 'index'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Computes a match-quality score for [haystack] against [lowToken] given an entity [baseWeight].
	## Exact matches score `baseWeight * 4`, prefix matches `baseWeight * 2`, and substrings `baseWeight`.
	Function of Int is scoreField(String is haystack, String is lowToken, Int is baseWeight){
		if({ haystack == '' || lowToken == '' }, { return 0; });
		local String is lowH: haystack:trim():toLower();
		if({ lowH == lowToken }, { return baseWeight * 4; });
		if({ lowH:sStartsWith(prefix: lowToken) }, { return baseWeight * 2; });
		if({ lowH:sContains(needle: lowToken) }, { return baseWeight; });
		return 0;
	}

	## Computes a capped term-frequency bonus from how often [lowToken] appears in [searchTextLower].
	Function of Int is scoreTermFrequency(String is searchTextLower, String is lowToken){
		if({ searchTextLower == '' || lowToken == '' }, { return 0; });
		local Int is hits: searchTextLower:sCount(needle: lowToken);
		if({ hits <= 0 }, { return 0; });
		local Int is capped: if({ hits > 20 }, { 20 }, { hits });
		return capped * 8;
	}

	## Returns a weight multiplier based on Markdown heading level (`1` = H1 .. `4` = H4).
	Function of Int is headingWeight(Int is level){
		if({ level == 1 }, { return 110; });
		if({ level == 2 }, { return 75; });
		if({ level == 3 }, { return 55; });
		return 40;
	}

	## Splits a raw search query into lowercase non-empty tokens.
	Function of Array of String is tokenizeQuery(String is query){
		local Array of String is raw: query:trim():toLower():sSplit(delimiter: ' ');
		local Array of String is out: Array();
		local Int is i: 0;
		while({ i < raw:length() }, {
			local String is tok: raw:get(index: i):trim();
			if({ tok != '' }, { out:add(item: tok); });
			i: i + 1;
		});
		return out;
	}

	## Converts a Markdown heading into a `#anchor` slug matching [MarkdownView].
	Function of String is toAnchorSlug(String is headingText){
		local String is low: headingText:trim():toLower();
		local String is out: '';
		local Int is len: low:runeCount();
		local Int is i: 0;
		while({ i < len }, {
			local Int is cp: low:codePointAtRune(runeIndex: i, default: 0);
			local Boolean is isAlnum: (cp >= 97 && cp <= 122) || (cp >= 48 && cp <= 57);
			if({ isAlnum || cp == 45 }, {
				out: out . low:runeAt(runeIndex: i, default: '');
			}, {
				if({ cp == 32 || cp == 95 }, {
					out: out . '-';
				});
			});
			i: i + 1;
		});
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
		while({ i < n }, {
			local Int is keyScore: scores:get(index: i);
			local String is keyLabel: labels:get(index: i);
			local String is keyTarget: targetIds:get(index: i);
			local Int is j: i - 1;
			local Boolean is moving: true;
			while({ moving && j >= 0 }, {
				local Int is sj: scores:get(index: j);
				local String is lj: labels:get(index: j);
				local Boolean is swap: (sj < keyScore) || (sj == keyScore && lj > keyLabel);
				if({ swap }, {
					scores:set(index: j + 1, item: sj);
					labels:set(index: j + 1, item: lj);
					targetIds:set(index: j + 1, item: targetIds:get(index: j));
					j: j - 1;
				}, {
					moving: false;
				});
			});
			scores:set(index: j + 1, item: keyScore);
			labels:set(index: j + 1, item: keyLabel);
			targetIds:set(index: j + 1, item: keyTarget);
			i: i + 1;
		});

		local Array of String is out: Array();
		local Int is limit: if({ n < maxResults }, { n }, { maxResults });
		local Int is k: 0;
		while({ k < limit }, {
			out:add(item: labels:get(index: k));
			out:add(item: targetIds:get(index: k));
			k: k + 1;
		});
		return out;
	}
}
