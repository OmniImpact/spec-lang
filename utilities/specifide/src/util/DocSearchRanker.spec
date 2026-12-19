#! Package specifide:util
#! Weighted multi-token search scorer and deterministic ranker for [DocIndexer].

## Scores exact/prefix/substring matches by entity weight plus capped term frequency.
Class is DocSearchRanker{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specifide', 'model', DocSearchHit]
	];

	## Splits [query] into non-empty lowercase tokens.
	Function of Array of String is tokenize(String is query){
		local Array of String is raw: query:trim():toLower():split(delimiter: ' ');
		local Array of String is out: Array();
		times raw:length() { (Int is i)
			local String is tok: raw:get(index: i):trim();
			if { tok != '' } then { out:add(item: tok); }
		}
		return out;
	}

	## Scores [haystack] against lowercase [token] using exact (4x), prefix (2x), or substring (1x) weight.
	Function of Int is scoreField(String is haystack, String is token, Int is weight){
		if { haystack == '' || token == '' } then { return 0; }
		local String is low: haystack:trim():toLower();
		if { low == token } then { return weight * 4; }
		if { low:startsWith(prefix: token) } then { return weight * 2; }
		if { low:contains(needle: token) } then { return weight; }
		return 0;
	}

	## Adds a capped term-frequency bonus from occurrences of [token] inside [bodyLower].
	Function of Int is scoreBodyFrequency(String is bodyLower, String is token){
		if { bodyLower == '' || token == '' } then { return 0; }
		local Int is hits: bodyLower:count(needle: token);
		if { hits <= 0 } then { return 0; }
		local Int is capped: if({ hits > 20 }, { 20 }, { hits });
		return capped * 8;
	}

	## Sorts [hits] in place by descending [scores] (with alphabetical title tie-break) and truncates to [maxHits].
	Function of Array of DocSearchHit is sortAndTrim(Array of DocSearchHit is hits, Array of Int is scores, Int is maxHits){
		local Int is n: hits:length();
		local Int is i: 1;
		while { i < n } {
			local DocSearchHit is keyHit: hits:get(index: i);
			local Int is keyScore: scores:get(index: i);
			local Int is j: i - 1;
			while { j >= 0 && (scores:get(index: j) < keyScore
				|| (scores:get(index: j) == keyScore && hits:get(index: j):title > keyHit:title)) } {
				hits:set(index: j + 1, item: hits:get(index: j));
				scores:set(index: j + 1, item: scores:get(index: j));
				j--;
			}
			hits:set(index: j + 1, item: keyHit);
			scores:set(index: j + 1, item: keyScore);
			i++;
		}
		if { n <= maxHits } then { return hits; }
		local Array of DocSearchHit is trimmed: Array();
		times maxHits { (Int is k)
			trimmed:add(item: hits:get(index: k));
		}
		return trimmed;
	}
}
