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

	String is formatVersion: '2';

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

	## Computes a deterministic SHA-256 fingerprint of the post-Stage-2 struct,
	## vtable, global, unwind, escape-analysis, and reachability layout in [mod].
	Function of String is layoutFingerprint(
		IrModule is mod,
		Map of Boolean is canUnwindCallees: Map(),
		Map of Boolean is canUnwindMethodNames: Map(),
		Map of Boolean is canUnwindClosureSigs: Map(),
		Map of Boolean is nonEscapingFnParams: Map(),
		Map of Boolean is reachableMethods: Map(),
		Map of Int is globalVtableMap: Map()
	){
		local BinaryWriter is w: (initialCapacity: 4096);
		w:writeString(s: formatVersion);
		w:writeUVarint(v: mod:structs:length());
		each mod:structs { (IrStruct is st)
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
		w:writeUVarint(v: mod:globalNames:length());
		range 0 mod:globalNames:length() { (Int is gi)
			w:writeString(s: mod:globalNames:get(index: gi));
			w:writeByte(v: irTypeOrd(ty: mod:globalTypes:get(index: gi)));
			w:writeString(s: mod:globalInits:get(index: gi));
		}
		writeSortedBoolMapKeys(w: w, m: canUnwindCallees);
		writeSortedBoolMapKeys(w: w, m: canUnwindMethodNames);
		writeSortedBoolMapKeys(w: w, m: canUnwindClosureSigs);
		writeSortedBoolMapKeys(w: w, m: nonEscapingFnParams);
		writeSortedBoolMapKeys(w: w, m: reachableMethods);
		writeSortedIntMap(w: w, m: globalVtableMap);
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
		w:writeUVarint(v: sourcePaths:length());
		each sourcePaths { (String is sp)
			w:writeString(s: sp);
			local String is content: File:fileReadResult(path: sp):unwrapOr(default: '');
			w:writeString(s: sha256Hex(data: content));
		}
		return sha256Hex(data: w:toString());
	}

	## Returns the cache directory for serialized per-package IR blobs.
	Function of String is irCacheDir(){
		local String is dir: "{{Uri:runtimeCacheDir()}}/../ir";
		Dir:makeDirAll(path: dir);
		if { !Dir:isDir(path: dir) } then {
			dir: "{{Uri:systemTempDir()}}/spec_cache/ir";
			Dir:makeDirAll(path: dir);
		}
		return dir;
	}

	## Removes cached stdlib `.o` and `.meta` artifacts from [irCacheDir].
	Function is clearIrCache(){
		local String is dir: irCacheDir();
		if { !Dir:isDir(path: dir) } then { return; }
		local Array of String is entries: Dir:dirList(path: dir);
		each entries { (String is name)
			if { name:startsWith(prefix: 'stdlib_') && (name:endsWith(suffix: '.o') || name:endsWith(suffix: '.meta') || name:contains(needle: '.tmp.')) } then {
				File:fileRemove(path: "{{dir}}/{{name}}");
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
