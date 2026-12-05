#! Package specdocbrowser:index
#! Synthesizes rich Markdown documentation pages for indexed Spec packages and `.spec` source files.

Class is DocMarkdownRenderer{
	replace [String] is namespace: ['specdocbrowser', 'index'];

	merge [[String]] is using: [
		['base', 'sys', [as File(), as Path()]],
		['base', 'struct', [Array, Map]],
		['specdocbrowser', 'model', [DocSymbol, DocFileEntry, DocPackage]]
	];

	local Function of String is relativeToRoot(String is rootDir, String is fullPath){
		if({ rootDir == '' }, { return fullPath; });
		local String is prefix: rootDir . '/';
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
		local Int is safety: 0;
		while({ pos < len && safety < 128 }, {
			local Int is lb: docText:sFind(needle: '[', fromRune: pos);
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
					out: out . docText:sliceRunes(start: pos, end: lb) . '[' . token . '](#@arg:' . sigTag . ':' . token . ')';
					pos: rb + 1;
				}, {
					if({ specPathBySymbol:has(key: token) }, {
						local String is targetPath: specPathBySymbol:getString(key: token, default: '');
						out: out . docText:sliceRunes(start: pos, end: lb) . '[' . token . '](' . targetPath . ')';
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
			safety: safety + 1;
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
			return '# Package Not Found' . lf . lf . '`' . pkgName . '`';
		});
		local DocPackage is pkg: packagesByName:get(key: pkgName, default: DocPackage());
		local String is out: '';
		if({ pkg:readmePath != '' && fileExists(path: pkg:readmePath) }, {
			out: fileRead(path: pkg:readmePath, default: '', onSuccess: {}, onError: {});
		}, {
			out: '# `' . pkgName . '`';
		});

		if({ pkg:specFiles:length() > 0 }, {
			out: out . lf . lf . '---' . lf . lf . '## Indexed `.spec` Types' . lf;
			local Int is si: 0;
			while({ si < pkg:specFiles:length() }, {
				local String is sp: pkg:specFiles:get(index: si);
				local DocFileEntry is fe: filesByPath:get(key: sp, default: DocFileEntry());
				local String is title: stem(path: sp);
				local String is relTarget: basename(path: sp);
				local String is desc: if({ fe:summary != '' }, { ' — ' . fe:summary }, { '' });
				out: out . lf . '- [' . title . '](' . relTarget . ')' . desc;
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
		local String is out: '<!-- @icon class -->' . lf . '# `' . title . '`';
		if({ fe:packageName != '' }, {
			out: out . lf . lf . '> Package: `' . fe:packageName . '` · Source: `' . relativeToRoot(rootDir: rootDir, fullPath: filePath) . '`';
		});
		if({ fe:summary != '' }, {
			out: out . lf . lf . resolveSpecDocCrossRefs(specPathBySymbol: specPathBySymbol, docText: fe:summary, paramNames: Array(), sigTag: '');
		});

		local Map of String to String is bef: [:];
		local Map of String to String is aft: [:];
		if({ fe:packageName != '' && packagesByName:has(key: fe:packageName) }, {
			local DocPackage is pkg: packagesByName:get(key: fe:packageName, default: DocPackage());
			if({ pkg:docsPath != '' && filesByPath:has(key: pkg:docsPath) }, {
				local DocFileEntry is docsFe: filesByPath:get(key: pkg:docsPath, default: DocFileEntry());
				bef: docsFe:beforeAnchors;
				aft: docsFe:afterAnchors;
			});
		});

		if({ fe:symbols:length() == 0 }, {
			out: out . lf . lf . 'No public symbols indexed in this file.';
			return out;
		});

		out: out . lf . lf . '---';
		local Int is i: 0;
		while({ i < fe:symbols:length() }, {
			local DocSymbol is sym: fe:symbols:get(index: i);
			local String is clsAndMem: title . ':' . sym:name;

			local String is beforeText: lookupAnchor(
				anchors: bef,
				qualifiedName: sym:qualifiedName,
				classAndMember: clsAndMem,
				memberName: sym:name
			);
			if({ beforeText != '' }, {
				out: out . lf . lf . beforeText;
			});

			local String is sigTag: 'L' . (sym:lineNumber as String);
			out: out . lf . lf . '<!-- @icon ' . sym:kind . ' -->' . lf . '### `' . sym:name . '`';
			if({ sym:signature != '' }, {
				out: out . lf . lf . '<!-- @sig ' . sigTag . ' -->' . lf . '```spec' . lf . sym:signature . lf . '```';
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
			if({ afterText != '' }, {
				out: out . lf . lf . afterText;
			});

			i: i + 1;
		});

		return out;
	}
}
