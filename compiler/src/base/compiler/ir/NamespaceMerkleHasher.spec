#! Package base:compiler:ir
#! Computes deterministic, dependency-closed per-namespace Merkle hashes over
#! library source trees on disk.
##
## Unlike per-class AST hashing, namespace Merkle hashes depend solely on the
## `.spec` files on disk (their declared `namespace`, `using` namespace links,
## and content), remaining invariant regardless of which subset of classes
## [Loader] actually loads into memory.

Class is NamespaceMerkleHasher{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [LibCachePolicy, as PackageCacheKey()]],
		['base', 'struct', [Array, Map, as Sort()]],
		['base', 'sys', [as Dir(), as File(), as Process()]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	local Map of Array of String is filesByNs: Map();
	local Map of Map of Boolean is depNsByNs: Map();
	local Map of String is ownHashByNs: Map();
	local Map of String is merkleByNs: Map();
	local Boolean is prepared: false;

	local Function of String is merkleIndexPath(){
		local String is dir: PackageCacheKey:irCacheDir();
		if { dir == '' } then { return ''; }
		return "{{dir}}/merkle_index_v1.tsv";
	}

	local Function is loadMerkleIndex(Map of String is sigByPath, Map of [String] is recsByPath){
		local String is idxPath: merkleIndexPath();
		if { idxPath == '' || !File:fileExists(path: idxPath) } then { return; }
		local String is raw: File:fileRead(path: idxPath, default: '');
		if { raw == '' } then { return; }
		each raw:lines() { (String is ln)
			if { ln != '' } then {
				local Int is t1: ln:indexOf(search: "\t", default: -1);
				if { t1 > 0 } then {
					local String is fp: ln:substring(start: 0, end: t1);
					local String is rest1: ln:substring(start: t1 + 1, end: ln:length());
					local Int is t2: rest1:indexOf(search: "\t", default: -1);
					if { t2 > 0 } then {
						local String is sig: rest1:substring(start: 0, end: t2);
						local String is rec: rest1:substring(start: t2 + 1, end: rest1:length());
						sigByPath:set(key: fp, value: sig);
						if { !recsByPath:has(key: fp) } then { recsByPath:set(key: fp, value: []); }
						recsByPath:get(key: fp, default: []):push(item: rec);
					}
				}
			}
		}
	}

	local Function is saveMerkleIndex([String] is liveFiles, Map of String is sigByPath, Map of [String] is recsByPath){
		local String is idxPath: merkleIndexPath();
		if { idxPath == '' } then { return; }
		Dir:makeDirAll(path: PackageCacheKey:irCacheDir());
		local Map of Boolean is liveSet: Map();
		each liveFiles { (String is lf) liveSet:set(key: lf, value: true); }
		local Array of String is lines: Array();
		local Array of String is fps: sigByPath:keys();
		Sort:sortStrings(values: fps);
		each fps { (String is fp)
			if { liveSet:has(key: fp) } then {
				local String is sig: sigByPath:get(key: fp, default: '');
				local [String] is recs: recsByPath:get(key: fp, default: []);
				each recs { (String is rec)
					lines:add(item: "{{fp}}\t{{sig}}\t{{rec}}");
				}
			}
		}
		local String is tmpPath: "{{idxPath}}.tmp.{{Process:getPid()}}_{{Process:clockMs()}}";
		if { File:fileWrite(path: tmpPath, content: lines:join(separator: "\n") . "\n") } then {
			if { !File:fileRenameResult(src: tmpPath, dst: idxPath):isOk() } then {
				File:fileRemove(path: tmpPath);
			}
		}
	}

	local Function is partitionCachedFiles(
		[String] is allFiles,
		Map of String is sigByPath,
		Map of [String] is recsByPath,
		Map of String is freshSigByPath,
		[String] is dirtyFiles,
		[String] is cachedOutRecs
	){
		each allFiles { (String is fp)
			local String is curSig: Dir:fileStatKey(path: fp);
			if { curSig != '' && sigByPath:get(key: fp, default: '') == curSig && recsByPath:has(key: fp) } then {
				each recsByPath:get(key: fp, default: []) { (String is r)
					cachedOutRecs:push(item: r);
				}
			} else {
				dirtyFiles:push(item: fp);
				if { curSig != '' } then { freshSigByPath:set(key: fp, value: curSig); }
			}
		}
	}

	## Scans all `.spec` files under [roots], groups them by declared `namespace`,
	## records inter-namespace `using` edges, and precomputes per-namespace own hashes.
	##
	## @param roots: Library source root directories (e.g. `stdlib/src`, `--lib-dir`s).
	Function is prepare([String] is roots){
		local [String] is allFiles: resetAndCollectFiles(roots: roots);
		local Map of String is sigByPath: Map();
		local Map of [String] is recsByPath: Map();
		loadMerkleIndex(sigByPath: sigByPath, recsByPath: recsByPath);
		local Map of String is freshSigByPath: Map();
		local [String] is dirtyFiles: [];
		local [String] is allRecs: [];
		partitionCachedFiles(
			allFiles: allFiles, sigByPath: sigByPath, recsByPath: recsByPath,
			freshSigByPath: freshSigByPath, dirtyFiles: dirtyFiles, cachedOutRecs: allRecs
		);
		if { dirtyFiles:length() > 0 } then {
			each dirtyFiles { (String is dfp)
				local [String] is fRecs: [];
				scanSingleFile(fp: dfp, outRecs: fRecs);
				each fRecs { (String is r) allRecs:push(item: r); }
				if { freshSigByPath:has(key: dfp) } then {
					sigByPath:set(key: dfp, value: freshSigByPath:get(key: dfp, default: ''));
					recsByPath:set(key: dfp, value: fRecs);
				}
			}
			saveMerkleIndex(liveFiles: allFiles, sigByPath: sigByPath, recsByPath: recsByPath);
		}
		ingestFileRecords(recs: allRecs);
		finalizeOwnHashes();
	}

	local Function is scanDirtyFilesParallel(
		[String] is dirtyFiles,
		ThreadScope is scope,
		Int is threads,
		Map of String is freshSigByPath,
		Map of String is sigByPath,
		Map of [String] is recsByPath,
		[String] is allRecs
	){
		local Int is nDirty: dirtyFiles:length();
		local >>String<< is fileQ: ();
		each dirtyFiles { (String is fp) fileQ:push(item: fp); }
		local Int is nWorkers: if({ threads < nDirty }, { threads }, { nDirty });
		local Array of Task is tasks: Array();
		local >>[String]<< is resQ: ();
		times nWorkers { (Int is _wi)
			local Task is tk: scope:spawn(task: local Function(){
				local NamespaceMerkleHasher is worker: ();
				local [String] is wTagged: [];
				local Boolean is running: true;
				while { running } {
					local String is fp: '';
					local Boolean is got: fileQ:tryPop(local Function(String is v){ fp: v; });
					if { !got || fp == '' } then {
						running: false;
					} else {
						local [String] is fRecs: [];
						worker:scanSingleFile(fp: fp, outRecs: fRecs);
						each fRecs { (String is r)
							wTagged:push(item: "{{fp}}\t{{r}}");
						}
					}
				}
				resQ:push(item: wTagged);
			});
			tasks:add(item: tk);
		}
		scope:awaitAll(group: tasks);
		local Map of [String] is newRecsByPath: Map();
		times nWorkers { (Int is _ri)
			local [String] is wTagged: [];
			resQ:tryPop(local Function([String] is v){ wTagged: v; });
			each wTagged { (String is tr)
				local Int is tab0: tr:indexOf(search: "\t", default: -1);
				if { tab0 > 0 } then {
					local String is fp: tr:substring(start: 0, end: tab0);
					local String is r: tr:substring(start: tab0 + 1, end: tr:length());
					allRecs:push(item: r);
					if { !newRecsByPath:has(key: fp) } then { newRecsByPath:set(key: fp, value: []); }
					newRecsByPath:get(key: fp, default: []):push(item: r);
				}
			}
		}
		each dirtyFiles { (String is dfp)
			if { freshSigByPath:has(key: dfp) && newRecsByPath:has(key: dfp) } then {
				sigByPath:set(key: dfp, value: freshSigByPath:get(key: dfp, default: ''));
				recsByPath:set(key: dfp, value: newRecsByPath:get(key: dfp, default: []));
			}
		}
	}

	## Parallel variant of [prepare] that reads and hashes `.spec` files across [threads] workers.
	Function is prepareScoped([String] is roots, ThreadScope is scope, Int is threads: 1){
		local [String] is allFiles: resetAndCollectFiles(roots: roots);
		local Map of String is sigByPath: Map();
		local Map of [String] is recsByPath: Map();
		loadMerkleIndex(sigByPath: sigByPath, recsByPath: recsByPath);
		local Map of String is freshSigByPath: Map();
		local [String] is dirtyFiles: [];
		local [String] is allRecs: [];
		partitionCachedFiles(
			allFiles: allFiles, sigByPath: sigByPath, recsByPath: recsByPath,
			freshSigByPath: freshSigByPath, dirtyFiles: dirtyFiles, cachedOutRecs: allRecs
		);
		local Int is nDirty: dirtyFiles:length();
		if { nDirty > 0 } then {
			if { threads > 1 && nDirty >= 16 } then {
				scanDirtyFilesParallel(
					dirtyFiles: dirtyFiles, scope: scope, threads: threads,
					freshSigByPath: freshSigByPath, sigByPath: sigByPath,
					recsByPath: recsByPath, allRecs: allRecs
				);
			} else {
				each dirtyFiles { (String is dfp)
					local [String] is fRecs: [];
					scanSingleFile(fp: dfp, outRecs: fRecs);
					each fRecs { (String is r) allRecs:push(item: r); }
					if { freshSigByPath:has(key: dfp) } then {
						sigByPath:set(key: dfp, value: freshSigByPath:get(key: dfp, default: ''));
						recsByPath:set(key: dfp, value: fRecs);
					}
				}
			}
			saveMerkleIndex(liveFiles: allFiles, sigByPath: sigByPath, recsByPath: recsByPath);
		}
		ingestFileRecords(recs: allRecs);
		finalizeOwnHashes();
	}

	local Function of [String] is resetAndCollectFiles([String] is roots){
		filesByNs: Map();
		depNsByNs: Map();
		ownHashByNs: Map();
		merkleByNs: Map();
		prepared: true;
		local Map of Boolean is seenFiles: Map();
		local [String] is allFiles: [];
		each roots { (String is root)
			if { root != '' && Dir:isDir(path: root) } then {
				collectSpecFilesIterative(rootDir: root, seenFiles: seenFiles, outFiles: allFiles);
			}
		}
		return allFiles;
	}

	local Function is finalizeOwnHashes(){
		each filesByNs:keys() { (String is ns)
			local Array of String is entries: filesByNs:get(key: ns, default: Array());
			Sort:sortStrings(values: entries);
			local String is manifest: entries:join(separator: "\n");
			local String is oh: PackageCacheKey:fileAstCacheKey(
				compilerId: 'ns-own-v1', flagsKey: '', filePath: ns, source: manifest
			);
			ownHashByNs:set(key: ns, value: oh);
		}
	}

	Function is scanSingleFile(String is fp, [String] is outRecs){
		local String is src: File:fileRead(path: fp, default: '');
		local [String] is declNsList: [];
		local [String] is depNsList: [];
		scanNamespacesAndDeps(src: src, outDeclNs: declNsList, outDepNs: depNsList);
		if { declNsList:length() == 0 } then {
			declNsList:push(item: '');
		}
		local String is bn: baseNameOf(path: fp);
		local String is fHash: PackageCacheKey:fileAstCacheKey(
			compilerId: 'ns-file-v1', flagsKey: '', filePath: bn, source: src
		);
		local Array of String is depArr: Array();
		each depNsList { (String is dn) depArr:add(item: dn); }
		local String is depJoined: depArr:join(separator: ',');
		each declNsList { (String is ns)
			outRecs:push(item: "{{ns}}\t{{bn}}={{fHash}}\t{{depJoined}}");
		}
	}

	Function of [String] is scanFileChunk([String] is chunkFiles){
		local [String] is recs: [];
		each chunkFiles { (String is fp)
			scanSingleFile(fp: fp, outRecs: recs);
		}
		return recs;
	}

	local Function is ingestFileRecords([String] is recs){
		each recs { (String is rec)
			local Int is t1: rec:indexOf(search: "\t", default: -1);
			if { t1 >= 0 } then {
				local String is ns: rec:substring(start: 0, end: t1);
				local String is rest: rec:substring(start: t1 + 1, end: rec:length());
				local Int is t2: rest:indexOf(search: "\t", default: -1);
				local String is entry: if({ t2 >= 0 }, { rest:substring(start: 0, end: t2) }, { rest });
				local String is depsRaw: if({ t2 >= 0 }, { rest:substring(start: t2 + 1, end: rest:length()) }, { '' });
				if { !filesByNs:has(key: ns) } then {
					filesByNs:set(key: ns, value: Array());
					depNsByNs:set(key: ns, value: Map());
				}
				filesByNs:get(key: ns, default: Array()):add(item: entry);
				if { depsRaw != '' } then {
					local Map of Boolean is dmap: depNsByNs:get(key: ns, default: Map());
					depsRaw:split(delimiter: ','):each(action: local Function(String is dns){
						if { dns != '' && dns != ns } then {
							dmap:set(key: dns, value: true);
						}
					});
				}
			}
		}
	}

	## Returns true if [prepare] indexed at least one file in namespace [ns].
	Function of Boolean is hasNamespace(String is ns){
		return prepared && ownHashByNs:has(key: ns);
	}

	## Returns the dependency-closed Merkle hash for namespace [ns], covering all
	## `.spec` files in [ns] and every transitively `using`-referenced namespace
	## present in the indexed roots. Returns `''` if [ns] is not indexed.
	Function of String is hashForNamespace(String is ns){
		if { !prepared || !ownHashByNs:has(key: ns) } then { return ''; }
		if { merkleByNs:has(key: ns) } then {
			return merkleByNs:get(key: ns, default: '');
		}
		local Map of Boolean is visited: Map();
		local [String] is queue: [ns];
		visited:set(key: ns, value: true);
		if { ns != 'base:core' && ownHashByNs:has(key: 'base:core') } then {
			visited:set(key: 'base:core', value: true);
			queue:push(item: 'base:core');
		}
		local Array of String is reachable: Array();
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is cur: queue:get(index: qi);
			qi++;
			reachable:add(item: cur);
			if { depNsByNs:has(key: cur) } then {
				local Map of Boolean is dmap: depNsByNs:get(key: cur, default: Map());
				each dmap:keys() { (String is dep)
					if { ownHashByNs:has(key: dep) && !visited:has(key: dep) } then {
						visited:set(key: dep, value: true);
						queue:push(item: dep);
					}
				}
			}
		}
		Sort:sortStrings(values: reachable);
		local Array of String is parts: Array();
		each reachable { (String is rns)
			parts:add(item: "{{rns}}={{ownHashByNs:get(key: rns, default: '')}}");
		}
		local String is mh: PackageCacheKey:fileAstCacheKey(
			compilerId: 'ns-merkle-v1', flagsKey: '', filePath: ns, source: parts:join(separator: "\n")
		);
		merkleByNs:set(key: ns, value: mh);
		return mh;
	}

	local Function of String is baseNameOf(String is path){
		local Int is lastSep: -1;
		times path:length() { (Int is i)
			local Int is b: path:byteAt(index: i);
			if { b == 47 || b == 92 } then { lastSep: i; }
		}
		if { lastSep < 0 } then { return path; }
		return path:substring(start: lastSep + 1, end: path:length());
	}

	local Function is collectSpecFilesIterative(String is rootDir, Map of Boolean is seenFiles, [String] is outFiles){
		local [String] is dirQueue: [rootDir];
		local Map of Boolean is seenDirs: Map();
		seenDirs:set(key: LibCachePolicy:normPath(rawPath: rootDir), value: true);
		local Int is di: 0;
		while { di < dirQueue:length() } {
			local String is curDir: dirQueue:get(index: di);
			di++;
			local Array of String is entries: Dir:dirList(path: curDir);
			each entries { (String is name)
				if { name != '' && !name:startsWith(prefix: '.') && name != 'tests' } then {
					local String is full: "{{curDir}}/{{name}}";
					local String is normFull: LibCachePolicy:normPath(rawPath: full);
					if { Dir:isDir(path: full) } then {
						if { !seenDirs:has(key: normFull) } then {
							seenDirs:set(key: normFull, value: true);
							dirQueue:push(item: full);
						}
					} else if { name:endsWith(suffix: '.spec') && !seenFiles:has(key: normFull) } then {
						seenFiles:set(key: normFull, value: true);
						outFiles:push(item: full);
					}
				}
			}
		}
	}

	local Function is scanNamespacesAndDeps(String is src, [String] is outDeclNs, [String] is outDepNs){
		local Int is n: src:length();
		local Int is i: 0;
		local Map of Boolean is seenDecl: Map();
		local Map of Boolean is seenDep: Map();
		while { i < n } {
			local Int is b: src:byteAt(index: i);
			if { b == 35 } then {
				i: skipLineComment(src: src, pos: i, n: n);
			} else if { b == 39 || b == 34 } then {
				i: skipQuoted(src: src, pos: i, n: n);
			} else if { b == 110 && matchesWordAt(src: src, pos: i, n: n, word: 'namespace') } then {
				local Int is after: skipWsAndColon(src: src, pos: i + 9, n: n);
				if { after < n && src:byteAt(index: after) == 91 } then {
					local [String] is segs: [];
					i: readStringArraySegments(src: src, pos: after + 1, n: n, outSegs: segs);
					local String is ns: joinColon(segs: segs);
					if { ns != '' && !seenDecl:has(key: ns) } then {
						seenDecl:set(key: ns, value: true);
						outDeclNs:push(item: ns);
					}
				} else {
					i: i + 9;
				}
			} else if { b == 117 && matchesWordAt(src: src, pos: i, n: n, word: 'using') } then {
				local Int is after2: skipWsAndColon(src: src, pos: i + 5, n: n);
				if { after2 < n && src:byteAt(index: after2) == 91 } then {
					i: readUsingMatrix(src: src, pos: after2 + 1, n: n, seenDep: seenDep, outDepNs: outDepNs);
				} else {
					i: i + 5;
				}
			} else {
				i++;
			}
		}
	}

	local Function of Int is skipLineComment(String is src, Int is pos, Int is n){
		local Int is i: pos;
		while { i < n && src:byteAt(index: i) != 10 } { i++; }
		return i;
	}

	local Function of Int is skipQuoted(String is src, Int is pos, Int is n){
		local Int is q: src:byteAt(index: pos);
		if { (q == 39 || q == 34) && pos + 2 < n && src:byteAt(index: pos + 1) == q && src:byteAt(index: pos + 2) == q } then {
			local Int is ti: pos + 3;
			while { ti + 2 < n } {
				if { src:byteAt(index: ti) == q && src:byteAt(index: ti + 1) == q && src:byteAt(index: ti + 2) == q } then {
					return ti + 3;
				}
				ti++;
			}
			return n;
		}
		local Int is i: pos + 1;
		while { i < n } {
			local Int is c: src:byteAt(index: i);
			if { c == 92 } then {
				i: i + 2;
			} else if { c == q } then {
				return i + 1;
			} else {
				i++;
			}
		}
		return n;
	}

	local Function of Boolean is isIdentByte(Int is b){
		return (b >= 65 && b <= 90) || (b >= 97 && b <= 122) || (b >= 48 && b <= 57) || b == 95;
	}

	local Function of Boolean is matchesWordAt(String is src, Int is pos, Int is n, String is word){
		local Int is wlen: word:length();
		if { pos + wlen > n } then { return false; }
		if { pos > 0 && isIdentByte(b: src:byteAt(index: pos - 1)) } then { return false; }
		if { pos + wlen < n && isIdentByte(b: src:byteAt(index: pos + wlen)) } then { return false; }
		return src:substring(start: pos, end: pos + wlen) == word;
	}

	local Function of Int is skipWsAndColon(String is src, Int is pos, Int is n){
		local Int is i: pos;
		while { i < n } {
			local Int is b: src:byteAt(index: i);
			if { b == 32 || b == 9 || b == 10 || b == 13 } then {
				i++;
			} else if { b == 58 } then {
				i++;
				while { i < n } {
					local Int is b2: src:byteAt(index: i);
					if { b2 == 32 || b2 == 9 || b2 == 10 || b2 == 13 } then { i++; } else { return i; }
				}
				return i;
			} else {
				return n;
			}
		}
		return n;
	}

	local Function of Int is readStringArraySegments(String is src, Int is pos, Int is n, [String] is outSegs){
		local Int is i: pos;
		local Int is depth: 1;
		local Int is parenDepth: 0;
		while { i < n && depth > 0 } {
			local Int is b: src:byteAt(index: i);
			if { b == 35 } then {
				i: skipLineComment(src: src, pos: i, n: n);
			} else if { b == 91 } then {
				depth++;
				i++;
			} else if { b == 93 } then {
				depth--;
				i++;
			} else if { b == 40 } then {
				parenDepth++;
				i++;
			} else if { b == 41 } then {
				if { parenDepth > 0 } then { parenDepth--; }
				i++;
			} else if { (b == 39 || b == 34) && depth == 1 && parenDepth == 0 } then {
				local Int is endQ: skipQuoted(src: src, pos: i, n: n);
				if { endQ > i + 1 } then {
					local String is seg: src:substring(start: i + 1, end: endQ - 1);
					if { seg != '' && seg != '*' } then { outSegs:push(item: seg); }
				}
				i: endQ;
			} else if { b == 39 || b == 34 } then {
				i: skipQuoted(src: src, pos: i, n: n);
			} else {
				i++;
			}
		}
		return i;
	}

	local Function of Int is readUsingMatrix(
		String is src,
		Int is pos,
		Int is n,
		Map of Boolean is seenDep,
		[String] is outDepNs
	){
		local Int is i: pos;
		local Int is depth: 1;
		while { i < n && depth > 0 } {
			local Int is b: src:byteAt(index: i);
			if { b == 35 } then {
				i: skipLineComment(src: src, pos: i, n: n);
			} else if { b == 91 && depth == 1 } then {
				local [String] is segs: [];
				i: readStringArraySegments(src: src, pos: i + 1, n: n, outSegs: segs);
				local String is dns: joinColon(segs: segs);
				if { dns != '' && !seenDep:has(key: dns) } then {
					seenDep:set(key: dns, value: true);
					outDepNs:push(item: dns);
				}
			} else if { b == 91 } then {
				depth++;
				i++;
			} else if { b == 93 } then {
				depth--;
				i++;
			} else if { b == 39 || b == 34 } then {
				i: skipQuoted(src: src, pos: i, n: n);
			} else {
				i++;
			}
		}
		return i;
	}

	local Function of String is joinColon([String] is segs){
		if { segs:length() == 0 } then { return ''; }
		local Array of String is arr: Array();
		each segs { (String is s) arr:add(item: s); }
		return arr:join(separator: ':');
	}
}
