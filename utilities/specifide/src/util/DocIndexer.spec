#! Package specifide:util
#! Project documentation indexer, tree builder, searcher, and Markdown synthesizer.

## Pure utility scanning Markdown guides and `.spec` files without UI dependencies.
Class is DocIndexer{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'sys', [FileInfo, as Dir(), as File(), as Path(), as Uri()]],
		['base', 'wardrobe', TreeNode],
		['specifide', 'model', [DocFileRecord, DocItemKind, DocSearchHit, DocSymbolEntry]],
		['specifide', 'util', [DocIndexCache, DocSearchRanker, IdeConstants]]
	];

	String is rootDir: '';
	Array of DocFileRecord is records: Array();
	Map of DocFileRecord is byPath: Map();
	Map of Array of DocFileRecord is byPackage: Map();
	Array of String is packageNames: Array();
	local DocIndexCache is cacheCodec: ();
	local DocSearchRanker is ranker: ();

	local Function of Boolean is isIgnoredDir(String is name){
		if { name == '' || name:startsWith(prefix: '.') } then { return true; }
		return name == 'bin' || name == 'build' || name == 'bootstrap' || name == 'obj' || name == 'node_modules';
	}

	local Function of String is relativePath(String is root, String is full){
		local String is prefix: "{{root}}/";
		if { root != '' && full:startsWith(prefix: prefix) } then {
			return full:substring(start: prefix:length(), end: full:length());
		}
		return full;
	}

	local Function of String is parseMarkdownTitle(String is content, String is fallback){
		local Array of String is lines: content:split(delimiter: "\n");
		times lines:length() { (Int is i)
			local String is t: lines:get(index: i):trim();
			if { t:startsWith(prefix: '# ') } then {
				return t:substring(start: 2, end: t:length()):trim();
			}
		}
		return fallback;
	}

	local Function of String is extractDeclName(String is line){
		local Int is isIdx: line:indexOf(search: ' is ');
		if { isIdx < 0 } then { return ''; }
		local String is rest: line:substring(start: isIdx + 4, end: line:length()):trim();
		local Int is endIdx: rest:indexOf(search: '{');
		if { endIdx < 0 } then { endIdx: rest:indexOf(search: '('); }
		if { endIdx < 0 } then { endIdx: rest:indexOf(search: ' '); }
		if { endIdx < 0 } then { return rest; }
		return rest:substring(start: 0, end: endIdx):trim();
	}

	local Function of DocFileRecord is indexSpecFile(String is root, String is fullPath, String is content){
		local String is rel: relativePath(root: root, full: fullPath);
		local DocFileRecord is rec: (
			path: fullPath,
			relPath: rel,
			title: basename(path: fullPath),
			isMarkdown: false,
			rawContent: content,
			searchLower: content:toLower()
		);
		local Array of String is lines: content:split(delimiter: "\n");
		local String is pendingDoc: '';
		local String is headerBuf: '';
		local String is pkg: '';
		times lines:length() { (Int is i)
			local String is raw: lines:get(index: i);
			local String is t: raw:trim();
			if { t:startsWith(prefix: '#! Package ') } then {
				pkg: t:substring(start: 11, end: t:length()):trim();
			} else if { t:startsWith(prefix: '#!') } then {
				local String is h: t:substring(start: 2, end: t:length()):trim();
				if { h != '' } then {
					headerBuf: if({ headerBuf == '' }, { h }, { "{{headerBuf}} {{h}}" });
				}
			} else if { t:startsWith(prefix: '##') } then {
				local String is d: t:substring(start: 2, end: t:length()):trim();
				pendingDoc: if({ pendingDoc == '' }, { d }, { "{{pendingDoc}} {{d}}" });
			} else if { t:startsWith(prefix: 'Class ') || t:startsWith(prefix: 'Interface ') || t:startsWith(prefix: 'Enum ') } then {
				local String is clsName: extractDeclName(line: t);
				if { clsName != '' } then {
					rec:symbols:add(item: DocSymbolEntry(
						kind: DocItemKind:CLASS,
						name: clsName,
						signature: t,
						doc: pendingDoc,
						line: i + 1,
						filePath: fullPath
					));
					rec:title: clsName;
				}
				pendingDoc: '';
			} else if { (t:contains(needle: 'Function ') || t:contains(needle: 'Function(')) && t:contains(needle: ' is ') && !t:startsWith(prefix: 'local ') } then {
				local String is fnName: extractDeclName(line: t);
				if { fnName != '' } then {
					rec:symbols:add(item: DocSymbolEntry(
						kind: DocItemKind:METHOD,
						name: fnName,
						signature: t,
						doc: pendingDoc,
						line: i + 1,
						filePath: fullPath
					));
				}
				pendingDoc: '';
			} else if { t != '' && !t:startsWith(prefix: '#') } then {
				pendingDoc: '';
			}
		}
		rec:packageName: if({ pkg != '' }, { pkg }, { dirname(path: rel):sReplaceAll(search: '/', replacement: ':') });
		rec:headerDoc: headerBuf;
		return rec;
	}

	## Extracts declaration symbols from a `.spec` source string without indexing a directory.
	Function of Array of DocSymbolEntry is extractSpecSymbols(String is fullPath, String is content){
		return indexSpecFile(root: '', fullPath: fullPath, content: content):symbols;
	}

	## Extracts the `#!` header summary comment from a `.spec` source string.
	Function of String is extractSpecHeaderDoc(String is content){
		return indexSpecFile(root: '', fullPath: '', content: content):headerDoc;
	}

	local Function is registerPackageRecord(DocFileRecord is sRec){
		local String is pk: if({ sRec:packageName != '' }, { sRec:packageName }, { 'root' });
		if { !byPackage:has(key: pk) } then {
			byPackage:set(key: pk, value: Array());
			packageNames:add(item: pk);
		}
		byPackage:get(key: pk, default: Array()):add(item: sRec);
	}

	local Function of Boolean is indexSingleEntry(
		String is dirPath,
		String is full,
		String is name,
		Map of DocFileRecord is cachedMap
	){
		local FileInfo is info: Dir:fileInfo(path: full);
		if { cachedMap:has(key: full) } then {
			local DocFileRecord is prev: cachedMap:get(key: full, default: DocFileRecord());
			if { prev:modifiedNs == info:modifiedNs && prev:size == info:size } then {
				records:add(item: prev);
				byPath:set(key: full, value: prev);
				if { !prev:isMarkdown } then { registerPackageRecord(sRec: prev); }
				return false;
			}
		}
		if { name:endsWith(suffix: '.md') } then {
			local String is md: File:fileReadResult(path: full):unwrapOr(default: '');
			local String is rel: relativePath(root: dirPath, full: full);
			local DocFileRecord is mRec: (
				path: full,
				relPath: rel,
				title: parseMarkdownTitle(content: md, fallback: name),
				isMarkdown: true,
				modifiedNs: info:modifiedNs,
				size: info:size,
				rawContent: md,
				searchLower: md:toLower()
			);
			records:add(item: mRec);
			byPath:set(key: full, value: mRec);
			return true;
		}
		local String is src: File:fileReadResult(path: full):unwrapOr(default: '');
		local DocFileRecord is sRec: indexSpecFile(root: dirPath, fullPath: full, content: src);
		sRec:modifiedNs: info:modifiedNs;
		sRec:size: info:size;
		records:add(item: sRec);
		byPath:set(key: full, value: sRec);
		registerPackageRecord(sRec: sRec);
		return true;
	}

	local Function of String is resolveCachePath(String is dirPath){
		local String is norm: Uri:cleanPath(rawPath: dirPath);
		local Int is h: 2166136261;
		times norm:length() { (Int is i)
			h: ((h ^ norm:byteAt(index: i)) * 16777619) & 4294967295;
		}
		local String is dir: "{{Uri:appConfigDir(appName: IdeConstants:CONFIG_APP_NAME)}}/docs";
		Dir:makeDirAll(path: dir);
		return "{{dir}}/{{h}}{{DocIndexCache:INDEX_FILENAME}}";
	}

	## Scans [dirPath] iteratively, reusing unchanged entries from the app config dir index cache when valid.
	Function is indexDirectory(String is dirPath){
		rootDir: dirPath;
		records: Array();
		byPath: Map();
		byPackage: Map();
		packageNames: Array();
		if { dirPath == '' || !Dir:isDir(path: dirPath) } then { return; }

		local String is cachePath: resolveCachePath(dirPath: dirPath);
		local Map of DocFileRecord is cachedMap: Map();
		cacheCodec:load(path: cachePath, outByPath: cachedMap);
		local Boolean is cacheDirty: false;

		local [String] is stack: [dirPath];
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			local Array of String is names: Dir:dirList(path: cur);
			times names:length() { (Int is i)
				local String is name: names:get(index: i);
				if { name != '' && name != '.' && name != '..' } then {
					local String is full: "{{cur}}/{{name}}";
					if { Dir:isDir(path: full) } then {
						if { !isIgnoredDir(name: name) } then { stack:push(item: full); }
					} else if { name:endsWith(suffix: '.md') || name:endsWith(suffix: '.spec') } then {
						if { indexSingleEntry(dirPath: dirPath, full: full, name: name, cachedMap: cachedMap) } then {
							cacheDirty: true;
						}
					}
				}
			}
		}
		if { cacheDirty || records:length() != cachedMap:length() } then {
			cacheCodec:save(path: cachePath, records: records);
		}
	}

	## Builds the hierarchical [TreeNode] roots (`Guides` and `Packages -> Types -> Methods`).
	Function of Array of TreeNode is buildTreeRoots(){
		local Array of TreeNode is roots: Array();
		local Array of TreeNode is guideKids: Array();
		times records:length() { (Int is i)
			local DocFileRecord is r: records:get(index: i);
			if { r:isMarkdown } then {
				guideKids:add(item: TreeNode(id: "md:{{r:path}}", label: r:title));
			}
		}
		if { guideKids:length() > 0 } then {
			roots:add(item: TreeNode(
				id: 'group:guides',
				label: "Guides ({{guideKids:length()}})",
				expandable: true,
				expanded: true,
				loaded: true,
				children: guideKids
			));
		}

		local Array of TreeNode is pkgKids: Array();
		times packageNames:length() { (Int is pi)
			local String is pk: packageNames:get(index: pi);
			local Array of DocFileRecord is files: byPackage:get(key: pk, default: Array());
			local Array of TreeNode is fileKids: Array();
			times files:length() { (Int is fi)
				local DocFileRecord is fr: files:get(index: fi);
				local Array of TreeNode is symKids: Array();
				times fr:symbols:length() { (Int is si)
					local DocSymbolEntry is sym: fr:symbols:get(index: si);
					if { sym:kind == DocItemKind:METHOD } then {
						symKids:add(item: TreeNode(
							id: "spec:{{fr:path}}",
							label: sym:name
						));
					}
				}
				fileKids:add(item: TreeNode(
					id: "spec:{{fr:path}}",
					label: fr:title,
					expandable: symKids:length() > 0,
					expanded: false,
					loaded: true,
					children: symKids
				));
			}
			pkgKids:add(item: TreeNode(
				id: "pkg:{{pk}}",
				label: pk,
				expandable: fileKids:length() > 0,
				expanded: false,
				loaded: true,
				children: fileKids
			));
		}
		if { pkgKids:length() > 0 } then {
			roots:add(item: TreeNode(
				id: 'group:packages',
				label: "Packages ({{pkgKids:length()}})",
				expandable: true,
				expanded: true,
				loaded: true,
				children: pkgKids
			));
		}
		return roots;
	}

	local Function is collectRankedRecordHits(
		DocFileRecord is r,
		Array of String is tokens,
		Array of DocSearchHit is hits,
		Array of Int is scores
	){
		if { r:isMarkdown } then {
			local Int is score: 0;
			times tokens:length() { (Int is ti)
				local String is tok: tokens:get(index: ti);
				score: score + ranker:scoreField(haystack: r:title, token: tok, weight: 120);
				score: score + ranker:scoreField(haystack: r:relPath, token: tok, weight: 40);
				score: score + ranker:scoreBodyFrequency(bodyLower: r:searchLower, token: tok);
			}
			if { score > 0 } then {
				hits:add(item: DocSearchHit(kindLabel: 'Guide', title: r:title, subtitle: r:relPath, targetId: "md:{{r:path}}"));
				scores:add(item: score);
			}
			return;
		}
		local Int is typeScore: 0;
		times tokens:length() { (Int is ti)
			local String is tok: tokens:get(index: ti);
			typeScore: typeScore + ranker:scoreField(haystack: r:title, token: tok, weight: 130);
			typeScore: typeScore + ranker:scoreField(haystack: r:relPath, token: tok, weight: 35);
			typeScore: typeScore + ranker:scoreField(haystack: r:headerDoc, token: tok, weight: 25);
		}
		if { typeScore > 0 } then {
			hits:add(item: DocSearchHit(kindLabel: 'Type', title: r:title, subtitle: r:packageName, targetId: "spec:{{r:path}}"));
			scores:add(item: typeScore);
		}
		times r:symbols:length() { (Int is si)
			local DocSymbolEntry is sym: r:symbols:get(index: si);
			if { sym:kind == DocItemKind:METHOD } then {
				local Int is mScore: 0;
				times tokens:length() { (Int is ti)
					local String is tok: tokens:get(index: ti);
					mScore: mScore + ranker:scoreField(haystack: sym:name, token: tok, weight: 100);
					mScore: mScore + ranker:scoreField(haystack: sym:doc, token: tok, weight: 25);
				}
				if { mScore > 0 } then {
					hits:add(item: DocSearchHit(kindLabel: 'Method', title: "{{r:title}}:{{sym:name}}", subtitle: r:packageName, targetId: "spec:{{r:path}}"));
					scores:add(item: mScore);
				}
			}
		}
	}

	## Searches indexed guides, packages, types, and methods matching [query], ranked by relevance.
	Function of Array of DocSearchHit is search(String is query){
		local Array of DocSearchHit is hits: Array();
		local Array of Int is scores: Array();
		local Array of String is tokens: ranker:tokenize(query: query);
		if { tokens:length() == 0 } then { return hits; }
		times packageNames:length() { (Int is pi)
			local String is pk: packageNames:get(index: pi);
			local Int is pScore: 0;
			times tokens:length() { (Int is ti)
				pScore: pScore + ranker:scoreField(haystack: pk, token: tokens:get(index: ti), weight: 90);
			}
			if { pScore > 0 } then {
				hits:add(item: DocSearchHit(kindLabel: 'Package', title: pk, subtitle: 'Package index', targetId: "pkg:{{pk}}"));
				scores:add(item: pScore);
			}
		}
		times records:length() { (Int is ri)
			collectRankedRecordHits(r: records:get(index: ri), tokens: tokens, hits: hits, scores: scores);
		}
		return ranker:sortAndTrim(hits: hits, scores: scores, maxHits: 80);
	}

	## Renders a Markdown page for [targetId] (`md:<path>`, `pkg:<name>`, `spec:<path>`).
	Function of String is renderTarget(String is targetId){
		if { targetId:startsWith(prefix: 'md:') } then {
			local String is mp: targetId:substring(start: 3, end: targetId:length());
			if { byPath:has(key: mp) } then {
				local DocFileRecord is mRec: byPath:get(key: mp, default: DocFileRecord());
				if { mRec:rawContent != '' } then { return mRec:rawContent; }
				return File:fileReadResult(path: mp):unwrapOr(default: "# Document Not Found\n\n`{{mp}}`");
			}
			return "# Document Not Found\n\n`{{mp}}`";
		}
		if { targetId:startsWith(prefix: 'pkg:') } then {
			local String is pk: targetId:substring(start: 4, end: targetId:length());
			local Array of DocFileRecord is files: byPackage:get(key: pk, default: Array());
			local Array of String is parts: Array(["# Package `{{pk}}`\n\n{{files:length()}} file(s) indexed.\n"]);
			times files:length() { (Int is i)
				local DocFileRecord is fr: files:get(index: i);
				local String is summary: if({ fr:headerDoc != '' }, { " — {{fr:headerDoc}}" }, { '' });
				parts:add(item: "- [{{fr:title}}](spec:{{fr:path}}){{summary}}");
			}
			return parts:join(separator: "\n");
		}
		if { targetId:startsWith(prefix: 'spec:') } then {
			local String is sp: targetId:substring(start: 5, end: targetId:length());
			if { !byPath:has(key: sp) } then { return "# Source Not Found\n\n`{{sp}}`"; }
			local DocFileRecord is r: byPath:get(key: sp, default: DocFileRecord());
			local Array of String is parts: Array(["# {{r:title}}\n\n**Package**: `{{r:packageName}}`  \n**File**: `{{r:relPath}}`\n"]);
			if { r:headerDoc != '' } then {
				parts:add(item: "{{r:headerDoc}}\n");
			}
			if { r:symbols:length() > 0 } then {
				parts:add(item: "## Declarations\n");
				times r:symbols:length() { (Int is si)
					local DocSymbolEntry is sym: r:symbols:get(index: si);
					parts:add(item: "### `{{sym:name}}`\n\n```spec\n{{sym:signature}}\n```\n");
					if { sym:doc != '' } then {
						parts:add(item: "{{sym:doc}}\n");
					}
				}
			}
			return parts:join(separator: "\n");
		}
		return "# Documentation Browser\n\nSelect a guide, package, or type from the **Docs** panel to view its documentation.";
	}

	## Returns a concise display title for [targetId].
	Function of String is titleForTarget(String is targetId){
		if { targetId:startsWith(prefix: 'md:') } then {
			local String is mp: targetId:substring(start: 3, end: targetId:length());
			if { byPath:has(key: mp) } then { return byPath:get(key: mp, default: DocFileRecord()):title; }
			return basename(path: mp);
		}
		if { targetId:startsWith(prefix: 'pkg:') } then {
			return targetId:substring(start: 4, end: targetId:length());
		}
		if { targetId:startsWith(prefix: 'spec:') } then {
			local String is sp: targetId:substring(start: 5, end: targetId:length());
			if { byPath:has(key: sp) } then { return byPath:get(key: sp, default: DocFileRecord()):title; }
			return basename(path: sp);
		}
		return 'Docs';
	}

	## Returns `true` if [targetId] exists in the index.
	Function of Boolean is canResolve(String is targetId){
		if { targetId:startsWith(prefix: 'md:') } then {
			return byPath:has(key: targetId:substring(start: 3, end: targetId:length()));
		}
		if { targetId:startsWith(prefix: 'pkg:') } then {
			return byPackage:has(key: targetId:substring(start: 4, end: targetId:length()));
		}
		if { targetId:startsWith(prefix: 'spec:') } then {
			return byPath:has(key: targetId:substring(start: 5, end: targetId:length()));
		}
		return false;
	}

	## Returns the total number of indexed files.
	Function of Int is fileCount(){ return records:length(); }

	## Returns the total number of indexed packages.
	Function of Int is packageCount(){ return packageNames:length(); }
}
