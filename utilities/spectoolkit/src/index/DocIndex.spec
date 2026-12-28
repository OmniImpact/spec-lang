#! Package spectoolkit:index
#! Project documentation indexer, binary cache (BinaryWriter/BinaryReader),
#! live FileWatcher monitor, and TreeNode/Markdown synthesizer.

Class is DocIndex{
	replace [String] is namespace: ['spectoolkit', 'index'];

	merge [[String]] is using: [
		['base', 'sys', [as File(), as Path(), as Dir(), FileInfo, FileWatcher, FileWatchEvent, FileChangeKind]],
		['base', 'struct', [Array, Map]],
		['base', 'wardrobe', TreeNode],
		['spectoolkit', 'model', [DocFileEntry, DocPackage, SearchHit]],
		['spectoolkit', 'index', [DocIndexCache, DocMarkdownRenderer, DocParser, DocSearcher, DocTreeBuilder]]
	];

	held Int is INDEX_VERSION: DocIndexCache:INDEX_VERSION;
	held String is INDEX_MAGIC: DocIndexCache:INDEX_MAGIC;
	held String is INDEX_FILENAME: DocIndexCache:INDEX_FILENAME;

	String is rootDir: '';
	Map of DocFileEntry is filesByPath: Map();
	Map of DocPackage is packagesByName: Map();
	Map of String is specPathBySymbol: Map();
	Array of String is packageOrder: Array();
	Array of String is linkedGuides: Array();
	FileWatcher is watcher: ();
	Boolean is watcherActive: false;
	local DocParser is parser: ();
	local DocSearcher is searcher: ();
	local DocIndexCache is cache: ();
	local DocTreeBuilder is treeBuilder: ();
	local DocMarkdownRenderer is renderer: ();

	local Function of Boolean is isIgnoredDirName(String is name){
		if { name == '' || name:sStartsWith(prefix: '.') } then { return true; }
		if { name == 'bin' || name == 'build' || name == 'bootstrap' || name == 'obj' || name == 'node_modules' } then { return true; }
		return false;
	}

	local Function of String is cachePath(){
		if { rootDir == '' } then { return ''; }
		return join(a: rootDir, b: DocIndex:INDEX_FILENAME);
	}

	local Function of String is relativeToRoot(String is fullPath){
		if { rootDir == '' } then { return fullPath; }
		local String is prefix: "{{rootDir}}/";
		if { fullPath:sStartsWith(prefix: prefix) } then {
			return fullPath:sliceRunes(start: prefix:runeCount(), end: fullPath:runeCount());
		}
		return fullPath;
	}

	local Function of String is inferPackageName(String is dirPath){
		local String is rel: relativeToRoot(fullPath: dirPath);
		if { rel == rootDir || rel == '' || rel == '.' } then {
			return basename(path: rootDir);
		}
		return rel:sReplaceAll(search: '/', replacement: ':');
	}

	Function is saveBinaryIndex(){
		cache:save(path: cachePath(), filesByPath: filesByPath);
	}

	Function of Boolean is loadBinaryIndex(){
		cache:load(path: cachePath(), filesByPath: filesByPath)
	}

	local Function of Boolean is isSpecUnitTestContent(String is content){
		local Boolean is found: false;
		content:split(delimiter: "\n"):each(action: local Function(String is rawLine){
			if { found } then { return; }
			local String is t: rawLine:trim();
			if { t:startsWith(prefix: 'Class of SpecUnitTest') } then {
				found: true;
			}
		});
		return found;
	}

	local Function of DocFileEntry is indexSingleFile(String is filePath, String is forceKind){
		local FileInfo is info: fileInfo(path: filePath);
		if { !info:exists || info:isDir } then {
			return DocFileEntry();
		}

		if { filesByPath:has(key: filePath) } then {
			local DocFileEntry is cached: filesByPath:get(key: filePath, default: DocFileEntry());
			if { cached:path == filePath && cached:modifiedNs == info:modifiedNs && cached:size == info:size } then {
				return cached;
			}
		}

		local String is content: fileReadResult(path: filePath):unwrapOr(default: '');
		local String is bname: basename(path: filePath);
		local String is kind: forceKind;
		if { kind == '' } then {
			if { bname:sEndsWith(suffix: '.spec') } then {
				kind: 'spec';
			} else {
				if { bname == 'README.md' } then {
					kind: 'readme';
				} else {
					if { bname == 'DOCS.md' } then {
						kind: 'docs';
					} else {
						kind: 'md';
					}
				}
			}
		}

		if { kind == 'spec' } then {
			if { isSpecUnitTestContent(content: content) } then {
				if { filesByPath:has(key: filePath) } then {
					filesByPath:remove(key: filePath);
				}
				return DocFileEntry();
			}
			local DocFileEntry is fe: parser:parseSpecFile(
				filePath: filePath,
				content: content,
				modifiedNs: info:modifiedNs,
				size: info:size
			);
			if { fe:packageName == '' } then {
				fe:packageName: inferPackageName(dirPath: dirname(path: filePath));
			}
			fe:searchTextLower: content:toLower();
			filesByPath:set(key: filePath, value: fe);
			return fe;
		}

		local Map of String is bef: Map();
		local Map of String is aft: Map();
		if { kind == 'docs' } then {
			parser:parseDocsAnchors(content: content, beforeAnchors: bef, afterAnchors: aft);
		}
		local Array of String is links: if({ kind == 'readme' || kind == 'docs' || kind == 'md' }, {
			parser:extractMarkdownLinks(content: content)
		}, {
			Array()
		});
		local DocFileEntry is mdEntry: (
			path: filePath,
			kind: kind,
			modifiedNs: info:modifiedNs,
			size: info:size,
			packageName: inferPackageName(dirPath: dirname(path: filePath)),
			title: parser:extractPrimaryHeader(content: content),
			searchTextLower: content:toLower(),
			headings: parser:extractHeadings(content: content),
			beforeAnchors: bef,
			afterAnchors: aft,
			links: links
		);
		filesByPath:set(key: filePath, value: mdEntry);
		return mdEntry;
	}

	local Function is enqueueMarkdownLinks(String is filePath, DocFileEntry is fe, Array of String is linkQueue){
		local String is baseDir: dirname(path: filePath);
		local Int is li: 0;
		while { li < fe:links:length() } {
			local String is rel: fe:links:get(index: li);
			local String is target: normalize(path: join(a: baseDir, b: rel));
			if { isDir(path: target) } then {
				target: join(a: target, b: 'README.md');
			}
			if { target:sEndsWith(suffix: '.md') && fileExists(path: target) } then {
				linkQueue:add(item: target);
			}
			li: li + 1;
		}
	}

	local Function is collectFileEntry(String is full, String is name, Array of String is discovered, Array of String is linkQueue){
		if { !name:sEndsWith(suffix: '.spec') && name != 'README.md' && name != 'DOCS.md' } then {
			return;
		}
		local DocFileEntry is fe: indexSingleFile(filePath: full, forceKind: '');
		discovered:add(item: full);
		if { fe:kind == 'readme' || fe:kind == 'docs' } then {
			enqueueMarkdownLinks(filePath: full, fe: fe, linkQueue: linkQueue);
		}
	}

	local Function is collectFilesRecursive(String is dirPath, Array of String is discovered, Array of String is linkQueue){
		local Array of String is entries: dirList(path: dirPath);
		local Int is i: 0;
		while { i < entries:length() } {
			local String is name: entries:get(index: i, default: '');
			if { name != '' && !isIgnoredDirName(name: name) } then {
				local String is full: join(a: dirPath, b: name);
				local FileInfo is info: fileInfo(path: full);
				if { info:exists } then {
					if { info:isDir } then {
						collectFilesRecursive(dirPath: full, discovered: discovered, linkQueue: linkQueue);
					} else {
						collectFileEntry(full: full, name: name, discovered: discovered, linkQueue: linkQueue);
					}
				}
			}
			i: i + 1;
		}
	}

	local Function is rebuildPackages(){
		packagesByName:clear();
		specPathBySymbol:clear();
		packageOrder:clear();
		linkedGuides:clear();

		# Map each directory to the package name declared by its .spec files
		# so sibling README.md / DOCS.md attach to the same package even when
		# rootDir sits above the package root (e.g. opening spec/ above spec/lib/base/sys).
		local Map of String is dirToPkgName: Map();
		local Array of String is keys: filesByPath:keys();
		local Int is di: 0;
		while { di < keys:length() } {
			local String is fPath: keys:get(index: di);
			local DocFileEntry is fe: filesByPath:get(key: fPath, default: DocFileEntry());
			if { fe:kind == 'spec' && fe:packageName != '' } then {
				local String is d: dirname(path: fPath);
				if { !dirToPkgName:has(key: d) } then {
					dirToPkgName:set(key: d, value: fe:packageName);
				}
			}
			di: di + 1;
		}

		local Int is i: 0;
		while { i < keys:length() } {
			local String is fPath: keys:get(index: i);
			local DocFileEntry is fe: filesByPath:get(key: fPath, default: DocFileEntry());
			if { fe:kind == 'md' } then {
				linkedGuides:add(item: fPath);
			} else {
				local String is fDir: dirname(path: fPath);
				local String is pkgName: if({ fe:kind != 'spec' && dirToPkgName:has(key: fDir) }, {
					dirToPkgName:get(key: fDir, default: '')
				}, {
					if({ fe:packageName != '' }, { fe:packageName }, { inferPackageName(dirPath: fDir) })
				});
				if { !packagesByName:has(key: pkgName) } then {
					packagesByName:set(key: pkgName, value: DocPackage(
						name: pkgName,
						dirPath: fDir
					));
					packageOrder:add(item: pkgName);
				}
				local DocPackage is pkg: packagesByName:get(key: pkgName, default: DocPackage());
				if { fe:kind == 'readme' } then { pkg:readmePath: fPath; }
				if { fe:kind == 'docs' } then { pkg:docsPath: fPath; }
				if { fe:kind == 'spec' } then {
					pkg:specFiles:add(item: fPath);
					local String is clsName: stem(path: fPath);
					if { !specPathBySymbol:has(key: clsName) } then {
						specPathBySymbol:set(key: clsName, value: fPath);
					}
					if { pkgName != '' } then {
						specPathBySymbol:set(key: "{{pkgName}}:{{clsName}}", value: fPath);
					}
				}
			}
			i: i + 1;
		}
	}

	Function is indexDirectory(String is dir){
		rootDir: normalize(path: dir);
		filesByPath:clear();
		loadBinaryIndex();

		local Array of String is discovered: Array();
		local Array of String is linkQueue: Array();
		collectFilesRecursive(dirPath: rootDir, discovered: discovered, linkQueue: linkQueue);

		# Follow links from README.md / DOCS.md (BFS with visited set)
		local Map of Boolean is seen: Map();
		local Int is di: 0;
		while { di < discovered:length() } {
			seen:set(key: discovered:get(index: di), value: true);
			di: di + 1;
		}

		local Int is qi: 0;
		while { qi < linkQueue:length() } {
			local String is target: linkQueue:get(index: qi);
			qi: qi + 1;
			if { !seen:has(key: target) } then {
				seen:set(key: target, value: true);
				if { fileExists(path: target) && target:sEndsWith(suffix: '.md') } then {
					local DocFileEntry is fe: indexSingleFile(filePath: target, forceKind: 'md');
					discovered:add(item: target);
					local String is baseDir: dirname(path: target);
					local Int is li: 0;
					while { li < fe:links:length() } {
						local String is nextTarget: normalize(path: join(a: baseDir, b: fe:links:get(index: li)));
						if { isDir(path: nextTarget) } then {
							nextTarget: join(a: nextTarget, b: 'README.md');
						}
						if { nextTarget:sEndsWith(suffix: '.md') && !seen:has(key: nextTarget) && fileExists(path: nextTarget) } then {
							linkQueue:add(item: nextTarget);
						}
						li: li + 1;
					}
				}
			}
		}

		# Prune files that no longer exist on disk
		local Array of String is existingKeys: filesByPath:keys();
		local Int is ei: 0;
		while { ei < existingKeys:length() } {
			local String is k: existingKeys:get(index: ei);
			if { !seen:has(key: k) } then {
				filesByPath:remove(key: k);
			}
			ei: ei + 1;
		}

		rebuildPackages();
		saveBinaryIndex();
	}

	Function is startWatcher(Function is onUpdated){
		stopWatcher();
		if { rootDir == '' } then { return; }
		watcher: FileWatcher(rootPath: rootDir, debounceMs: 120);
		watcher:subscribe(handler: local Function(FileWatchEvent is ev){
			local String is p: normalize(path: ev:path);
			local String is bname: basename(path: p);
			local Boolean is relevant: bname:sEndsWith(suffix: '.spec') || bname:sEndsWith(suffix: '.md');
			if { !relevant } then { return; }

			if { ev:kind == FileChangeKind:DELETED } then {
				if { filesByPath:has(key: p) } then {
					filesByPath:remove(key: p);
					rebuildPackages();
					saveBinaryIndex();
					onUpdated(p);
				}
			} else {
				indexSingleFile(filePath: p, forceKind: '');
				rebuildPackages();
				saveBinaryIndex();
				onUpdated(p);
			}
		});
		watcherActive: watcher:start();
	}

	Function is stopWatcher(){
		if { watcherActive } then {
			watcher:stop();
			watcherActive: false;
		}
	}

	Function is pollWatcher(){
		if { watcherActive } then {
			watcher:pollOnce(timeoutMs: 0);
		}
	}

	Function of Int is packageCount(){
		return packageOrder:length();
	}

	Function of Int is specFileCount(){
		local Int is count: 0;
		local Array of String is keys: filesByPath:keys();
		local Int is i: 0;
		while { i < keys:length() } {
			local DocFileEntry is fe: filesByPath:get(key: keys:get(index: i), default: DocFileEntry());
			if { fe:kind == 'spec' } then { count: count + 1; }
			i: i + 1;
		}
		return count;
	}

	Function of Int is symbolCount(){
		local Int is count: 0;
		local Array of String is keys: filesByPath:keys();
		local Int is i: 0;
		while { i < keys:length() } {
			local DocFileEntry is fe: filesByPath:get(key: keys:get(index: i), default: DocFileEntry());
			count: count + fe:symbols:length();
			i: i + 1;
		}
		return count;
	}

	## Returns the primary Markdown `#` header title for [filePath], falling back to its file basename.
	Function of String is mdTitleForPath(String is filePath){
		if { filesByPath:has(key: filePath) } then {
			local DocFileEntry is fe: filesByPath:get(key: filePath, default: DocFileEntry());
			if { fe:title != '' } then { return fe:title; }
		}
		if { fileExists(path: filePath) } then {
			local String is content: fileRead(path: filePath, default: '');
			if { content != '' } then {
				local String is h: parser:extractPrimaryHeader(content: content);
				if { h != '' } then { return h; }
			}
		}
		return basename(path: filePath);
	}

	Function of Array of TreeNode is buildTreeNodes(String is filterQuery: ''){
		treeBuilder:build(
			rootDir: rootDir,
			linkedGuides: linkedGuides,
			packageOrder: packageOrder,
			packagesByName: packagesByName,
			filesByPath: filesByPath,
			filterQuery: filterQuery
		)
	}

	## Searches indexed guides, headlines, packages, classes, and symbols using weighted ranking.
	## Returns sorted [SearchHit] records with kind, context snippet, full snippet, and targetId.
	Function of Array of SearchHit is searchHits(String is query, Int is maxResults: 40){
		searcher:searchHits(
			rootDir: rootDir,
			linkedGuides: linkedGuides,
			packageOrder: packageOrder,
			packagesByName: packagesByName,
			filesByPath: filesByPath,
			query: query,
			maxResults: maxResults
		)
	}

	## Legacy string-pair wrapper over [searchHits], returning alternating `[label, targetId, ...]`.
	Function of Array of String is search(String is query, Int is maxResults: 40){
		local Array of SearchHit is ranked: searchHits(query: query, maxResults: maxResults);
		local Array of String is out: Array();
		local Int is i: 0;
		while { i < ranked:length() } {
			local SearchHit is h: ranked:get(index: i);
			out:add(item: h:title);
			out:add(item: h:targetId);
			i: i + 1;
		}
		return out;
	}

	Function of String is packageDir(String is pkgName){
		if { !packagesByName:has(key: pkgName) } then { return ''; }
		return packagesByName:get(key: pkgName, default: DocPackage()):dirPath;
	}

	Function of String is renderPackageMarkdown(String is pkgName){
		renderer:renderPackage(
			pkgName: pkgName,
			packagesByName: packagesByName,
			filesByPath: filesByPath
		)
	}

	Function of String is renderSpecFileMarkdown(String is filePath){
		if { !filesByPath:has(key: filePath) } then {
			indexSingleFile(filePath: filePath, forceKind: 'spec');
		}
		local DocFileEntry is fe: filesByPath:get(key: filePath, default: DocFileEntry());
		renderer:renderSpecFile(
			rootDir: rootDir,
			filePath: filePath,
			fe: fe,
			packagesByName: packagesByName,
			filesByPath: filesByPath,
			specPathBySymbol: specPathBySymbol
		)
	}
}
