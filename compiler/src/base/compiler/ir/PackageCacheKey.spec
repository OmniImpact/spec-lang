#! Package base:compiler:ir
#! Computes deterministic content-addressed cache keys for per-package Spec IR caching.

Class is PackageCacheKey{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrType]],
		['base', 'data', BinaryWriter],
		['base', 'math', 'crypto', Sha256],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as File(), as Dir(), as Uri()]],
		['base', 'iterator']
	];

	String is formatVersion: '3';

	local Function of String is sha256Hex(String is data){
		local Array of Int is bytes: Array();
		times data:length() { (Int is i)
			bytes:add(item: data:byteAt(index: i));
		}
		local Array of Int is digest: Sha256():digest(data: bytes);
		local String is hexChars: '0123456789abcdef';
		local Array of String is out: Array();
		each digest { (Int is b)
			local Int is hi: (b >> 4) & 15;
			local Int is lo: b & 15;
			out:add(item: hexChars:substring(start: hi, end: hi + 1));
			out:add(item: hexChars:substring(start: lo, end: lo + 1));
		}
		return out:join(separator: '');
	}

	local Function is writeSortedBoolMapKeys(BinaryWriter is w, Map of Boolean is m){
		local Array of String is rawKs: m:keys();
		local Array of String is ks: Array();
		each rawKs { (String is rk)
			if { m:get(key: rk, default: false) } then {
				ks:add(item: rk);
			}
		}
		local Int is n: ks:length();
		local Int is i: 1;
		while { i < n } {
			local String is key: ks:get(index: i, default: '');
			local Int is j: i - 1;
			while { j >= 0 && ks:get(index: j, default: '') > key } {
				ks:set(index: j + 1, item: ks:get(index: j, default: ''));
				j--;
			}
			ks:set(index: j + 1, item: key);
			i++;
		}
		w:writeUVarint(v: n);
		each ks { (String is k)
			w:writeString(s: k);
		}
	}

	local Function is writeSortedIntMap(BinaryWriter is w, Map of Int is m){
		local Array of String is ks: m:keys();
		local Int is n: ks:length();
		local Int is i: 1;
		while { i < n } {
			local String is key: ks:get(index: i, default: '');
			local Int is j: i - 1;
			while { j >= 0 && ks:get(index: j, default: '') > key } {
				ks:set(index: j + 1, item: ks:get(index: j, default: ''));
				j--;
			}
			ks:set(index: j + 1, item: key);
			i++;
		}
		w:writeUVarint(v: n);
		each ks { (String is k)
			w:writeString(s: k);
			w:writeVarint(v: m:get(key: k, default: 0));
		}
	}

	local Function of Int is irTypeOrd(IrType is ty){
		return match(on: ty, when: [
			IrType:Void: { 0 }, IrType:I1: { 1 }, IrType:I8: { 2 }, IrType:I16: { 3 }, IrType:I32: { 4 },
			IrType:I64: { 5 }, IrType:I128: { 6 }, IrType:F32: { 7 }, IrType:F64: { 8 }, IrType:Ptr: { 9 }
		]);
	}

	local Function of Boolean is keyBelongsToStructs(String is key, Map of Boolean is includedStructs){
		if { includedStructs:has(key: key) } then { return true; }
		local Int is pos: 0;
		local Int is n: key:length();
		while { pos < n } {
			local Int is us: key:indexOfFrom(search: '_', from: pos, default: -1);
			if { us < 0 } then { return false; }
			if { us > 0 && includedStructs:has(key: key:substring(start: 0, end: us)) } then {
				return true;
			}
			pos: us + 1;
		}
		return false;
	}

	local Function is writeFilteredBoolMapKeys(BinaryWriter is w, Map of Boolean is m, Map of Boolean is includedStructs, Boolean is filter){
		if { !filter } then {
			writeSortedBoolMapKeys(w: w, m: m);
			return;
		}
		local Map of Boolean is sub: Map();
		local Array of String is rawKs: m:keys();
		each rawKs { (String is rk)
			if { m:get(key: rk, default: false) && keyBelongsToStructs(key: rk, includedStructs: includedStructs) } then {
				sub:set(key: rk, value: true);
			}
		}
		writeSortedBoolMapKeys(w: w, m: sub);
	}

	local Function is writeFilteredIntMap(BinaryWriter is w, Map of Int is m, Int is maxVal){
		if { maxVal < 0 } then {
			writeSortedIntMap(w: w, m: m);
			return;
		}
		local Map of Int is sub: Map();
		local Array of String is ks: m:keys();
		each ks { (String is k)
			local Int is v: m:get(key: k, default: -1);
			if { v >= 0 && v < maxVal } then {
				sub:set(key: k, value: v);
			}
		}
		writeSortedIntMap(w: w, m: sub);
	}

	## Computes a deterministic SHA-256 fingerprint of the post-Stage-2 struct,
	## vtable, global, unwind, and escape-analysis layout in [mod].
	## When [filterToStructs] is true, restricts hashing to [includedStructs] and
	## vtable slots below [vtableLimit] so cached library tiers are independent of
	## downstream libraries and the consuming application.
	Function of String is layoutFingerprint(
		IrModule is mod,
		Map of Boolean is canUnwindCallees: Map(),
		Map of Boolean is canUnwindMethodNames: Map(),
		Map of Boolean is canUnwindClosureSigs: Map(),
		Map of Boolean is nonEscapingFnParams: Map(),
		Map of Boolean is reachableMethods: Map(),
		Map of Int is globalVtableMap: Map(),
		Map of Boolean is includedStructs: Map(),
		Boolean is filterToStructs: false,
		Int is vtableLimit: -1,
		Int is startStr: 0,
		Int is startAnon: 0
	){
		local BinaryWriter is w: (initialCapacity: 4096);
		w:writeString(s: formatVersion);
		w:writeUVarint(v: startStr);
		w:writeUVarint(v: startAnon);
		local [IrStruct] is structsToHash: [];
		each mod:structs { (IrStruct is st)
			if { !filterToStructs || includedStructs:has(key: st:name) } then {
				structsToHash:push(item: st);
			}
		}
		w:writeUVarint(v: structsToHash:length());
		each structsToHash { (IrStruct is st)
			w:writeString(s: st:name);
			w:writeString(s: st:constructFn);
			w:writeString(s: st:destroyFn);
			w:writeString(s: st:visitFn);
			w:writeUVarint(v: st:fieldNames:length());
			range 0 st:fieldNames:length() { (Int is fi)
				w:writeString(s: st:fieldNames:get(index: fi));
				w:writeByte(v: irTypeOrd(ty: st:fieldTypes:get(index: fi)));
			}
			w:writeUVarint(v: st:vtableFns:length());
			each st:vtableFns { (String is vfn)
				w:writeString(s: vfn);
			}
			w:writeUVarint(v: st:metaMethodFns:length());
			each st:metaMethodFns { (String is mfn)
				w:writeString(s: mfn);
			}
			w:writeUVarint(v: st:heldNames:length());
			each st:heldNames { (String is hn)
				w:writeString(s: hn);
			}
			w:writeUVarint(v: st:heldGetters:length());
			each st:heldGetters { (String is hg)
				w:writeString(s: hg);
			}
		}
		local [Int] is globIndices: [];
		range 0 mod:globalNames:length() { (Int is gi)
			local String is gn: mod:globalNames:get(index: gi);
			if { !filterToStructs || keyBelongsToStructs(key: gn, includedStructs: includedStructs) } then {
				globIndices:push(item: gi);
			}
		}
		w:writeUVarint(v: globIndices:length());
		each globIndices { (Int is gi)
			w:writeString(s: mod:globalNames:get(index: gi));
			w:writeByte(v: irTypeOrd(ty: mod:globalTypes:get(index: gi)));
			w:writeString(s: mod:globalInits:get(index: gi));
		}
		writeFilteredBoolMapKeys(w: w, m: canUnwindCallees, includedStructs: includedStructs, filter: filterToStructs);
		if { !filterToStructs } then {
			writeSortedBoolMapKeys(w: w, m: canUnwindMethodNames);
			writeSortedBoolMapKeys(w: w, m: canUnwindClosureSigs);
		}
		writeFilteredBoolMapKeys(w: w, m: nonEscapingFnParams, includedStructs: includedStructs, filter: filterToStructs);
		if { !filterToStructs } then {
			writeSortedBoolMapKeys(w: w, m: reachableMethods);
		}
		writeFilteredIntMap(w: w, m: globalVtableMap, maxVal: vtableLimit);
		return sha256Hex(data: w:toString());
	}

	## Computes a fast, collision-resistant content fingerprint of the compiler binary at [exePath].
	## Returns '' if the binary cannot be read.
	Function of String is compilerFingerprint(String is exePath){
		if { exePath == '' } then { return ''; }
		local Int is sz: Dir:fileSize(path: exePath);
		if { sz <= 0 } then { return ''; }
		local String is raw: File:fileReadResult(path: exePath):unwrapOr(default: '');
		local Int is n: raw:length();
		if { n <= 0 } then { return ''; }
		local BinaryWriter is w: (initialCapacity: 1024);
		w:writeString(s: formatVersion);
		w:writeString(s: exePath);
		w:writeI64(v: sz);
		local Int is chunk: 32768;
		if { n <= chunk * 3 } then {
			w:writeString(s: sha256Hex(data: raw));
		} else {
			w:writeString(s: sha256Hex(data: raw:substring(start: 0, end: chunk)));
			local Int is mid: n / 2;
			w:writeString(s: sha256Hex(data: raw:substring(start: mid, end: mid + chunk)));
			w:writeString(s: sha256Hex(data: raw:substring(start: n - chunk, end: n)));
		}
		return sha256Hex(data: w:toString());
	}

	## Computes a deterministic SHA-256 cache key for package [pkgName] from
	## [compilerId], [flagsKey], [sourcePaths], and [layoutHash].
	Function of String is computePackageKey(
		String is compilerId,
		String is flagsKey,
		String is pkgName,
		[String] is sourcePaths,
		String is layoutHash
	){
		local BinaryWriter is w: (initialCapacity: 2048);
		w:writeString(s: formatVersion);
		w:writeString(s: compilerId);
		w:writeString(s: flagsKey);
		w:writeString(s: pkgName);
		w:writeString(s: layoutHash);
		local [String] is sortedPaths: [];
		each sourcePaths { (String is rawSp)
			sortedPaths:push(item: rawSp);
		}
		local Int is pn: sortedPaths:length();
		local Int is pi: 1;
		while { pi < pn } {
			local String is curP: sortedPaths:get(index: pi);
			local Int is pj: pi - 1;
			while { pj >= 0 && sortedPaths:get(index: pj) > curP } {
				sortedPaths:set(index: pj + 1, item: sortedPaths:get(index: pj));
				pj--;
			}
			sortedPaths:set(index: pj + 1, item: curP);
			pi++;
		}
		w:writeUVarint(v: pn);
		each sortedPaths { (String is sp)
			w:writeString(s: sp);
			local String is content: File:fileReadResult(path: sp):unwrapOr(default: '');
			w:writeString(s: sha256Hex(data: content));
		}
		return sha256Hex(data: w:toString());
	}

	local Function of String is hex64(Int is v){
		local String is hexChars: '0123456789abcdef';
		local Array of String is out: Array();
		local Int is shift: 60;
		while { shift >= 0 } {
			local Int is nib: (v >> shift) & 15;
			out:add(item: hexChars:substring(start: nib, end: nib + 1));
			shift: shift - 4;
		}
		return out:join(separator: '');
	}

	## Computes a fast, collision-resistant 128-bit FNV-1a + length hex key for a single
	## `.spec` file's AST cache entry.
	Function of String is fileAstCacheKey(String is compilerId, String is flagsKey, String is filePath, String is source){
		local Int is h1: -3750763034362895579;
		local Int is h2: 7809847782465536322;
		local Int is p1: 1099511628211;
		local Int is p2: 1099511628221;
		local String is prefix: "{{formatVersion}}|{{compilerId}}|{{flagsKey}}|{{filePath}}|";
		times prefix:length() { (Int is pi)
			local Int is b: prefix:byteAt(index: pi);
			h1: (h1 ^ b) * p1;
			h2: (h2 ^ (b + 31)) * p2;
		}
		local Int is sn: source:length();
		times sn { (Int is si)
			local Int is b: source:byteAt(index: si);
			h1: (h1 ^ b) * p1;
			h2: (h2 ^ (b + 17)) * p2;
		}
		return "{{hex64(v: h1)}}{{hex64(v: h2)}}_{{sn}}";
	}

	## Returns the cache directory for per-file serialized AST `.speci` blobs.
	Function of String is astCacheDir(){
		local String is dir: "{{irCacheDir()}}/ast";
		Dir:makeDirAll(path: dir);
		return dir;
	}
	## Returns the cache directory for serialized per-package IR blobs.
	Function of String is irCacheDir(){
		local String is dir: Uri:cleanPath(rawPath: "{{Uri:runtimeCacheDir()}}/../ir");
		Dir:makeDirAll(path: dir);
		if { !Dir:isDir(path: dir) } then {
			dir: Uri:cleanPath(rawPath: "{{Uri:systemTempDir()}}/spec_cache/ir");
			Dir:makeDirAll(path: dir);
		}
		return dir;
	}

	## Removes cached library `.o`, `.meta`, `tc_ok_*.ok`, and `ast/*.speci` artifacts from [irCacheDir].
	Function is clearIrCache(){
		local String is dir: irCacheDir();
		if { !Dir:isDir(path: dir) } then { return; }
		local Array of String is entries: Dir:dirList(path: dir);
		each entries { (String is name)
			local Boolean is isLibArtifact: name:startsWith(prefix: 'stdlib_') || name:startsWith(prefix: 'lib') || name:startsWith(prefix: 'tc_ok_');
			local Boolean is isCacheFile: name:endsWith(suffix: '.o') || name:endsWith(suffix: '.meta')
				|| name:endsWith(suffix: '.ok') || name:contains(needle: '.tmp.');
			if { isLibArtifact && isCacheFile } then {
				File:fileRemove(path: "{{dir}}/{{name}}");
			}
		}
		local String is astDir: "{{dir}}/ast";
		if { Dir:isDir(path: astDir) } then {
			local Array of String is astEntries: Dir:dirList(path: astDir);
			each astEntries { (String is aname)
				if { aname:endsWith(suffix: '.speci') || aname:contains(needle: '.tmp.') } then {
					File:fileRemove(path: "{{astDir}}/{{aname}}");
				}
			}
		}
		local String is ltoDir: "{{dir}}/thinlto";
		if { Dir:isDir(path: ltoDir) } then {
			local Array of String is ltoEntries: Dir:dirList(path: ltoDir);
			each ltoEntries { (String is lname)
				if { lname != '.' && lname != '..' } then {
					File:fileRemove(path: "{{ltoDir}}/{{lname}}");
				}
			}
		}
	}

	## Returns the cache file path for a computed [pkgKey].
	Function of String is cachePath(String is pkgKey){
		return "{{irCacheDir()}}/{{pkgKey}}.irbin";
	}
}
