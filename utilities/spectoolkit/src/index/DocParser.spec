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
		if { lines:length() == 0 } then { return ''; }
		local String is first: lines:get(index: 0):trim();
		if { !first:sStartsWith(prefix: '# ') } then { return ''; }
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
		while { i < lines:length() } {
			local String is t: lines:get(index: i):trim();
			if { t:sStartsWith(prefix: '```') } then {
				inFence: !inFence;
			} else {
				if { !inFence } then {
					local Int is lvl: 0;
					local String is prefix: '';
					if { t:sStartsWith(prefix: '#### ') } then { lvl: 4; prefix: '#### '; }
					if { t:sStartsWith(prefix: '### ') } then { lvl: 3; prefix: '### '; }
					if { t:sStartsWith(prefix: '## ') } then { lvl: 2; prefix: '## '; }
					if { t:sStartsWith(prefix: '# ') } then { lvl: 1; prefix: '# '; }
					if { lvl > 0 } then {
						local String is h: t:sliceRunes(start: prefix:runeCount(), end: t:runeCount()):trim();
						h: h:sReplaceAll(search: '`', replacement: ''):sReplaceAll(search: '**', replacement: ''):sReplaceAll(search: '__', replacement: ''):trim();
						if { h != '' } then {
							out:add(item: "{{lvl}}:{{h}}");
						}
					}
				}
			}
			i: i + 1;
		}
		return out;
	}

	Function of String is formatDocLine(String is docText){
		local String is t: docText:trim();
		if { t:sStartsWith(prefix: '@param ') } then {
			local String is rest: t:sliceRunes(start: 7, end: t:runeCount()):trim();
			local Int is colonIdx: rest:sFind(needle: ':');
			if { colonIdx > 0 } then {
				local String is pname: rest:sliceRunes(start: 0, end: colonIdx):trim();
				local String is pdesc: rest:sliceRunes(start: colonIdx + 1, end: rest:runeCount()):trim();
				return "- **Param** `{{pname}}`: {{pdesc}}";
			}
			return "- **Param**: {{rest}}";
		}
		if { t:sStartsWith(prefix: '@return:') || t:sStartsWith(prefix: '@return ') } then {
			local String is rest: t:sliceRunes(start: 8, end: t:runeCount()):trim();
			return "- **Returns**: {{rest}}";
		}
		if { t:sStartsWith(prefix: '@fallback:') || t:sStartsWith(prefix: '@fallback ') } then {
			local String is rest: t:sliceRunes(start: 10, end: t:runeCount()):trim();
			return "- **Fallback**: {{rest}}";
		}
		if { t:sStartsWith(prefix: '@notice:') || t:sStartsWith(prefix: '@notice ') } then {
			local String is rest: t:sliceRunes(start: 8, end: t:runeCount()):trim();
			return "> **Note**: {{rest}}";
		}
		if { t:sStartsWith(prefix: '@see ') } then {
			local String is rest: t:sliceRunes(start: 5, end: t:runeCount()):trim();
			return "- **See**: `{{rest}}`";
		}
		if { t:sStartsWith(prefix: '@example:') || t == '@example' } then {
			return '**Example:**';
		}
		return docText;
	}

	Function of String is stripDocPrefix(String is trimmed){
		if { trimmed:sStartsWith(prefix: '#!') } then {
			local String is s: trimmed:sliceRunes(start: 2, end: trimmed:runeCount());
			if { s:sStartsWith(prefix: ' ') } then { s: s:sliceRunes(start: 1, end: s:runeCount()); }
			return s;
		}
		if { trimmed:sStartsWith(prefix: '##') } then {
			local String is s: trimmed:sliceRunes(start: 2, end: trimmed:runeCount());
			if { s:sStartsWith(prefix: ' ') } then { s: s:sliceRunes(start: 1, end: s:runeCount()); }
			return s;
		}
		return '';
	}

	Function of String is extractNameAfterIs(String is trimmed, String is stopChars){
		local Int is isIdx: trimmed:sFind(needle: ' is ');
		if { isIdx < 0 } then { return ''; }
		local String is rest: trimmed:sliceRunes(start: isIdx + 4, end: trimmed:runeCount()):trim();
		local Int is len: rest:runeCount();
		local Int is i: 0;
		while { i < len } {
			local String is ch: rest:runeAt(runeIndex: i, default: '');
			if { stopChars:sContains(needle: ch) } then {
				return rest:sliceRunes(start: 0, end: i):trim();
			}
			i: i + 1;
		}
		return rest:trim();
	}

	Function of String is cleanSignature(String is trimmed){
		local String is s: trimmed;
		if { s:sEndsWith(suffix: '{') } then {
			s: s:sliceRunes(start: 0, end: s:runeCount() - 1):trim();
		}
		if { s:sEndsWith(suffix: ';') } then {
			s: s:sliceRunes(start: 0, end: s:runeCount() - 1):trim();
		}
		return s;
	}

	Function of Array of String is extractParamNames(String is sig){
		local Array of String is out: Array();
		local Int is lp: sig:sFind(needle: '(');
		local Int is rp: sig:sFind(needle: ')', fromRune: if({ lp >= 0 }, { lp + 1 }, { 0 }));
		if { lp < 0 || rp <= lp + 1 } then { return out; }
		local String is inner: sig:sliceRunes(start: lp + 1, end: rp);
		local Array of String is parts: inner:sSplit(delimiter: ',');
		local Int is i: 0;
		while { i < parts:length() } {
			local String is part: parts:get(index: i):trim();
			local String is pname: extractNameAfterIs(trimmed: part, stopChars: ':; =)');
			if { pname != '' } then {
				out:add(item: pname);
			}
			i: i + 1;
		}
		return out;
	}

	Function of Array of String is extractMarkdownLinks(String is content){
		local Array of String is out: Array();
		local Int is pos: 0;
		local Int is safety: 0;
		while { safety < 256 } {
			local Int is lb: content:sFind(needle: '[', fromRune: pos);
			if { lb < 0 } then { return out; }
			local Int is rb: content:sFind(needle: '](', fromRune: lb);
			if { rb < 0 } then { return out; }
			local Int is rp: content:sFind(needle: ')', fromRune: rb + 2);
			if { rp < 0 } then { return out; }
			local String is target: content:sliceRunes(start: rb + 2, end: rp):trim();
			if { target != '' && !target:sStartsWith(prefix: 'http://') && !target:sStartsWith(prefix: 'https://') && !target:sStartsWith(prefix: '#') } then {
				local Int is hashIdx: target:sFind(needle: '#');
				local String is rel: target;
				if { hashIdx >= 0 } then { rel: target:sliceRunes(start: 0, end: hashIdx):trim(); }
				if { rel != '' } then {
					out:add(item: rel);
				}
			}
			pos: rp + 1;
			safety: safety + 1;
		}
		return out;
	}

	Function is parseDocsAnchors(
		String is content,
		Map of String is beforeAnchors,
		Map of String is afterAnchors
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
			if { cleaned != '' && activeKey != '' } then {
				if { activeMode == 1 } then {
					if { beforeAnchors:has(key: activeKey) } then {
						local String is prev: beforeAnchors:get(key: activeKey, default: '');
						beforeAnchors:set(key: activeKey, value: "{{prev}}{{lf}}{{lf}}{{cleaned}}");
					} else {
						beforeAnchors:set(key: activeKey, value: cleaned);
					}
				}
				if { activeMode == 2 } then {
					if { afterAnchors:has(key: activeKey) } then {
						local String is prev: afterAnchors:get(key: activeKey, default: '');
						afterAnchors:set(key: activeKey, value: "{{prev}}{{lf}}{{lf}}{{cleaned}}");
					} else {
						afterAnchors:set(key: activeKey, value: cleaned);
					}
				}
			}
		};

		local Int is i: 0;
		while { i < lines:length() } {
			local String is rawLine: lines:get(index: i);
			local String is trimmed: rawLine:trim();

			if { trimmed:sStartsWith(prefix: '```') || trimmed:sStartsWith(prefix: '~~~') } then {
				inFence: !inFence;
				if { activeMode != 0 } then {
					if { activeBody == '' } then { activeBody: rawLine; } else { activeBody: activeBody . lf . rawLine; }
				}
				i: i + 1;
			} else {
				if { !inFence && trimmed:sStartsWith(prefix: '<!--') && trimmed:sContains(needle: '-->') } then {
					local Int is endIdx: trimmed:sFind(needle: '-->');
					local String is inner: trimmed:sliceRunes(start: 4, end: endIdx):trim();

					local Boolean is isTag: false;
					local Int is nextMode: 0;
					local String is nextKey: '';

					if { inner:sStartsWith(prefix: '@before ') } then {
						isTag: true;
						nextMode: 1;
						nextKey: inner:sliceRunes(start: 8, end: inner:runeCount()):trim();
					}
					if { inner:sStartsWith(prefix: '@after ') } then {
						isTag: true;
						nextMode: 2;
						nextKey: inner:sliceRunes(start: 7, end: inner:runeCount()):trim();
					}
					if { inner == '@end' } then {
						isTag: true;
						nextMode: 0;
						nextKey: '';
					}

					if { isTag } then {
						flushActive();
						activeMode: nextMode;
						activeKey: nextKey;
						activeBody: '';
						i: i + 1;
					} else {
						if { activeMode != 0 } then {
							if { activeBody == '' } then { activeBody: rawLine; } else { activeBody: activeBody . lf . rawLine; }
						}
						i: i + 1;
					}
				} else {
					if { !inFence && activeMode != 0 && (trimmed == '---' || trimmed:sStartsWith(prefix: '# ') || trimmed:sStartsWith(prefix: '## ')) } then {
						flushActive();
						activeMode: 0;
						activeKey: '';
						activeBody: '';
					} else {
						if { activeMode != 0 } then {
							if { activeBody == '' } then { activeBody: rawLine; } else { activeBody: activeBody . lf . rawLine; }
						}
					}
					i: i + 1;
				}
			}
		}

		flushActive();
	}

	local Function of String is qualifiedMemberName(String is pkgName, String is currentClass, String is name){
		if { pkgName != '' } then {
			return "{{pkgName}}:{{currentClass}}:{{name}}";
		}
		return "{{currentClass}}:{{name}}";
	}

	local Function is parseMemberDecl(
		String is trimmed,
		String is pkgName,
		String is currentClass,
		String is pendingDoc,
		Int is lineNumber,
		Array of DocSymbol is symbols
	){
		local Boolean is isLocal: trimmed:sStartsWith(prefix: 'local ');
		if { isLocal || !trimmed:sContains(needle: ' is ') } then { return; }
		local Boolean is isFn: trimmed:sStartsWith(prefix: 'Function ')
			|| trimmed:sStartsWith(prefix: 'held Function ')
			|| trimmed:sStartsWith(prefix: 'replace Function ');
		if { isFn } then {
			local String is fnName: extractNameAfterIs(trimmed: trimmed, stopChars: '( ');
			if { fnName != '' } then {
				local String is sig: cleanSignature(trimmed: trimmed);
				symbols:add(item: DocSymbol(
					kind: 'method',
					name: fnName,
					qualifiedName: qualifiedMemberName(pkgName: pkgName, currentClass: currentClass, name: fnName),
					signature: sig,
					docComment: pendingDoc,
					lineNumber: lineNumber,
					paramNames: extractParamNames(sig: sig)
				));
			}
			return;
		}
		if { pendingDoc != '' && trimmed:sEndsWith(suffix: ';') && !trimmed:sContains(needle: '(') } then {
			local String is fldName: extractNameAfterIs(trimmed: trimmed, stopChars: ':; ');
			if { fldName != '' } then {
				symbols:add(item: DocSymbol(
					kind: 'field',
					name: fldName,
					qualifiedName: qualifiedMemberName(pkgName: pkgName, currentClass: currentClass, name: fldName),
					signature: cleanSignature(trimmed: trimmed),
					docComment: pendingDoc,
					lineNumber: lineNumber
				));
			}
		}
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
		while { i < lines:length() } {
			local String is rawLine: lines:get(index: i);
			local String is trimmed: rawLine:trim();

			if { trimmed:sStartsWith(prefix: '#!') || trimmed:sStartsWith(prefix: '##') } then {
				local String is rawDoc: stripDocPrefix(trimmed: trimmed);
				local String is docTrim: rawDoc:trim();
				if { inHeader && trimmed:sStartsWith(prefix: '#!') && docTrim:sStartsWith(prefix: 'Package ') } then {
					pkgName: docTrim:sliceRunes(start: 8, end: docTrim:runeCount()):trim();
				} else {
					if { docTrim:sStartsWith(prefix: '```') || docTrim:sStartsWith(prefix: '~~~') } then {
						inDocFence: !inDocFence;
					}
					local String is formatted: if({ inDocFence }, { rawDoc }, { formatDocLine(docText: rawDoc) });
					if { pendingDoc == '' } then {
						if { docTrim != '' } then { pendingDoc: formatted; }
					} else {
						pendingDoc: pendingDoc . lf . formatted;
					}
				}
			} else {
				if { trimmed == '' || trimmed:sStartsWith(prefix: '#') } then {
					if { trimmed == '' } then {
						if { inHeader && pendingDoc != '' && summary == '' } then {
							summary: pendingDoc;
						}
						pendingDoc: '';
						inHeader: false;
						inDocFence: false;
					}
				} else {
					inHeader: false;
					local Boolean is isClassDecl: (trimmed:sStartsWith(prefix: 'Class ') || trimmed:sStartsWith(prefix: 'Enum ')) && trimmed:sContains(needle: ' is ');
					if { isClassDecl } then {
						local String is clsName: extractNameAfterIs(trimmed: trimmed, stopChars: '{ (');
						if { clsName != '' } then {
							currentClass: clsName;
							local String is qName: if({ pkgName != '' }, { "{{pkgName}}:{{clsName}}" }, { clsName });
							local String is clsDoc: pendingDoc;
							if { clsDoc == '' && summary != '' } then { clsDoc: summary; }
							if { summary == '' && clsDoc != '' } then { summary: clsDoc; }
							symbols:add(item: DocSymbol(
								kind: if({ trimmed:sStartsWith(prefix: 'Enum ') }, { 'enum' }, { 'class' }),
								name: clsName,
								qualifiedName: qName,
								signature: cleanSignature(trimmed: trimmed),
								docComment: clsDoc,
								lineNumber: i + 1
							));
						}
						pendingDoc: '';
					} else {
						parseMemberDecl(
							trimmed: trimmed,
							pkgName: pkgName,
							currentClass: currentClass,
							pendingDoc: pendingDoc,
							lineNumber: i + 1,
							symbols: symbols
						);
						pendingDoc: '';
					}
				}
			}
			i: i + 1;
		}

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
