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
		if({ rootDir == '' }, { return fullPath; });
		local String is prefix: "{{rootDir}}/";
		if({ fullPath:sStartsWith(prefix: prefix) }, {
			return fullPath:sliceRunes(start: prefix:runeCount(), end: fullPath:runeCount());
		});
		return fullPath;
	}

	local Function of String is lookupAnchor(
		Map of String to String is anchors,
		String is qualifiedName,
		String is classAndMember,
		String is memberName
	){
		if({ anchors:has(key: qualifiedName) }, {
			return anchors:getString(key: qualifiedName, default: '');
		});
		if({ classAndMember != '' && anchors:has(key: classAndMember) }, {
			return anchors:getString(key: classAndMember, default: '');
		});
		if({ memberName != '' && anchors:has(key: memberName) }, {
			return anchors:getString(key: memberName, default: '');
		});
		return '';
	}

	local Function of Boolean is hasParamName(Array of String is paramNames, String is name){
		local Int is i: 0;
		while({ i < paramNames:length() }, {
			if({ paramNames:get(index: i) == name }, { return true; });
			i: i + 1;
		});
		return false;
	}

	local Function of String is resolveSpecDocCrossRefs(
		Map of String to String is specPathBySymbol,
		String is docText,
		Array of String is paramNames,
		String is sigTag
	){
		local String is out: '';
		local Int is pos: 0;
		local Int is len: docText:runeCount();
		while({ pos < len }, {
			local Int is bt: docText:sFind(needle: '`', fromRune: pos);
			local Int is lb: docText:sFind(needle: '[', fromRune: pos);

			# Preserve single-backtick inline code and triple-backtick multi-line code blocks verbatim
			if({ bt >= 0 && (lb < 0 || bt < lb) }, {
				local Boolean is isTriple: (bt + 2 < len) && (docText:runeAt(runeIndex: bt + 1, default: '') == '`') && (docText:runeAt(runeIndex: bt + 2, default: '') == '`');
				if({ isTriple }, {
					local Int is closeTriple: docText:sFind(needle: '```', fromRune: bt + 3);
					if({ closeTriple < 0 }, {
						out: out . docText:sliceRunes(start: pos, end: len);
						return out;
					});
					out: out . docText:sliceRunes(start: pos, end: closeTriple + 3);
					pos: closeTriple + 3;
				}, {
					local Int is closeBt: docText:sFind(needle: '`', fromRune: bt + 1);
					if({ closeBt < 0 }, {
						out: out . docText:sliceRunes(start: pos, end: bt + 1);
						pos: bt + 1;
					}, {
						out: out . docText:sliceRunes(start: pos, end: closeBt + 1);
						pos: closeBt + 1;
					});
				});
			}, {
				if({ lb < 0 }, {
					out: out . docText:sliceRunes(start: pos, end: len);
					return out;
				});
				local Int is rb: docText:sFind(needle: ']', fromRune: lb + 1);
				if({ rb < 0 }, {
					out: out . docText:sliceRunes(start: pos, end: len);
					return out;
				});
				local Boolean is alreadyLink: (rb + 1 < len) && (docText:runeAt(runeIndex: rb + 1, default: '') == '(');
				local String is token: docText:sliceRunes(start: lb + 1, end: rb):trim();
				if({ !alreadyLink && token != '' }, {
					if({ sigTag != '' && hasParamName(paramNames: paramNames, name: token) }, {
						out: "{{out}}{{docText:sliceRunes(start: pos, end: lb)}}[{{token}}](#@arg:{{sigTag}}:{{token}})";
						pos: rb + 1;
					}, {
						if({ specPathBySymbol:has(key: token) }, {
							local String is targetPath: specPathBySymbol:getString(key: token, default: '');
							out: "{{out}}{{docText:sliceRunes(start: pos, end: lb)}}[{{token}}]({{targetPath}})";
							pos: rb + 1;
						}, {
							out: out . docText:sliceRunes(start: pos, end: rb + 1);
							pos: rb + 1;
						});
					});
				}, {
					out: out . docText:sliceRunes(start: pos, end: rb + 1);
					pos: rb + 1;
				});
			});
		});
		return out . docText:sliceRunes(start: pos, end: len);
	}

	## Renders a Markdown overview page for [pkgName] combining its `README.md` and indexed `.spec` types.
	Function of String is renderPackage(
		String is pkgName,
		Map of String to DocPackage is packagesByName,
		Map of String to DocFileEntry is filesByPath
	){
		local String is lf: String:fromCodePoint(code: 10);
		if({ !packagesByName:has(key: pkgName) }, {
			return "# Package Not Found{{lf}}{{lf}}`{{pkgName}}`";
		});
		local DocPackage is pkg: packagesByName:get(key: pkgName, default: DocPackage());
		local String is out: '';
		if({ pkg:readmePath != '' && fileExists(path: pkg:readmePath) }, {
			out: fileRead(path: pkg:readmePath, default: '', onSuccess: {}, onError: {});
		}, {
			out: "# `{{pkgName}}`";
		});

		if({ pkg:specFiles:length() > 0 }, {
			out: "{{out}}{{lf}}{{lf}}---{{lf}}{{lf}}## Indexed `.spec` Types{{lf}}";
			local Int is si: 0;
			while({ si < pkg:specFiles:length() }, {
				local String is sp: pkg:specFiles:get(index: si);
				local DocFileEntry is fe: filesByPath:get(key: sp, default: DocFileEntry());
				local String is title: stem(path: sp);
				local String is relTarget: basename(path: sp);
				local String is desc: if({ fe:summary != '' }, { " — {{fe:summary}}" }, { '' });
				out: "{{out}}{{lf}}- [{{title}}]({{relTarget}}){{desc}}";
				si: si + 1;
			});
		});
		return out;
	}

	## Renders a Markdown API reference page for the indexed `.spec` file at [filePath].
	Function of String is renderSpecFile(
		String is rootDir,
		String is filePath,
		DocFileEntry is fe,
		Map of String to DocPackage is packagesByName,
		Map of String to DocFileEntry is filesByPath,
		Map of String to String is specPathBySymbol
	){
		local String is lf: String:fromCodePoint(code: 10);
		local String is title: stem(path: filePath);
		local String is out: "<!-- @icon class -->{{lf}}# `{{title}}`";
		if({ fe:packageName != '' }, {
			out: "{{out}}{{lf}}{{lf}}> Package: `{{fe:packageName}}` · Source: `{{relativeToRoot(rootDir: rootDir, fullPath: filePath)}}`";
		});
		if({ fe:summary != '' }, {
			out: out . lf . lf . resolveSpecDocCrossRefs(specPathBySymbol: specPathBySymbol, docText: fe:summary, paramNames: Array(), sigTag: '');
		});

		local Map of String to String is bef: [:];
		local Map of String to String is aft: [:];
		local String is docsPath: '';
		if({ fe:packageName != '' && packagesByName:has(key: fe:packageName) }, {
			local DocPackage is pkg: packagesByName:get(key: fe:packageName, default: DocPackage());
			docsPath: pkg:docsPath;
		});
		if({ docsPath == '' }, {
			local String is siblingDocs: join(a: dirname(path: filePath), b: 'DOCS.md');
			if({ filesByPath:has(key: siblingDocs) }, {
				docsPath: siblingDocs;
			});
		});
		if({ docsPath != '' && filesByPath:has(key: docsPath) }, {
			local DocFileEntry is docsFe: filesByPath:get(key: docsPath, default: DocFileEntry());
			bef: docsFe:beforeAnchors;
			aft: docsFe:afterAnchors;
		});

		# Collect qualified anchors from any other indexed DOCS.md (e.g. project-root DOCS.md)
		local Map of String to String is globalBef: [:];
		local Map of String to String is globalAft: [:];
		local Array of String is fileKeys: filesByPath:keys();
		local Int is fi: 0;
		while({ fi < fileKeys:length() }, {
			local String is fk: fileKeys:get(index: fi);
			if({ fk != docsPath }, {
				local DocFileEntry is cand: filesByPath:get(key: fk, default: DocFileEntry());
				if({ cand:kind == 'docs' }, {
					cand:beforeAnchors:each(action: local Function(String is ak, String is av){
						if({ !globalBef:has(key: ak) }, { globalBef:set(key: ak, value: av); });
					});
					cand:afterAnchors:each(action: local Function(String is ak, String is av){
						if({ !globalAft:has(key: ak) }, { globalAft:set(key: ak, value: av); });
					});
				});
			});
			fi: fi + 1;
		});

		if({ fe:symbols:length() == 0 }, {
			out: "{{out}}{{lf}}{{lf}}No public symbols indexed in this file.";
			return out;
		});

		out: "{{out}}{{lf}}{{lf}}---";
		local Int is i: 0;
		while({ i < fe:symbols:length() }, {
			local DocSymbol is sym: fe:symbols:get(index: i);
			local String is clsAndMem: "{{title}}:{{sym:name}}";

			local String is beforeText: lookupAnchor(
				anchors: bef,
				qualifiedName: sym:qualifiedName,
				classAndMember: clsAndMem,
				memberName: sym:name
			);
			if({ beforeText == '' && sym:qualifiedName != '' && globalBef:has(key: sym:qualifiedName) }, {
				beforeText: globalBef:getString(key: sym:qualifiedName, default: '');
			});
			if({ beforeText != '' }, {
				out: out . lf . lf . beforeText;
			});

			local String is sigTag: "L{{sym:lineNumber}}";
			out: "{{out}}{{lf}}{{lf}}<!-- @icon {{sym:kind}} -->{{lf}}### `{{sym:name}}`";
			if({ sym:signature != '' }, {
				out: "{{out}}{{lf}}{{lf}}<!-- @sig {{sigTag}} -->{{lf}}```spec{{lf}}{{sym:signature}}{{lf}}```";
			});
			if({ sym:docComment != '' }, {
				out: out . lf . lf . resolveSpecDocCrossRefs(specPathBySymbol: specPathBySymbol, docText: sym:docComment, paramNames: sym:paramNames, sigTag: sigTag);
			});

			local String is afterText: lookupAnchor(
				anchors: aft,
				qualifiedName: sym:qualifiedName,
				classAndMember: clsAndMem,
				memberName: sym:name
			);
			if({ afterText == '' && sym:qualifiedName != '' && globalAft:has(key: sym:qualifiedName) }, {
				afterText: globalAft:getString(key: sym:qualifiedName, default: '');
			});
			if({ afterText != '' }, {
				out: out . lf . lf . afterText;
			});

			i: i + 1;
		});

		return out;
	}
}
