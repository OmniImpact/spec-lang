#! Package spectoolkit:index
#! Weighted full-text and symbol search executor across indexed guides, packages, classes, and members.

Class is DocSearcher{
	replace [String] is namespace: ['spectoolkit', 'index'];

	merge [[String]] is using: [
		['base', 'sys', as Path()],
		['base', 'struct', [Array, Map]],
		['spectoolkit', 'model', [DocSymbol, DocFileEntry, DocPackage, SearchHit, SearchHitKind]],
		['spectoolkit', 'index', DocSearchRanker]
	];

	local DocSearchRanker is ranker: ();

	local Function of String is relativeToRoot(String is rootDir, String is fullPath){
		if { rootDir == '' } then { return fullPath; }
		local String is prefix: "{{rootDir}}/";
		if { fullPath:sStartsWith(prefix: prefix) } then {
			return fullPath:sliceRunes(start: prefix:runeCount(), end: fullPath:runeCount());
		}
		return fullPath;
	}

	local Function is scoreMarkdownHits(
		String is rootDir,
		DocFileEntry is fe,
		String is displayLabel,
		Array of String is tokens,
		Array of SearchHit is hits,
		Array of Int is scores
	){
		local Int is docScore: 0;
		local Boolean is allMatched: true;
		local Int is ti: 0;
		while { ti < tokens:length() } {
			local String is tok: tokens:get(index: ti);
			local Int is ts: 0;
			ts: ts + ranker:scoreField(haystack: fe:title, lowToken: tok, baseWeight: 125);
			ts: ts + ranker:scoreField(haystack: displayLabel, lowToken: tok, baseWeight: 60);
			ts: ts + ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok);
			if { ts <= 0 } then { allMatched: false; }
			docScore: docScore + ts;
			ti: ti + 1;
		}
		if { allMatched && docScore > 0 } then {
			local String is shortSnip: ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 3, wordsAfter: 4);
			local String is fullSnip: ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 14, wordsAfter: 24);
			hits:add(item: SearchHit(
				title: displayLabel,
				kind: SearchHitKind:DOC,
				subtitle: "Documentation · {{relativeToRoot(rootDir: rootDir, fullPath: fe:path)}}",
				snippet: shortSnip,
				fullSnippet: fullSnip,
				targetId: "md:{{fe:path}}"
			));
			scores:add(item: docScore);
		}

		# Score individual section headlines inside the Markdown file for direct anchor jumps
		local Int is hi: 0;
		while { hi < fe:headings:length() } {
			local String is rawH: fe:headings:get(index: hi);
			local Int is colonIdx: rawH:sFind(needle: ':');
			if { colonIdx > 0 } then {
				local Int is lvl: rawH:sliceRunes(start: 0, end: colonIdx) as Int;
				local String is hText: rawH:sliceRunes(start: colonIdx + 1, end: rawH:runeCount());
				local Int is hw: ranker:headingWeight(level: lvl);
				local Int is hScore: 0;
				local Boolean is hAll: true;
				local Int is hti: 0;
				while { hti < tokens:length() } {
					local String is tok: tokens:get(index: hti);
					local Int is hs: ranker:scoreField(haystack: hText, lowToken: tok, baseWeight: hw);
					if { hs <= 0 } then { hAll: false; }
					hScore: hScore + hs + (ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok) / 2);
					hti: hti + 1;
				}
				if { hAll && hScore > 0 } then {
					local String is slug: ranker:toAnchorSlug(headingText: hText);
					local String is tid: if({ slug != '' }, { "md:{{fe:path}}#{{slug}}" }, { "md:{{fe:path}}" });
					local String is hSnip: ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 3, wordsAfter: 4);
					local String is hFull: ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 14, wordsAfter: 24);
					hits:add(item: SearchHit(
						title: hText,
						kind: SearchHitKind:HEADING,
						subtitle: "Section · {{displayLabel}}",
						snippet: hSnip,
						fullSnippet: hFull,
						targetId: tid
					));
					scores:add(item: hScore);
				}
			}
			hi: hi + 1;
		}
	}

	local Function is scoreLinkedGuides(
		String is rootDir,
		Array of String is linkedGuides,
		Map of DocFileEntry is filesByPath,
		Array of String is tokens,
		Array of SearchHit is hits,
		Array of Int is scores
	){
		local Int is gi: 0;
		while { gi < linkedGuides:length() } {
			local String is gp: linkedGuides:get(index: gi);
			if { filesByPath:has(key: gp) } then {
				local DocFileEntry is gfe: filesByPath:get(key: gp, default: DocFileEntry());
				local String is rel: relativeToRoot(rootDir: rootDir, fullPath: gp);
				local String is lbl: if({ gfe:title != '' }, { gfe:title }, { rel });
				scoreMarkdownHits(rootDir: rootDir, fe: gfe, displayLabel: lbl, tokens: tokens, hits: hits, scores: scores);
			}
			gi: gi + 1;
		}
	}

	local Function is scoreSymbolHit(
		String is pkgName,
		String is sp,
		String is clsName,
		DocFileEntry is fe,
		DocSymbol is sym,
		Array of String is tokens,
		Array of SearchHit is hits,
		Array of Int is scores
	){
		if { sym:kind == 'class' } then { return; }
		local Int is fnWeight: if({ sym:kind == 'method' }, { 105 }, { 70 });
		local Int is symScore: 0;
		local Boolean is symAll: true;
		local Int is sti: 0;
		while { sti < tokens:length() } {
			local String is tok: tokens:get(index: sti);
			local Int is ss: ranker:scoreField(haystack: sym:name, lowToken: tok, baseWeight: fnWeight);
			ss: ss + ranker:scoreField(haystack: clsName, lowToken: tok, baseWeight: 20);
			ss: ss + ranker:scoreField(haystack: sym:docComment, lowToken: tok, baseWeight: 20);
			if { ss <= 0 } then { symAll: false; }
			symScore: symScore + ss + (ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok) / 2);
			sti: sti + 1;
		}
		if { !symAll || symScore <= 0 } then { return; }
		local String is anchor: sym:name:toLower();
		local String is symCtxSrc: if({ sym:docComment != '' }, { sym:docComment }, { sym:signature });
		local String is symDocClean: ranker:unwrapParagraphs(raw: sym:docComment);
		local String is symFull: symDocClean;
		if { sym:signature != '' } then {
			symFull: if({ symDocClean != '' }, { "{{sym:signature}} — {{symDocClean}}" }, { sym:signature });
		}
		local SearchHitKind is hitKind: if({ sym:kind == 'method' }, { SearchHitKind:METHOD }, { SearchHitKind:FIELD });
		hits:add(item: SearchHit(
			title: "{{clsName}}:{{sym:name}}",
			kind: hitKind,
			subtitle: "{{sym:kind}} · {{pkgName}}",
			snippet: ranker:extractContextSnippet(rawText: symCtxSrc, tokens: tokens, wordsBefore: 3, wordsAfter: 4),
			fullSnippet: symFull:trim(),
			targetId: "spec:{{sp}}#{{anchor}}"
		));
		scores:add(item: symScore);
	}

	local Function is scoreClassAndSymbols(
		String is pkgName,
		String is sp,
		DocFileEntry is fe,
		Array of String is tokens,
		Array of SearchHit is hits,
		Array of Int is scores
	){
		local String is clsName: stem(path: sp);
		local Int is clsScore: 0;
		local Boolean is clsAll: true;
		local Int is cti: 0;
		while { cti < tokens:length() } {
			local String is tok: tokens:get(index: cti);
			local Int is cs: ranker:scoreField(haystack: clsName, lowToken: tok, baseWeight: 115);
			cs: cs + ranker:scoreField(haystack: fe:summary, lowToken: tok, baseWeight: 25);
			cs: cs + ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok);
			if { cs <= 0 } then { clsAll: false; }
			clsScore: clsScore + cs;
			cti: cti + 1;
		}
		if { clsAll && clsScore > 0 } then {
			local String is clsCtxSrc: if({ fe:summary != '' }, { fe:summary }, { fe:searchTextLower });
			hits:add(item: SearchHit(
				title: clsName,
				kind: SearchHitKind:CLASS,
				subtitle: "Class · {{pkgName}}",
				snippet: ranker:extractContextSnippet(rawText: clsCtxSrc, tokens: tokens, wordsBefore: 3, wordsAfter: 4),
				fullSnippet: ranker:unwrapParagraphs(raw: clsCtxSrc),
				targetId: "spec:{{sp}}"
			));
			scores:add(item: clsScore);
		}

		local Int is symI: 0;
		while { symI < fe:symbols:length() } {
			scoreSymbolHit(
				pkgName: pkgName,
				sp: sp,
				clsName: clsName,
				fe: fe,
				sym: fe:symbols:get(index: symI),
				tokens: tokens,
				hits: hits,
				scores: scores
			);
			symI: symI + 1;
		}
	}

	local Function is scorePackageEntry(
		String is rootDir,
		String is pkgName,
		DocPackage is pkg,
		Map of DocFileEntry is filesByPath,
		Array of String is tokens,
		Array of SearchHit is hits,
		Array of Int is scores
	){
		local Int is pkgScore: 0;
		local Boolean is pkgAll: true;
		local Int is pti: 0;
		while { pti < tokens:length() } {
			local Int is ps: ranker:scoreField(haystack: pkgName, lowToken: tokens:get(index: pti), baseWeight: 95);
			if { ps <= 0 } then { pkgAll: false; }
			pkgScore: pkgScore + ps;
			pti: pti + 1;
		}
		if { pkgAll && pkgScore > 0 } then {
			local String is pkgDesc: "{{pkgName}} package ({{pkg:specFiles:length()}} classes)";
			hits:add(item: SearchHit(
				title: pkgName,
				kind: SearchHitKind:PACKAGE,
				subtitle: 'Package',
				snippet: pkgDesc,
				fullSnippet: pkgDesc,
				targetId: "pkg:{{pkgName}}"
			));
			scores:add(item: pkgScore);
		}

		if { pkg:readmePath != '' && filesByPath:has(key: pkg:readmePath) } then {
			local DocFileEntry is rfe: filesByPath:get(key: pkg:readmePath, default: DocFileEntry());
			scoreMarkdownHits(rootDir: rootDir, fe: rfe, displayLabel: "{{pkgName}} README", tokens: tokens, hits: hits, scores: scores);
		}
		if { pkg:docsPath != '' && filesByPath:has(key: pkg:docsPath) } then {
			local DocFileEntry is dfe: filesByPath:get(key: pkg:docsPath, default: DocFileEntry());
			scoreMarkdownHits(rootDir: rootDir, fe: dfe, displayLabel: "{{pkgName}} DOCS", tokens: tokens, hits: hits, scores: scores);
		}

		local Int is si: 0;
		while { si < pkg:specFiles:length() } {
			local String is sp: pkg:specFiles:get(index: si);
			local DocFileEntry is fe: filesByPath:get(key: sp, default: DocFileEntry());
			scoreClassAndSymbols(pkgName: pkgName, sp: sp, fe: fe, tokens: tokens, hits: hits, scores: scores);
			si: si + 1;
		}
	}

	## Searches indexed guides, headlines, packages, classes, and symbols using weighted ranking.
	Function of Array of SearchHit is searchHits(
		String is rootDir,
		Array of String is linkedGuides,
		Array of String is packageOrder,
		Map of DocPackage is packagesByName,
		Map of DocFileEntry is filesByPath,
		String is query,
		Int is maxResults: 40
	){
		local Array of String is tokens: ranker:tokenizeQuery(query: query);
		if { tokens:length() == 0 } then { return Array(); }

		local Array of SearchHit is hits: Array();
		local Array of Int is scores: Array();

		scoreLinkedGuides(
			rootDir: rootDir,
			linkedGuides: linkedGuides,
			filesByPath: filesByPath,
			tokens: tokens,
			hits: hits,
			scores: scores
		);

		local Int is pi: 0;
		while { pi < packageOrder:length() } {
			local String is pkgName: packageOrder:get(index: pi);
			local DocPackage is pkg: packagesByName:get(key: pkgName, default: DocPackage());
			scorePackageEntry(
				rootDir: rootDir,
				pkgName: pkgName,
				pkg: pkg,
				filesByPath: filesByPath,
				tokens: tokens,
				hits: hits,
				scores: scores
			);
			pi: pi + 1;
		}

		return ranker:sortHits(hits: hits, scores: scores, maxResults: maxResults);
	}
}
