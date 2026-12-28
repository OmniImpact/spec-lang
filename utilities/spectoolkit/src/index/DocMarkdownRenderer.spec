#! Package spectoolkit:index
#! Synthesizes rich Markdown documentation pages for indexed Spec packages and `.spec` source files.

Class is DocMarkdownRenderer{
	replace [String] is namespace: ['spectoolkit', 'index'];

	merge [[String]] is using: [
		['base', 'sys', [as File(), as Path()]],
		['base', 'struct', [Array, Map]],
		['spectoolkit', 'model', [DocSymbol, DocFileEntry, DocPackage]]
	];

	local Function of String is relativeToRoot(String is rootDir, String is fullPath){
		if { rootDir == '' } then { return fullPath; }
		local String is prefix: "{{rootDir}}/";
		if { fullPath:sStartsWith(prefix: prefix) } then {
			return fullPath:sliceRunes(start: prefix:runeCount(), end: fullPath:runeCount());
		}
		return fullPath;
	}

	local Function of String is lookupAnchor(
		Map of String is anchors,
		String is qualifiedName,
		String is classAndMember,
		String is memberName
	){
		if { anchors:has(key: qualifiedName) } then {
			return anchors:getString(key: qualifiedName);
		}
		if { classAndMember != '' && anchors:has(key: classAndMember) } then {
			return anchors:getString(key: classAndMember);
		}
		if { memberName != '' && anchors:has(key: memberName) } then {
			return anchors:getString(key: memberName);
		}
		return '';
	}

	local Function of Boolean is hasParamName(Array of String is paramNames, String is name){
		local Int is i: 0;
		while { i < paramNames:length() } {
			if { paramNames:get(index: i) == name } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function of String is resolveSpecDocCrossRefs(
		Map of String is specPathBySymbol,
		String is docText,
		Array of String is paramNames,
		String is sigTag
	){
		local String is out: '';
		local Int is pos: 0;
		local Int is len: docText:runeCount();
		while { pos < len } {
			local Int is bt: docText:sFind(needle: '`', fromRune: pos);
			local Int is lb: docText:sFind(needle: '[', fromRune: pos);

			# Preserve single-backtick inline code and triple-backtick multi-line code blocks verbatim
			if { bt >= 0 && (lb < 0 || bt < lb) } then {
				local Boolean is isTriple: (bt + 2 < len)
					&& (docText:runeAt(runeIndex: bt + 1, default: '') == '`')
					&& (docText:runeAt(runeIndex: bt + 2, default: '') == '`');
				if { isTriple } then {
					local Int is closeTriple: docText:sFind(needle: '```', fromRune: bt + 3);
					if { closeTriple < 0 } then {
						out: out . docText:sliceRunes(start: pos, end: len);
						return out;
					}
					out: out . docText:sliceRunes(start: pos, end: closeTriple + 3);
					pos: closeTriple + 3;
				} else {
					local Int is closeBt: docText:sFind(needle: '`', fromRune: bt + 1);
					if { closeBt < 0 } then {
						out: out . docText:sliceRunes(start: pos, end: bt + 1);
						pos: bt + 1;
					} else {
						out: out . docText:sliceRunes(start: pos, end: closeBt + 1);
						pos: closeBt + 1;
					}
				}
			} else {
				if { lb < 0 } then {
					out: out . docText:sliceRunes(start: pos, end: len);
					return out;
				}
				local Int is rb: docText:sFind(needle: ']', fromRune: lb + 1);
				if { rb < 0 } then {
					out: out . docText:sliceRunes(start: pos, end: len);
					return out;
				}
				local Boolean is alreadyLink: (rb + 1 < len) && (docText:runeAt(runeIndex: rb + 1, default: '') == '(');
				local String is token: docText:sliceRunes(start: lb + 1, end: rb):trim();
				if { !alreadyLink && token != '' } then {
					if { sigTag != '' && hasParamName(paramNames: paramNames, name: token) } then {
						out: "{{out}}{{docText:sliceRunes(start: pos, end: lb)}}[{{token}}](#@arg:{{sigTag}}:{{token}})";
						pos: rb + 1;
					} else {
						if { specPathBySymbol:has(key: token) } then {
							local String is targetPath: specPathBySymbol:getString(key: token);
							out: "{{out}}{{docText:sliceRunes(start: pos, end: lb)}}[{{token}}]({{targetPath}})";
							pos: rb + 1;
						} else {
							out: out . docText:sliceRunes(start: pos, end: rb + 1);
							pos: rb + 1;
						}
					}
				} else {
					out: out . docText:sliceRunes(start: pos, end: rb + 1);
					pos: rb + 1;
				}
			}
		}
		return out . docText:sliceRunes(start: pos, end: len);
	}

	## Renders a Markdown overview page for [pkgName] combining its `README.md` and indexed `.spec` types.
	Function of String is renderPackage(
		String is pkgName,
		Map of DocPackage is packagesByName,
		Map of DocFileEntry is filesByPath
	){
		local String is lf: String:fromCodePoint(code: 10);
		if { !packagesByName:has(key: pkgName) } then {
			return "# Package Not Found{{lf}}{{lf}}`{{pkgName}}`";
		}
		local DocPackage is pkg: packagesByName:get(key: pkgName, default: DocPackage());
		local String is out: '';
		if { pkg:readmePath != '' && fileExists(path: pkg:readmePath) } then {
			out: fileReadResult(path: pkg:readmePath):unwrapOr(default: '');
		} else {
			out: "# `{{pkgName}}`";
		}

		if { pkg:specFiles:length() > 0 } then {
			local Array of String is specParts: Array(["{{out}}{{lf}}{{lf}}---{{lf}}{{lf}}## Indexed `.spec` Types{{lf}}"]);
			local Int is si: 0;
			while { si < pkg:specFiles:length() } {
				local String is sp: pkg:specFiles:get(index: si);
				local DocFileEntry is fe: filesByPath:get(key: sp, default: DocFileEntry());
				local String is title: stem(path: sp);
				local String is relTarget: basename(path: sp);
				local String is desc: if({ fe:summary != '' }, { " — {{fe:summary}}" }, { '' });
				specParts:add(item: "{{lf}}- [{{title}}]({{relTarget}}){{desc}}");
				si: si + 1;
			}
			out: specParts:join(separator: '');
		}
		return out;
	}

	## Renders a Markdown API reference page for the indexed `.spec` file at [filePath].
	Function of String is renderSpecFile(
		String is rootDir,
		String is filePath,
		DocFileEntry is fe,
		Map of DocPackage is packagesByName,
		Map of DocFileEntry is filesByPath,
		Map of String is specPathBySymbol
	){
		local String is lf: String:fromCodePoint(code: 10);
		local String is title: stem(path: filePath);
		local String is out: "<!-- @icon class -->{{lf}}# `{{title}}`";
		if { fe:packageName != '' } then {
			out: "{{out}}{{lf}}{{lf}}> Package: `{{fe:packageName}}` · Source: `{{relativeToRoot(rootDir: rootDir, fullPath: filePath)}}`";
		}
		if { fe:summary != '' } then {
			out: out . lf . lf . resolveSpecDocCrossRefs(specPathBySymbol: specPathBySymbol, docText: fe:summary, paramNames: Array(), sigTag: '');
		}

		local Map of String is bef: Map();
		local Map of String is aft: Map();
		local String is docsPath: '';
		if { fe:packageName != '' && packagesByName:has(key: fe:packageName) } then {
			local DocPackage is pkg: packagesByName:get(key: fe:packageName, default: DocPackage());
			docsPath: pkg:docsPath;
		}
		if { docsPath == '' } then {
			local String is siblingDocs: join(a: dirname(path: filePath), b: 'DOCS.md');
			if { filesByPath:has(key: siblingDocs) } then {
				docsPath: siblingDocs;
			}
		}
		if { docsPath != '' && filesByPath:has(key: docsPath) } then {
			local DocFileEntry is docsFe: filesByPath:get(key: docsPath, default: DocFileEntry());
			bef: docsFe:beforeAnchors;
			aft: docsFe:afterAnchors;
		}

		# Collect qualified anchors from any other indexed DOCS.md (e.g. project-root DOCS.md)
		local Map of String is globalBef: Map();
		local Map of String is globalAft: Map();
		local Array of String is fileKeys: filesByPath:keys();
		local Int is fi: 0;
		while { fi < fileKeys:length() } {
			local String is fk: fileKeys:get(index: fi);
			if { fk != docsPath } then {
				local DocFileEntry is cand: filesByPath:get(key: fk, default: DocFileEntry());
				if { cand:kind == 'docs' } then {
					cand:beforeAnchors:each(action: local Function(String is ak, String is av){
						if { !globalBef:has(key: ak) } then { globalBef:set(key: ak, value: av); }
					});
					cand:afterAnchors:each(action: local Function(String is ak, String is av){
						if { !globalAft:has(key: ak) } then { globalAft:set(key: ak, value: av); }
					});
				}
			}
			fi: fi + 1;
		}

		if { fe:symbols:length() == 0 } then {
			out: "{{out}}{{lf}}{{lf}}No public symbols indexed in this file.";
			return out;
		}

		local Array of String is symParts: Array(["{{out}}{{lf}}{{lf}}---"]);
		local Int is i: 0;
		while { i < fe:symbols:length() } {
			local DocSymbol is sym: fe:symbols:get(index: i);
			local String is clsAndMem: "{{title}}:{{sym:name}}";

			local String is beforeText: lookupAnchor(
				anchors: bef,
				qualifiedName: sym:qualifiedName,
				classAndMember: clsAndMem,
				memberName: sym:name
			);
			if { beforeText == '' && sym:qualifiedName != '' && globalBef:has(key: sym:qualifiedName) } then {
				beforeText: globalBef:getString(key: sym:qualifiedName);
			}
			if { beforeText != '' } then {
				symParts:add(item: lf . lf . beforeText);
			}

			local String is sigTag: "L{{sym:lineNumber}}";
			symParts:add(item: "{{lf}}{{lf}}<!-- @icon {{sym:kind}} -->{{lf}}### `{{sym:name}}`");
			if { sym:signature != '' } then {
				symParts:add(item: "{{lf}}{{lf}}<!-- @sig {{sigTag}} -->{{lf}}```spec{{lf}}{{sym:signature}}{{lf}}```");
			}
			if { sym:docComment != '' } then {
				local String is resolvedDoc: resolveSpecDocCrossRefs(
					specPathBySymbol: specPathBySymbol,
					docText: sym:docComment,
					paramNames: sym:paramNames,
					sigTag: sigTag
				);
				symParts:add(item: "{{lf}}{{lf}}{{resolvedDoc}}");
			}

			local String is afterText: lookupAnchor(
				anchors: aft,
				qualifiedName: sym:qualifiedName,
				classAndMember: clsAndMem,
				memberName: sym:name
			);
			if { afterText == '' && sym:qualifiedName != '' && globalAft:has(key: sym:qualifiedName) } then {
				afterText: globalAft:getString(key: sym:qualifiedName);
			}
			if { afterText != '' } then {
				symParts:add(item: lf . lf . afterText);
			}

			i: i + 1;
		}

		return symParts:join(separator: '');
	}
}
