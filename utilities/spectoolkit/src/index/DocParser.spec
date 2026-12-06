#! Package spectoolkit:index
#! Parses `.spec` docblocks (`#!` / `##`), `DOCS.md` anchor sections (`<!-- @before ... -->` /
#! `<!-- @after ... -->`), and relative Markdown links from `README.md` / `DOCS.md`.

Class is DocParser{
	replace [String] is namespace: ['spectoolkit', 'index'];

	merge [[String]] is using: [
		['base', 'sys', as Path()],
		['base', 'struct', [Array, Map]],
		['spectoolkit', 'model', [DocSymbol, DocFileEntry]]
	];

	Function of String is extractPrimaryHeader(String is content){
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local String is src: content:sReplaceAll(search: crlf, replacement: lf);
		local Array of String is lines: src:sSplit(delimiter: lf);
		if({ lines:length() == 0 }, { return ''; });
		local String is first: lines:get(index: 0):trim();
		if({ !first:sStartsWith(prefix: '# ') }, { return ''; });
		local String is title: first:sliceRunes(start: 2, end: first:runeCount()):trim();
		title: title:sReplaceAll(search: '`', replacement: '');
		title: title:sReplaceAll(search: '**', replacement: '');
		title: title:sReplaceAll(search: '__', replacement: '');
		return title:trim();
	}

	## Extracts Markdown headings (`#`..`####`) outside fenced code blocks as `'level:cleanText'` entries.
	Function of Array of String is extractHeadings(String is content){
		local Array of String is out: Array();
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local String is src: content:sReplaceAll(search: crlf, replacement: lf);
		local Array of String is lines: src:sSplit(delimiter: lf);
		local Boolean is inFence: false;
		local Int is i: 0;
		while({ i < lines:length() }, {
			local String is t: lines:get(index: i):trim();
			if({ t:sStartsWith(prefix: '```') }, {
				inFence: !inFence;
			}, {
				if({ !inFence }, {
					local Int is lvl: 0;
					local String is prefix: '';
					if({ t:sStartsWith(prefix: '#### ') }, { lvl: 4; prefix: '#### '; });
					if({ t:sStartsWith(prefix: '### ') }, { lvl: 3; prefix: '### '; });
					if({ t:sStartsWith(prefix: '## ') }, { lvl: 2; prefix: '## '; });
					if({ t:sStartsWith(prefix: '# ') }, { lvl: 1; prefix: '# '; });
					if({ lvl > 0 }, {
						local String is h: t:sliceRunes(start: prefix:runeCount(), end: t:runeCount()):trim();
						h: h:sReplaceAll(search: '`', replacement: ''):sReplaceAll(search: '**', replacement: ''):sReplaceAll(search: '__', replacement: ''):trim();
						if({ h != '' }, {
							out:add(item: "{{lvl}}:{{h}}");
						});
					});
				});
			});
			i: i + 1;
		});
		return out;
	}

	Function of String is formatDocLine(String is docText){
		local String is t: docText:trim();
		if({ t:sStartsWith(prefix: '@param ') }, {
			local String is rest: t:sliceRunes(start: 7, end: t:runeCount()):trim();
			local Int is colonIdx: rest:sFind(needle: ':');
			if({ colonIdx > 0 }, {
				local String is pname: rest:sliceRunes(start: 0, end: colonIdx):trim();
				local String is pdesc: rest:sliceRunes(start: colonIdx + 1, end: rest:runeCount()):trim();
				return "- **Param** `{{pname}}`: {{pdesc}}";
			});
			return "- **Param**: {{rest}}";
		});
		if({ t:sStartsWith(prefix: '@return:') || t:sStartsWith(prefix: '@return ') }, {
			local String is rest: t:sliceRunes(start: 8, end: t:runeCount()):trim();
			return "- **Returns**: {{rest}}";
		});
		if({ t:sStartsWith(prefix: '@fallback:') || t:sStartsWith(prefix: '@fallback ') }, {
			local String is rest: t:sliceRunes(start: 10, end: t:runeCount()):trim();
			return "- **Fallback**: {{rest}}";
		});
		if({ t:sStartsWith(prefix: '@notice:') || t:sStartsWith(prefix: '@notice ') }, {
			local String is rest: t:sliceRunes(start: 8, end: t:runeCount()):trim();
			return "> **Note**: {{rest}}";
		});
		if({ t:sStartsWith(prefix: '@see ') }, {
			local String is rest: t:sliceRunes(start: 5, end: t:runeCount()):trim();
			return "- **See**: `{{rest}}`";
		});
		if({ t:sStartsWith(prefix: '@example:') || t == '@example' }, {
			return '**Example:**';
		});
		return docText;
	}

	Function of String is stripDocPrefix(String is trimmed){
		if({ trimmed:sStartsWith(prefix: '#!') }, {
			local String is s: trimmed:sliceRunes(start: 2, end: trimmed:runeCount());
			if({ s:sStartsWith(prefix: ' ') }, { s: s:sliceRunes(start: 1, end: s:runeCount()); });
			return s;
		});
		if({ trimmed:sStartsWith(prefix: '##') }, {
			local String is s: trimmed:sliceRunes(start: 2, end: trimmed:runeCount());
			if({ s:sStartsWith(prefix: ' ') }, { s: s:sliceRunes(start: 1, end: s:runeCount()); });
			return s;
		});
		return '';
	}

	Function of String is extractNameAfterIs(String is trimmed, String is stopChars){
		local Int is isIdx: trimmed:sFind(needle: ' is ');
		if({ isIdx < 0 }, { return ''; });
		local String is rest: trimmed:sliceRunes(start: isIdx + 4, end: trimmed:runeCount()):trim();
		local Int is len: rest:runeCount();
		local Int is i: 0;
		while({ i < len }, {
			local String is ch: rest:runeAt(runeIndex: i, default: '');
			if({ stopChars:sContains(needle: ch) }, {
				return rest:sliceRunes(start: 0, end: i):trim();
			});
			i: i + 1;
		});
		return rest:trim();
	}

	Function of String is cleanSignature(String is trimmed){
		local String is s: trimmed;
		if({ s:sEndsWith(suffix: '{') }, {
			s: s:sliceRunes(start: 0, end: s:runeCount() - 1):trim();
		});
		if({ s:sEndsWith(suffix: ';') }, {
			s: s:sliceRunes(start: 0, end: s:runeCount() - 1):trim();
		});
		return s;
	}

	Function of Array of String is extractParamNames(String is sig){
		local Array of String is out: Array();
		local Int is lp: sig:sFind(needle: '(');
		local Int is rp: sig:sFind(needle: ')', fromRune: if({ lp >= 0 }, { lp + 1 }, { 0 }));
		if({ lp < 0 || rp <= lp + 1 }, { return out; });
		local String is inner: sig:sliceRunes(start: lp + 1, end: rp);
		local Array of String is parts: inner:sSplit(delimiter: ',');
		local Int is i: 0;
		while({ i < parts:length() }, {
			local String is part: parts:get(index: i):trim();
			local String is pname: extractNameAfterIs(trimmed: part, stopChars: ':; =)');
			if({ pname != '' }, {
				out:add(item: pname);
			});
			i: i + 1;
		});
		return out;
	}

	Function of Array of String is extractMarkdownLinks(String is content){
		local Array of String is out: Array();
		local Int is pos: 0;
		local Int is safety: 0;
		while({ safety < 256 }, {
			local Int is lb: content:sFind(needle: '[', fromRune: pos);
			if({ lb < 0 }, { return out; });
			local Int is rb: content:sFind(needle: '](', fromRune: lb);
			if({ rb < 0 }, { return out; });
			local Int is rp: content:sFind(needle: ')', fromRune: rb + 2);
			if({ rp < 0 }, { return out; });
			local String is target: content:sliceRunes(start: rb + 2, end: rp):trim();
			if({ target != '' && !target:sStartsWith(prefix: 'http://') && !target:sStartsWith(prefix: 'https://') && !target:sStartsWith(prefix: '#') }, {
				local Int is hashIdx: target:sFind(needle: '#');
				local String is rel: target;
				if({ hashIdx >= 0 }, { rel: target:sliceRunes(start: 0, end: hashIdx):trim(); });
				if({ rel != '' }, {
					out:add(item: rel);
				});
			});
			pos: rp + 1;
			safety: safety + 1;
		});
		return out;
	}

	Function is parseDocsAnchors(
		String is content,
		Map of String to String is beforeAnchors,
		Map of String to String is afterAnchors
	){
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local String is src: content:sReplaceAll(search: crlf, replacement: lf);
		local Array of String is lines: src:sSplit(delimiter: lf);

		local Int is activeMode: 0; # 0=none, 1=before, 2=after
		local String is activeKey: '';
		local String is activeBody: '';
		local Boolean is inFence: false;

		local Function is flushActive: local Function(){
			local String is cleaned: activeBody:trim();
			if({ cleaned != '' && activeKey != '' }, {
				if({ activeMode == 1 }, {
					if({ beforeAnchors:has(key: activeKey) }, {
						local String is prev: beforeAnchors:get(key: activeKey, default: '');
						beforeAnchors:set(key: activeKey, value: "{{prev}}{{lf}}{{lf}}{{cleaned}}");
					}, {
						beforeAnchors:set(key: activeKey, value: cleaned);
					});
				});
				if({ activeMode == 2 }, {
					if({ afterAnchors:has(key: activeKey) }, {
						local String is prev: afterAnchors:get(key: activeKey, default: '');
						afterAnchors:set(key: activeKey, value: "{{prev}}{{lf}}{{lf}}{{cleaned}}");
					}, {
						afterAnchors:set(key: activeKey, value: cleaned);
					});
				});
			});
		};

		local Int is i: 0;
		while({ i < lines:length() }, {
			local String is rawLine: lines:get(index: i);
			local String is trimmed: rawLine:trim();

			if({ trimmed:sStartsWith(prefix: '```') || trimmed:sStartsWith(prefix: '~~~') }, {
				inFence: !inFence;
				if({ activeMode != 0 }, {
					if({ activeBody == '' }, { activeBody: rawLine; }, { activeBody: activeBody . lf . rawLine; });
				});
				i: i + 1;
			}, {
				if({ !inFence && trimmed:sStartsWith(prefix: '<!--') && trimmed:sContains(needle: '-->') }, {
					local Int is endIdx: trimmed:sFind(needle: '-->');
					local String is inner: trimmed:sliceRunes(start: 4, end: endIdx):trim();

					local Boolean is isTag: false;
					local Int is nextMode: 0;
					local String is nextKey: '';

					if({ inner:sStartsWith(prefix: '@before ') }, {
						isTag: true;
						nextMode: 1;
						nextKey: inner:sliceRunes(start: 8, end: inner:runeCount()):trim();
					});
					if({ inner:sStartsWith(prefix: '@after ') }, {
						isTag: true;
						nextMode: 2;
						nextKey: inner:sliceRunes(start: 7, end: inner:runeCount()):trim();
					});
					if({ inner == '@end' }, {
						isTag: true;
						nextMode: 0;
						nextKey: '';
					});

					if({ isTag }, {
						flushActive();
						activeMode: nextMode;
						activeKey: nextKey;
						activeBody: '';
						i: i + 1;
					}, {
						if({ activeMode != 0 }, {
							if({ activeBody == '' }, { activeBody: rawLine; }, { activeBody: activeBody . lf . rawLine; });
						});
						i: i + 1;
					});
				}, {
					if({ !inFence && activeMode != 0 && (trimmed == '---' || trimmed:sStartsWith(prefix: '# ') || trimmed:sStartsWith(prefix: '## ')) }, {
						flushActive();
						activeMode: 0;
						activeKey: '';
						activeBody: '';
					}, {
						if({ activeMode != 0 }, {
							if({ activeBody == '' }, { activeBody: rawLine; }, { activeBody: activeBody . lf . rawLine; });
						});
					});
					i: i + 1;
				});
			});
		});

		flushActive();
	}

	Function of DocFileEntry is parseSpecFile(
		String is filePath,
		String is content,
		Int is modifiedNs: 0,
		Int is size: 0
	){
		local String is lf: String:fromCodePoint(code: 10);
		local String is crlf: String:fromCodePoint(code: 13) . lf;
		local String is src: content:sReplaceAll(search: crlf, replacement: lf);
		local Array of String is lines: src:sSplit(delimiter: lf);

		local String is pkgName: '';
		local String is summary: '';
		local Array of DocSymbol is symbols: Array();
		local String is currentClass: stem(path: filePath);
		local String is pendingDoc: '';
		local Boolean is inHeader: true;
		local Boolean is inDocFence: false;

		local Int is i: 0;
		while({ i < lines:length() }, {
			local String is rawLine: lines:get(index: i);
			local String is trimmed: rawLine:trim();

			if({ trimmed:sStartsWith(prefix: '#!') || trimmed:sStartsWith(prefix: '##') }, {
				local String is rawDoc: stripDocPrefix(trimmed: trimmed);
				local String is docTrim: rawDoc:trim();
				if({ inHeader && trimmed:sStartsWith(prefix: '#!') && docTrim:sStartsWith(prefix: 'Package ') }, {
					pkgName: docTrim:sliceRunes(start: 8, end: docTrim:runeCount()):trim();
				}, {
					if({ docTrim:sStartsWith(prefix: '```') || docTrim:sStartsWith(prefix: '~~~') }, {
						inDocFence: !inDocFence;
					});
					local String is formatted: if({ inDocFence }, { rawDoc }, { formatDocLine(docText: rawDoc) });
					if({ pendingDoc == '' }, {
						if({ docTrim != '' }, { pendingDoc: formatted; });
					}, {
						pendingDoc: pendingDoc . lf . formatted;
					});
				});
			}, {
				if({ trimmed == '' || trimmed:sStartsWith(prefix: '#') }, {
					if({ trimmed == '' }, {
						if({ inHeader && pendingDoc != '' && summary == '' }, {
							summary: pendingDoc;
						});
						pendingDoc: '';
						inHeader: false;
						inDocFence: false;
					});
				}, {
					inHeader: false;
					local Boolean is isClassDecl: (trimmed:sStartsWith(prefix: 'Class ') || trimmed:sStartsWith(prefix: 'Enum ')) && trimmed:sContains(needle: ' is ');
					if({ isClassDecl }, {
						local String is clsName: extractNameAfterIs(trimmed: trimmed, stopChars: '{ (');
						if({ clsName != '' }, {
							currentClass: clsName;
							local String is qName: if({ pkgName != '' }, { "{{pkgName}}:{{clsName}}" }, { clsName });
							local String is clsDoc: pendingDoc;
							if({ clsDoc == '' && summary != '' }, { clsDoc: summary; });
							if({ summary == '' && clsDoc != '' }, { summary: clsDoc; });
							symbols:add(item: DocSymbol(
								kind: if({ trimmed:sStartsWith(prefix: 'Enum ') }, { 'enum' }, { 'class' }),
								name: clsName,
								qualifiedName: qName,
								signature: cleanSignature(trimmed: trimmed),
								docComment: clsDoc,
								lineNumber: i + 1
							));
						});
						pendingDoc: '';
					}, {
						local Boolean is isLocal: trimmed:sStartsWith(prefix: 'local ');
						local Boolean is isFn: !isLocal && (trimmed:sStartsWith(prefix: 'Function ') || trimmed:sStartsWith(prefix: 'held Function ') || trimmed:sStartsWith(prefix: 'replace Function '));
						if({ isFn && trimmed:sContains(needle: ' is ') }, {
							local String is fnName: extractNameAfterIs(trimmed: trimmed, stopChars: '( ');
							if({ fnName != '' }, {
								local String is qName: if({ pkgName != '' }, { "{{pkgName}}:{{currentClass}}:{{fnName}}" }, { "{{currentClass}}:{{fnName}}" });
								local String is sig: cleanSignature(trimmed: trimmed);
								symbols:add(item: DocSymbol(
									kind: 'method',
									name: fnName,
									qualifiedName: qName,
									signature: sig,
									docComment: pendingDoc,
									lineNumber: i + 1,
									paramNames: extractParamNames(sig: sig)
								));
							});
							pendingDoc: '';
						}, {
							if({ !isLocal && pendingDoc != '' && trimmed:sContains(needle: ' is ') && trimmed:sEndsWith(suffix: ';') && !trimmed:sContains(needle: '(') }, {
								local String is fldName: extractNameAfterIs(trimmed: trimmed, stopChars: ':; ');
								if({ fldName != '' }, {
									local String is qName: if({ pkgName != '' }, { "{{pkgName}}:{{currentClass}}:{{fldName}}" }, { "{{currentClass}}:{{fldName}}" });
									symbols:add(item: DocSymbol(
										kind: 'field',
										name: fldName,
										qualifiedName: qName,
										signature: cleanSignature(trimmed: trimmed),
										docComment: pendingDoc,
										lineNumber: i + 1
									));
								});
							});
							pendingDoc: '';
						});
					});
				});
			});
			i: i + 1;
		});

		return DocFileEntry(
			path: filePath,
			kind: 'spec',
			modifiedNs: modifiedNs,
			size: size,
			packageName: pkgName,
			summary: summary,
			symbols: symbols
		);
	}
}
