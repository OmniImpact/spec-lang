#! Package specdocbrowser:index
#! Project documentation indexer, binary cache (BinaryWriter/BinaryReader),
#! live FileWatcher monitor, and TreeNode/Markdown synthesizer.

Class is DocIndex{
	replace [String] is namespace: ['specdocbrowser', 'index'];

	merge [[String]] is using: [
		['base', 'sys', [as File(), as Path(), as Dir(), FileInfo, FileWatcher, FileWatchEvent, FileChangeKind]],
		['base', 'struct', [Array, Map]],
		['base', 'data', [BinaryWriter, BinaryReader]],
		['base', 'wardrobe', TreeNode],
		['specdocbrowser', 'model', [DocSymbol, DocFileEntry, DocPackage, SearchHit, SearchHitKind]],
		['specdocbrowser', 'util', BrowserIcons],
		['specdocbrowser', 'index', [DocParser, DocSearchRanker]]
	];

	held Int is INDEX_VERSION: 4;
	held String is INDEX_MAGIC: 'SPDX';
	held String is INDEX_FILENAME: '.specdoc.idx';

	String is rootDir: '';
	Map of String to DocFileEntry is filesByPath: [:];
	Map of String to DocPackage is packagesByName: [:];
	Map of String to String is specPathBySymbol: [:];
	Array of String is packageOrder: Array();
	Array of String is linkedGuides: Array();
	FileWatcher is watcher: FileWatcher();
	Boolean is watcherActive: false;
	local DocParser is parser: DocParser();
	local DocSearchRanker is ranker: DocSearchRanker();

	local Function of Boolean is isIgnoredDirName(String is name){
		if({ name == '' || name:sStartsWith(prefix: '.') }, { return true; });
		if({ name == 'bin' || name == 'build' || name == 'bootstrap' || name == 'obj' || name == 'node_modules' }, { return true; });
		return false;
	}

	local Function of String is cachePath(){
		if({ :rootDir == '' }, { return ''; });
		return join(a: :rootDir, b: DocIndex:INDEX_FILENAME);
	}

	local Function of String is relativeToRoot(String is fullPath){
		if({ :rootDir == '' }, { return fullPath; });
		local String is prefix: :rootDir . '/';
		if({ fullPath:sStartsWith(prefix: prefix) }, {
			return fullPath:sliceRunes(start: prefix:runeCount(), end: fullPath:runeCount());
		});
		return fullPath;
	}

	local Function of String is inferPackageName(String is dirPath){
		local String is rel: :relativeToRoot(fullPath: dirPath);
		if({ rel == :rootDir || rel == '' || rel == '.' }, {
			return basename(path: :rootDir);
		});
		return rel:sReplaceAll(search: '/', replacement: ':');
	}

	local Function is writeStringArray(BinaryWriter is w, Array of String is arr){
		w:writeUVarint(v: arr:length());
		local Int is i: 0;
		while({ i < arr:length() }, {
			w:writeString(s: arr:get(index: i));
			i: i + 1;
		});
	}

	local Function of Array of String is readStringArray(BinaryReader is r){
		local Int is count: r:readUVarintOr(default: 0);
		local Array of String is out: Array();
		local Int is i: 0;
		while({ i < count }, {
			out:add(item: r:readStringOr(default: ''));
			i: i + 1;
		});
		return out;
	}

	local Function is writeStringMap(BinaryWriter is w, Map of String to String is m){
		local Array of String is keys: m:keys();
		w:writeUVarint(v: keys:length());
		local Int is i: 0;
		while({ i < keys:length() }, {
			local String is k: keys:get(index: i);
			w:writeString(s: k);
			w:writeString(s: m:getString(key: k, default: ''));
			i: i + 1;
		});
	}

	local Function of Map of String to String is readStringMap(BinaryReader is r){
		local Int is count: r:readUVarintOr(default: 0);
		local Map of String to String is out: [:];
		local Int is i: 0;
		while({ i < count }, {
			local String is k: r:readStringOr(default: '');
			local String is v: r:readStringOr(default: '');
			if({ k != '' }, { out:set(key: k, value: v); });
			i: i + 1;
		});
		return out;
	}

	Function is saveBinaryIndex(){
		local String is path: :cachePath();
		if({ path == '' }, { return; });

		local BinaryWriter is w: BinaryWriter(initialCapacity: 4096);
		w:writeString(s: DocIndex:INDEX_MAGIC);
		w:writeUVarint(v: DocIndex:INDEX_VERSION);
		local Array of String is keys: :filesByPath:keys();
		w:writeUVarint(v: keys:length());

		local Int is i: 0;
		while({ i < keys:length() }, {
			local DocFileEntry is fe: :filesByPath:get(key: keys:get(index: i), default: DocFileEntry());
			w:writeString(s: fe:path);
			w:writeString(s: fe:kind);
			w:writeI64(v: fe:modifiedNs);
			w:writeI64(v: fe:size);
			w:writeString(s: fe:packageName);
			w:writeString(s: fe:title);
			w:writeString(s: fe:summary);
			w:writeString(s: fe:searchTextLower);
			:writeStringArray(w: w, arr: fe:headings);

			w:writeUVarint(v: fe:symbols:length());
			local Int is si: 0;
			while({ si < fe:symbols:length() }, {
				local DocSymbol is sym: fe:symbols:get(index: si);
				w:writeString(s: sym:kind);
				w:writeString(s: sym:name);
				w:writeString(s: sym:qualifiedName);
				w:writeString(s: sym:signature);
				w:writeString(s: sym:docComment);
				w:writeUVarint(v: sym:lineNumber);
				:writeStringArray(w: w, arr: sym:paramNames);
				si: si + 1;
			});

			:writeStringMap(w: w, m: fe:beforeAnchors);
			:writeStringMap(w: w, m: fe:afterAnchors);
			:writeStringArray(w: w, arr: fe:links);
			i: i + 1;
		});

		local String is payload: w:toString();
		w:dispose();
		fileWrite(path: path, content: payload, onSuccess: {}, onError: {});
	}

	Function of Boolean is loadBinaryIndex(){
		local String is path: :cachePath();
		if({ path == '' || !fileExists(path: path) }, { return false; });

		local String is raw: fileRead(path: path, default: '', onSuccess: {}, onError: {});
		if({ raw == '' }, { return false; });

		local BinaryReader is r: BinaryReader:fromString(data: raw);
		local String is magic: r:readStringOr(default: '');
		local Int is ver: r:readUVarintOr(default: 0);
		if({ magic != DocIndex:INDEX_MAGIC || ver != DocIndex:INDEX_VERSION }, {
			r:dispose();
			return false;
		});

		local Int is fileCount: r:readUVarintOr(default: 0);
		local Int is i: 0;
		while({ i < fileCount }, {
			local String is fPath: r:readStringOr(default: '');
			local String is fKind: r:readStringOr(default: 'spec');
			local Int is fMod: r:readI64Or(default: 0);
			local Int is fSize: r:readI64Or(default: 0);
			local String is fPkg: r:readStringOr(default: '');
			local String is fTitle: r:readStringOr(default: '');
			local String is fSummary: r:readStringOr(default: '');
			local String is fSearchLower: r:readStringOr(default: '');
			local Array of String is fHeadings: :readStringArray(r: r);

			local Int is symCount: r:readUVarintOr(default: 0);
			local Array of DocSymbol is syms: Array();
			local Int is si: 0;
			while({ si < symCount }, {
				syms:add(item: DocSymbol(
					kind: r:readStringOr(default: 'method'),
					name: r:readStringOr(default: ''),
					qualifiedName: r:readStringOr(default: ''),
					signature: r:readStringOr(default: ''),
					docComment: r:readStringOr(default: ''),
					lineNumber: r:readUVarintOr(default: 0),
					paramNames: :readStringArray(r: r)
				));
				si: si + 1;
			});

			local Map of String to String is bef: :readStringMap(r: r);
			local Map of String to String is aft: :readStringMap(r: r);
			local Array of String is lnk: :readStringArray(r: r);

			if({ fPath != '' }, {
				:filesByPath:set(key: fPath, value: DocFileEntry(
					path: fPath,
					kind: fKind,
					modifiedNs: fMod,
					size: fSize,
					packageName: fPkg,
					title: fTitle,
					summary: fSummary,
					searchTextLower: fSearchLower,
					headings: fHeadings,
					symbols: syms,
					beforeAnchors: bef,
					afterAnchors: aft,
					links: lnk
				));
			});
			i: i + 1;
		});

		r:dispose();
		return true;
	}

	local Function of DocFileEntry is indexSingleFile(String is filePath, String is forceKind){
		local FileInfo is info: fileInfo(path: filePath);
		if({ !info:exists || info:isDir }, {
			return DocFileEntry();
		});

		if({ :filesByPath:has(key: filePath) }, {
			local DocFileEntry is cached: :filesByPath:get(key: filePath, default: DocFileEntry());
			if({ cached:path == filePath && cached:modifiedNs == info:modifiedNs && cached:size == info:size }, {
				return cached;
			});
		});

		local String is content: fileRead(path: filePath, default: '', onSuccess: {}, onError: {});
		local String is bname: basename(path: filePath);
		local String is kind: forceKind;
		if({ kind == '' }, {
			if({ bname:sEndsWith(suffix: '.spec') }, {
				kind: 'spec';
			}, {
				if({ bname == 'README.md' }, {
					kind: 'readme';
				}, {
					if({ bname == 'DOCS.md' }, {
						kind: 'docs';
					}, {
						kind: 'md';
					});
				});
			});
		});

		if({ kind == 'spec' }, {
			local DocFileEntry is fe: :parser:parseSpecFile(
				filePath: filePath,
				content: content,
				modifiedNs: info:modifiedNs,
				size: info:size
			);
			if({ fe:packageName == '' }, {
				fe:packageName: :inferPackageName(dirPath: dirname(path: filePath));
			});
			fe:searchTextLower: content:toLower();
			:filesByPath:set(key: filePath, value: fe);
			return fe;
		});

		local Map of String to String is bef: [:];
		local Map of String to String is aft: [:];
		if({ kind == 'docs' }, {
			:parser:parseDocsAnchors(content: content, beforeAnchors: bef, afterAnchors: aft);
		});
		local Array of String is links: if({ kind == 'readme' || kind == 'docs' || kind == 'md' }, {
			:parser:extractMarkdownLinks(content: content)
		}, {
			Array()
		});
		local DocFileEntry is mdEntry: DocFileEntry(
			path: filePath,
			kind: kind,
			modifiedNs: info:modifiedNs,
			size: info:size,
			packageName: :inferPackageName(dirPath: dirname(path: filePath)),
			title: :parser:extractPrimaryHeader(content: content),
			searchTextLower: content:toLower(),
			headings: :parser:extractHeadings(content: content),
			beforeAnchors: bef,
			afterAnchors: aft,
			links: links
		);
		:filesByPath:set(key: filePath, value: mdEntry);
		return mdEntry;
	}

	local Function is collectFilesRecursive(String is dirPath, Array of String is discovered, Array of String is linkQueue){
		local Array of String is entries: dirList(path: dirPath);
		local Int is i: 0;
		while({ i < entries:length() }, {
			local String is name: entries:get(index: i, default: '');
			if({ name != '' && !:isIgnoredDirName(name: name) }, {
				local String is full: join(a: dirPath, b: name);
				local FileInfo is info: fileInfo(path: full);
				if({ info:exists }, {
					if({ info:isDir }, {
						:collectFilesRecursive(dirPath: full, discovered: discovered, linkQueue: linkQueue);
					}, {
						if({ name:sEndsWith(suffix: '.spec') || name == 'README.md' || name == 'DOCS.md' }, {
							local DocFileEntry is fe: :indexSingleFile(filePath: full, forceKind: '');
							discovered:add(item: full);
							if({ fe:kind == 'readme' || fe:kind == 'docs' }, {
								local String is baseDir: dirname(path: full);
								local Int is li: 0;
								while({ li < fe:links:length() }, {
									local String is rel: fe:links:get(index: li);
									local String is target: normalize(path: join(a: baseDir, b: rel));
									if({ isDir(path: target) }, {
										target: join(a: target, b: 'README.md');
									});
									if({ target:sEndsWith(suffix: '.md') && fileExists(path: target) }, {
										linkQueue:add(item: target);
									});
									li: li + 1;
								});
							});
						});
					});
				});
			});
			i: i + 1;
		});
	}

	local Function is rebuildPackages(){
		:packagesByName:clear();
		:specPathBySymbol:clear();
		:packageOrder:clear();
		:linkedGuides:clear();

		local Array of String is keys: :filesByPath:keys();
		local Int is i: 0;
		while({ i < keys:length() }, {
			local String is fPath: keys:get(index: i);
			local DocFileEntry is fe: :filesByPath:get(key: fPath, default: DocFileEntry());
			if({ fe:kind == 'md' }, {
				:linkedGuides:add(item: fPath);
			}, {
				local String is pkgName: if({ fe:packageName != '' }, { fe:packageName }, { :inferPackageName(dirPath: dirname(path: fPath)) });
				if({ !:packagesByName:has(key: pkgName) }, {
					:packagesByName:set(key: pkgName, value: DocPackage(
						name: pkgName,
						dirPath: dirname(path: fPath)
					));
					:packageOrder:add(item: pkgName);
				});
				local DocPackage is pkg: :packagesByName:get(key: pkgName, default: DocPackage());
				if({ fe:kind == 'readme' }, { pkg:readmePath: fPath; });
				if({ fe:kind == 'docs' }, { pkg:docsPath: fPath; });
				if({ fe:kind == 'spec' }, {
					pkg:specFiles:add(item: fPath);
					local String is clsName: stem(path: fPath);
					if({ !:specPathBySymbol:has(key: clsName) }, {
						:specPathBySymbol:set(key: clsName, value: fPath);
					});
					if({ pkgName != '' }, {
						:specPathBySymbol:set(key: pkgName . ':' . clsName, value: fPath);
					});
				});
			});
			i: i + 1;
		});
	}

	Function is indexDirectory(String is dir){
		:rootDir: normalize(path: dir);
		:filesByPath:clear();
		:loadBinaryIndex();

		local Array of String is discovered: Array();
		local Array of String is linkQueue: Array();
		:collectFilesRecursive(dirPath: :rootDir, discovered: discovered, linkQueue: linkQueue);

		# Follow links from README.md / DOCS.md (BFS with visited set)
		local Map of String to Boolean is seen: [:];
		local Int is di: 0;
		while({ di < discovered:length() }, {
			seen:set(key: discovered:get(index: di), value: true);
			di: di + 1;
		});

		local Int is qi: 0;
		while({ qi < linkQueue:length() }, {
			local String is target: linkQueue:get(index: qi);
			qi: qi + 1;
			if({ !seen:has(key: target) }, {
				seen:set(key: target, value: true);
				if({ fileExists(path: target) && target:sEndsWith(suffix: '.md') }, {
					local DocFileEntry is fe: :indexSingleFile(filePath: target, forceKind: 'md');
					discovered:add(item: target);
					local String is baseDir: dirname(path: target);
					local Int is li: 0;
					while({ li < fe:links:length() }, {
						local String is nextTarget: normalize(path: join(a: baseDir, b: fe:links:get(index: li)));
						if({ isDir(path: nextTarget) }, {
							nextTarget: join(a: nextTarget, b: 'README.md');
						});
						if({ nextTarget:sEndsWith(suffix: '.md') && !seen:has(key: nextTarget) && fileExists(path: nextTarget) }, {
							linkQueue:add(item: nextTarget);
						});
						li: li + 1;
					});
				});
			});
		});

		# Prune files that no longer exist on disk
		local Array of String is existingKeys: :filesByPath:keys();
		local Int is ei: 0;
		while({ ei < existingKeys:length() }, {
			local String is k: existingKeys:get(index: ei);
			if({ !seen:has(key: k) }, {
				:filesByPath:remove(key: k);
			});
			ei: ei + 1;
		});

		:rebuildPackages();
		:saveBinaryIndex();
	}

	Function is startWatcher(Function is onUpdated){
		:stopWatcher();
		if({ :rootDir == '' }, { return; });
		:watcher: FileWatcher(rootPath: :rootDir, debounceMs: 120);
		:watcher:subscribe(handler: local Function(FileWatchEvent is ev){
			local String is p: normalize(path: ev:path);
			local String is bname: basename(path: p);
			local Boolean is relevant: bname:sEndsWith(suffix: '.spec') || bname:sEndsWith(suffix: '.md');
			if({ !relevant }, { return; });

			if({ ev:kind == FileChangeKind:DELETED }, {
				if({ :filesByPath:has(key: p) }, {
					:filesByPath:remove(key: p);
					:rebuildPackages();
					:saveBinaryIndex();
					onUpdated(p);
				});
			}, {
				:indexSingleFile(filePath: p, forceKind: '');
				:rebuildPackages();
				:saveBinaryIndex();
				onUpdated(p);
			});
		});
		:watcherActive: :watcher:start();
	}

	Function is stopWatcher(){
		if({ :watcherActive }, {
			:watcher:stop();
			:watcherActive: false;
		});
	}

	Function is pollWatcher(){
		if({ :watcherActive }, {
			:watcher:pollOnce(timeoutMs: 0);
		});
	}

	Function of Int is packageCount(){
		return :packageOrder:length();
	}

	Function of Int is specFileCount(){
		local Int is count: 0;
		local Array of String is keys: :filesByPath:keys();
		local Int is i: 0;
		while({ i < keys:length() }, {
			local DocFileEntry is fe: :filesByPath:get(key: keys:get(index: i), default: DocFileEntry());
			if({ fe:kind == 'spec' }, { count: count + 1; });
			i: i + 1;
		});
		return count;
	}

	Function of Int is symbolCount(){
		local Int is count: 0;
		local Array of String is keys: :filesByPath:keys();
		local Int is i: 0;
		while({ i < keys:length() }, {
			local DocFileEntry is fe: :filesByPath:get(key: keys:get(index: i), default: DocFileEntry());
			count: count + fe:symbols:length();
			i: i + 1;
		});
		return count;
	}

	local Function of String is mdNodeLabel(String is filePath, String is fallback){
		if({ :filesByPath:has(key: filePath) }, {
			local DocFileEntry is fe: :filesByPath:get(key: filePath, default: DocFileEntry());
			if({ fe:title != '' }, { return fe:title; });
		});
		return fallback;
	}

	## Returns the primary Markdown `#` header title for [filePath], falling back to its file basename.
	Function of String is mdTitleForPath(String is filePath){
		if({ :filesByPath:has(key: filePath) }, {
			local DocFileEntry is fe: :filesByPath:get(key: filePath, default: DocFileEntry());
			if({ fe:title != '' }, { return fe:title; });
		});
		if({ fileExists(path: filePath) }, {
			local String is content: fileRead(path: filePath, default: '');
			if({ content != '' }, {
				local String is h: :parser:extractPrimaryHeader(content: content);
				if({ h != '' }, { return h; });
			});
		});
		return basename(path: filePath);
	}

	local Function of Boolean is matchesQuery(String is haystack, String is lowQuery){
		if({ lowQuery == '' }, { return true; });
		return haystack:toLower():sContains(needle: lowQuery);
	}

	Function of Array of TreeNode is buildTreeNodes(String is filterQuery: ''){
		local String is lowQ: filterQuery:trim():toLower();
		local Boolean is filtering: lowQ != '';
		local Array of TreeNode is roots: Array();

		local BrowserIcons is icons: BrowserIcons:shared;
		local String is docSvg: icons:iconForKind(kind: SearchHitKind:DOC);
		local String is pkgSvg: icons:iconForKind(kind: SearchHitKind:PACKAGE);
		local String is clsSvg: icons:iconForKind(kind: SearchHitKind:CLASS);

		if({ :linkedGuides:length() > 0 }, {
			local Array of TreeNode is guideChildren: Array();
			local Int is gi: 0;
			while({ gi < :linkedGuides:length() }, {
				local String is gp: :linkedGuides:get(index: gi);
				local String is relName: :relativeToRoot(fullPath: gp);
				local String is lbl: :mdNodeLabel(filePath: gp, fallback: relName);
				if({ !filtering || :matchesQuery(haystack: lbl, lowQuery: lowQ) || :matchesQuery(haystack: relName, lowQuery: lowQ) }, {
					guideChildren:add(item: TreeNode(
						id: 'md:' . gp,
						label: lbl,
						iconSvg: docSvg
					));
				});
				gi: gi + 1;
			});
			if({ guideChildren:length() > 0 }, {
				roots:add(item: TreeNode(
					id: 'group:guides',
					label: 'Linked Guides (' . (guideChildren:length() as String) . ')',
					expandable: true,
					expanded: true,
					loaded: true,
					children: guideChildren
				));
			});
		});

		local Array of TreeNode is pkgNodes: Array();
		local Int is pi: 0;
		while({ pi < :packageOrder:length() }, {
			local String is pkgName: :packageOrder:get(index: pi);
			local DocPackage is pkg: :packagesByName:get(key: pkgName, default: DocPackage());
			local Boolean is pkgMatch: filtering && :matchesQuery(haystack: pkgName, lowQuery: lowQ);
			local Array of TreeNode is children: Array();

			if({ pkg:readmePath != '' }, {
				local String is rLbl: :mdNodeLabel(filePath: pkg:readmePath, fallback: 'README.md');
				if({ !filtering || pkgMatch || :matchesQuery(haystack: rLbl, lowQuery: lowQ) }, {
					children:add(item: TreeNode(
						id: 'md:' . pkg:readmePath,
						label: rLbl,
						iconSvg: docSvg
					));
				});
			});
			if({ pkg:docsPath != '' }, {
				local String is dLbl: :mdNodeLabel(filePath: pkg:docsPath, fallback: 'DOCS.md');
				if({ !filtering || pkgMatch || :matchesQuery(haystack: dLbl, lowQuery: lowQ) }, {
					children:add(item: TreeNode(
						id: 'md:' . pkg:docsPath,
						label: dLbl,
						iconSvg: docSvg
					));
				});
			});
			local Int is si: 0;
			while({ si < pkg:specFiles:length() }, {
				local String is sp: pkg:specFiles:get(index: si);
				local String is clsLabel: stem(path: sp);
				local DocFileEntry is fe: :filesByPath:get(key: sp, default: DocFileEntry());
				local Boolean is fileMatch: !filtering || pkgMatch || :matchesQuery(haystack: clsLabel, lowQuery: lowQ) || :matchesQuery(haystack: fe:summary, lowQuery: lowQ);

				local Array of TreeNode is symChildren: Array();
				if({ filtering }, {
					local Int is symI: 0;
					while({ symI < fe:symbols:length() }, {
						local DocSymbol is sym: fe:symbols:get(index: symI);
						if({ :matchesQuery(haystack: sym:name, lowQuery: lowQ) || :matchesQuery(haystack: sym:qualifiedName, lowQuery: lowQ) || :matchesQuery(haystack: sym:docComment, lowQuery: lowQ) }, {
							local SearchHitKind is sk: if({ sym:kind == 'class' }, { SearchHitKind:CLASS }, {
								if({ sym:kind == 'method' }, { SearchHitKind:METHOD }, { SearchHitKind:FIELD })
							});
							symChildren:add(item: TreeNode(
								id: 'spec:' . sp,
								label: sym:name,
								iconSvg: icons:iconForKind(kind: sk)
							));
						});
						symI: symI + 1;
					});
				});

				if({ fileMatch || symChildren:length() > 0 }, {
					children:add(item: TreeNode(
						id: 'spec:' . sp,
						label: clsLabel,
						iconSvg: clsSvg,
						expandable: symChildren:length() > 0,
						expanded: symChildren:length() > 0,
						loaded: true,
						children: symChildren
					));
				});
				si: si + 1;
			});

			if({ !filtering || pkgMatch || children:length() > 0 }, {
				pkgNodes:add(item: TreeNode(
					id: 'pkg:' . pkgName,
					label: pkgName,
					iconSvg: pkgSvg,
					expandable: children:length() > 0,
					expanded: filtering && children:length() > 0,
					loaded: true,
					children: children
				));
			});
			pi: pi + 1;
		});

		if({ pkgNodes:length() > 0 }, {
			roots:add(item: TreeNode(
				id: 'group:packages',
				label: 'Packages (' . (pkgNodes:length() as String) . ')',
				expandable: true,
				expanded: true,
				loaded: true,
				children: pkgNodes
			));
		});

		return roots;
	}

	local Function is scoreMarkdownHits(
		DocFileEntry is fe,
		String is displayLabel,
		Array of String is tokens,
		Array of SearchHit is hits,
		Array of Int is scores
	){
		local Int is docScore: 0;
		local Boolean is allMatched: true;
		local Int is ti: 0;
		while({ ti < tokens:length() }, {
			local String is tok: tokens:get(index: ti);
			local Int is ts: 0;
			ts: ts + :ranker:scoreField(haystack: fe:title, lowToken: tok, baseWeight: 125);
			ts: ts + :ranker:scoreField(haystack: displayLabel, lowToken: tok, baseWeight: 60);
			ts: ts + :ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok);
			if({ ts <= 0 }, { allMatched: false; });
			docScore: docScore + ts;
			ti: ti + 1;
		});
		if({ allMatched && docScore > 0 }, {
			local String is shortSnip: :ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 3, wordsAfter: 4);
			local String is fullSnip: :ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 14, wordsAfter: 24);
			hits:add(item: SearchHit(
				title: displayLabel,
				kind: SearchHitKind:DOC,
				subtitle: 'Documentation · ' . :relativeToRoot(fullPath: fe:path),
				snippet: shortSnip,
				fullSnippet: fullSnip,
				targetId: 'md:' . fe:path
			));
			scores:add(item: docScore);
		});

		# Score individual section headlines inside the Markdown file for direct anchor jumps
		local Int is hi: 0;
		while({ hi < fe:headings:length() }, {
			local String is rawH: fe:headings:get(index: hi);
			local Int is colonIdx: rawH:sFind(needle: ':');
			if({ colonIdx > 0 }, {
				local Int is lvl: rawH:sliceRunes(start: 0, end: colonIdx) as Int;
				local String is hText: rawH:sliceRunes(start: colonIdx + 1, end: rawH:runeCount());
				local Int is hw: :ranker:headingWeight(level: lvl);
				local Int is hScore: 0;
				local Boolean is hAll: true;
				local Int is hti: 0;
				while({ hti < tokens:length() }, {
					local String is tok: tokens:get(index: hti);
					local Int is hs: :ranker:scoreField(haystack: hText, lowToken: tok, baseWeight: hw);
					if({ hs <= 0 }, { hAll: false; });
					hScore: hScore + hs + (:ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok) / 2);
					hti: hti + 1;
				});
				if({ hAll && hScore > 0 }, {
					local String is slug: :ranker:toAnchorSlug(headingText: hText);
					local String is tid: if({ slug != '' }, { 'md:' . fe:path . '#' . slug }, { 'md:' . fe:path });
					local String is hSnip: :ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 3, wordsAfter: 4);
					local String is hFull: :ranker:extractContextSnippet(rawText: fe:searchTextLower, tokens: tokens, wordsBefore: 14, wordsAfter: 24);
					hits:add(item: SearchHit(
						title: hText,
						kind: SearchHitKind:HEADING,
						subtitle: 'Section · ' . displayLabel,
						snippet: hSnip,
						fullSnippet: hFull,
						targetId: tid
					));
					scores:add(item: hScore);
				});
			});
			hi: hi + 1;
		});
	}

	## Searches indexed guides, headlines, packages, classes, and symbols using weighted ranking.
	## Returns sorted [SearchHit] records with kind, context snippet, full snippet, and targetId.
	Function of Array of SearchHit is searchHits(String is query, Int is maxResults: 40){
		local Array of String is tokens: :ranker:tokenizeQuery(query: query);
		if({ tokens:length() == 0 }, { return Array(); });

		local Array of SearchHit is hits: Array();
		local Array of Int is scores: Array();

		local Int is gi: 0;
		while({ gi < :linkedGuides:length() }, {
			local String is gp: :linkedGuides:get(index: gi);
			if({ :filesByPath:has(key: gp) }, {
				local DocFileEntry is gfe: :filesByPath:get(key: gp, default: DocFileEntry());
				local String is rel: :relativeToRoot(fullPath: gp);
				local String is lbl: if({ gfe:title != '' }, { gfe:title }, { rel });
				:scoreMarkdownHits(fe: gfe, displayLabel: lbl, tokens: tokens, hits: hits, scores: scores);
			});
			gi: gi + 1;
		});

		local Int is pi: 0;
		while({ pi < :packageOrder:length() }, {
			local String is pkgName: :packageOrder:get(index: pi);
			local DocPackage is pkg: :packagesByName:get(key: pkgName, default: DocPackage());

			local Int is pkgScore: 0;
			local Boolean is pkgAll: true;
			local Int is pti: 0;
			while({ pti < tokens:length() }, {
				local Int is ps: :ranker:scoreField(haystack: pkgName, lowToken: tokens:get(index: pti), baseWeight: 95);
				if({ ps <= 0 }, { pkgAll: false; });
				pkgScore: pkgScore + ps;
				pti: pti + 1;
			});
			if({ pkgAll && pkgScore > 0 }, {
				local String is pkgDesc: pkgName . ' package (' . (pkg:specFiles:length() as String) . ' classes)';
				hits:add(item: SearchHit(
					title: pkgName,
					kind: SearchHitKind:PACKAGE,
					subtitle: 'Package',
					snippet: pkgDesc,
					fullSnippet: pkgDesc,
					targetId: 'pkg:' . pkgName
				));
				scores:add(item: pkgScore);
			});

			if({ pkg:readmePath != '' && :filesByPath:has(key: pkg:readmePath) }, {
				local DocFileEntry is rfe: :filesByPath:get(key: pkg:readmePath, default: DocFileEntry());
				:scoreMarkdownHits(fe: rfe, displayLabel: pkgName . ' README', tokens: tokens, hits: hits, scores: scores);
			});
			if({ pkg:docsPath != '' && :filesByPath:has(key: pkg:docsPath) }, {
				local DocFileEntry is dfe: :filesByPath:get(key: pkg:docsPath, default: DocFileEntry());
				:scoreMarkdownHits(fe: dfe, displayLabel: pkgName . ' DOCS', tokens: tokens, hits: hits, scores: scores);
			});

			local Int is si: 0;
			while({ si < pkg:specFiles:length() }, {
				local String is sp: pkg:specFiles:get(index: si);
				local String is clsName: stem(path: sp);
				local DocFileEntry is fe: :filesByPath:get(key: sp, default: DocFileEntry());

				local Int is clsScore: 0;
				local Boolean is clsAll: true;
				local Int is cti: 0;
				while({ cti < tokens:length() }, {
					local String is tok: tokens:get(index: cti);
					local Int is cs: :ranker:scoreField(haystack: clsName, lowToken: tok, baseWeight: 115);
					cs: cs + :ranker:scoreField(haystack: fe:summary, lowToken: tok, baseWeight: 25);
					cs: cs + :ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok);
					if({ cs <= 0 }, { clsAll: false; });
					clsScore: clsScore + cs;
					cti: cti + 1;
				});
				if({ clsAll && clsScore > 0 }, {
					local String is clsCtxSrc: if({ fe:summary != '' }, { fe:summary }, { fe:searchTextLower });
					hits:add(item: SearchHit(
						title: clsName,
						kind: SearchHitKind:CLASS,
						subtitle: 'Class · ' . pkgName,
						snippet: :ranker:extractContextSnippet(rawText: clsCtxSrc, tokens: tokens, wordsBefore: 3, wordsAfter: 4),
						fullSnippet: :ranker:unwrapParagraphs(raw: clsCtxSrc),
						targetId: 'spec:' . sp
					));
					scores:add(item: clsScore);
				});

				local Int is symI: 0;
				while({ symI < fe:symbols:length() }, {
					local DocSymbol is sym: fe:symbols:get(index: symI);
					if({ sym:kind != 'class' }, {
						local Int is fnWeight: if({ sym:kind == 'method' }, { 105 }, { 70 });
						local Int is symScore: 0;
						local Boolean is symAll: true;
						local Int is sti: 0;
						while({ sti < tokens:length() }, {
							local String is tok: tokens:get(index: sti);
							local Int is ss: :ranker:scoreField(haystack: sym:name, lowToken: tok, baseWeight: fnWeight);
							ss: ss + :ranker:scoreField(haystack: clsName, lowToken: tok, baseWeight: 20);
							ss: ss + :ranker:scoreField(haystack: sym:docComment, lowToken: tok, baseWeight: 20);
							if({ ss <= 0 }, { symAll: false; });
							symScore: symScore + ss + (:ranker:scoreTermFrequency(searchTextLower: fe:searchTextLower, lowToken: tok) / 2);
							sti: sti + 1;
						});
						if({ symAll && symScore > 0 }, {
							local String is anchor: sym:name:toLower();
							local String is symCtxSrc: if({ sym:docComment != '' }, { sym:docComment }, { sym:signature });
							local String is symDocClean: :ranker:unwrapParagraphs(raw: sym:docComment);
							local String is symFull: if({ sym:signature != '' }, {
								if({ symDocClean != '' }, { sym:signature . ' — ' . symDocClean }, { sym:signature })
							}, { symDocClean });
							local SearchHitKind is hitKind: if({ sym:kind == 'method' }, { SearchHitKind:METHOD }, { SearchHitKind:FIELD });
							hits:add(item: SearchHit(
								title: clsName . ':' . sym:name,
								kind: hitKind,
								subtitle: sym:kind . ' · ' . pkgName,
								snippet: :ranker:extractContextSnippet(rawText: symCtxSrc, tokens: tokens, wordsBefore: 3, wordsAfter: 4),
								fullSnippet: symFull:trim(),
								targetId: 'spec:' . sp . '#' . anchor
							));
							scores:add(item: symScore);
						});
					});
					symI: symI + 1;
				});
				si: si + 1;
			});
			pi: pi + 1;
		});

		return :ranker:sortHits(hits: hits, scores: scores, maxResults: maxResults);
	}

	## Legacy string-pair wrapper over [searchHits], returning alternating `[label, targetId, ...]`.
	Function of Array of String is search(String is query, Int is maxResults: 40){
		local Array of SearchHit is ranked: :searchHits(query: query, maxResults: maxResults);
		local Array of String is out: Array();
		local Int is i: 0;
		while({ i < ranked:length() }, {
			local SearchHit is h: ranked:get(index: i);
			out:add(item: h:title);
			out:add(item: h:targetId);
			i: i + 1;
		});
		return out;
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

	local Function of String is resolveSpecDocCrossRefs(String is docText, Array of String is paramNames, String is sigTag){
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
				if({ sigTag != '' && :hasParamName(paramNames: paramNames, name: token) }, {
					out: out . docText:sliceRunes(start: pos, end: lb) . '[' . token . '](#@arg:' . sigTag . ':' . token . ')';
					pos: rb + 1;
				}, {
					if({ :specPathBySymbol:has(key: token) }, {
						local String is targetPath: :specPathBySymbol:getString(key: token, default: '');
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

	Function of String is packageDir(String is pkgName){
		if({ !:packagesByName:has(key: pkgName) }, { return ''; });
		return :packagesByName:get(key: pkgName, default: DocPackage()):dirPath;
	}

	Function of String is renderPackageMarkdown(String is pkgName){
		local String is lf: String:fromCodePoint(code: 10);
		if({ !:packagesByName:has(key: pkgName) }, {
			return '# Package Not Found' . lf . lf . '`' . pkgName . '`';
		});
		local DocPackage is pkg: :packagesByName:get(key: pkgName, default: DocPackage());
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
				local DocFileEntry is fe: :filesByPath:get(key: sp, default: DocFileEntry());
				local String is title: stem(path: sp);
				local String is relTarget: basename(path: sp);
				local String is desc: if({ fe:summary != '' }, { ' — ' . fe:summary }, { '' });
				out: out . lf . '- [' . title . '](' . relTarget . ')' . desc;
				si: si + 1;
			});
		});
		return out;
	}

	Function of String is renderSpecFileMarkdown(String is filePath){
		local String is lf: String:fromCodePoint(code: 10);
		if({ !:filesByPath:has(key: filePath) }, {
			:indexSingleFile(filePath: filePath, forceKind: 'spec');
		});
		local DocFileEntry is fe: :filesByPath:get(key: filePath, default: DocFileEntry());
		local String is title: stem(path: filePath);
		local String is out: '<!-- @icon class -->' . lf . '# `' . title . '`';
		if({ fe:packageName != '' }, {
			out: out . lf . lf . '> Package: `' . fe:packageName . '` · Source: `' . :relativeToRoot(fullPath: filePath) . '`';
		});
		if({ fe:summary != '' }, {
			out: out . lf . lf . :resolveSpecDocCrossRefs(docText: fe:summary, paramNames: Array(), sigTag: '');
		});

		local Map of String to String is bef: [:];
		local Map of String to String is aft: [:];
		if({ fe:packageName != '' && :packagesByName:has(key: fe:packageName) }, {
			local DocPackage is pkg: :packagesByName:get(key: fe:packageName, default: DocPackage());
			if({ pkg:docsPath != '' && :filesByPath:has(key: pkg:docsPath) }, {
				local DocFileEntry is docsFe: :filesByPath:get(key: pkg:docsPath, default: DocFileEntry());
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

			local String is beforeText: :lookupAnchor(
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
				out: out . lf . lf . :resolveSpecDocCrossRefs(docText: sym:docComment, paramNames: sym:paramNames, sigTag: sigTag);
			});

			local String is afterText: :lookupAnchor(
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
