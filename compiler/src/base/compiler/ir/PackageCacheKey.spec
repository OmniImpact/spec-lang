#! Package base:compiler:ir
#! Computes deterministic content-addressed cache keys for per-package Spec IR caching.

Class is PackageCacheKey{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'data', BinaryWriter],
		['base', 'math', 'crypto', Sha256],
		['base', 'struct', Array],
		['base', 'sys', [as File(), as Dir(), as Process(), as Uri()]],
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

	local Function of String is compilerFpPath(String is normExe){
		local String is dir: irCacheDir();
		if { dir == '' || normExe == '' } then { return ''; }
		local Int is h: -3750763034362895579;
		local Int is p: 1099511628211;
		times normExe:length() { (Int is i)
			h: (h ^ normExe:byteAt(index: i)) * p;
		}
		return "{{dir}}/compiler_fp_{{hex64(v: h)}}.tsv";
	}

	local Function of String is lookupCachedCompilerFp(String is normExe, String is statKey){
		local String is idxPath: compilerFpPath(normExe: normExe);
		if { idxPath == '' || !File:fileExists(path: idxPath) } then { return ''; }
		local String is raw: File:fileRead(path: idxPath, default: ''):trim();
		if { raw == '' } then { return ''; }
		local Array of String is cols: raw:split(delimiter: "\t");
		if { cols:length() != 4 } then { return ''; }
		if { cols:get(index: 0, default: '') != formatVersion } then { return ''; }
		if { cols:get(index: 1, default: '') != normExe } then { return ''; }
		if { cols:get(index: 2, default: '') != statKey } then { return ''; }
		return cols:get(index: 3, default: '');
	}

	local Function is saveCachedCompilerFp(String is normExe, String is statKey, String is fp){
		local String is idxPath: compilerFpPath(normExe: normExe);
		if { idxPath == '' || normExe == '' || statKey == '' || fp == '' } then { return; }
		local String is line: "{{formatVersion}}\t{{normExe}}\t{{statKey}}\t{{fp}}\n";
		local String is tmpPath: "{{idxPath}}.tmp.{{Process:getPid()}}_{{Process:clockMs()}}";
		if { File:fileWrite(path: tmpPath, content: line) } then {
			if { !File:fileRenameResult(src: tmpPath, dst: idxPath):isOk() } then {
				File:fileRemove(path: idxPath);
				if { !File:fileRenameResult(src: tmpPath, dst: idxPath):isOk() } then {
					File:fileRemove(path: tmpPath);
				}
			}
		}
	}

	local Function of String is computeCompilerFingerprintRaw(String is exePath){
		local Int is sz: Dir:fileSize(path: exePath);
		if { sz <= 0 } then { return ''; }
		local String is raw: File:fileReadResult(path: exePath):unwrapOr(default: '');
		local Int is n: raw:length();
		if { n <= 0 } then { return ''; }
		local BinaryWriter is w: (initialCapacity: 1024);
		w:writeString(s: formatVersion);
		w:writeI64(v: sz);
		local Int is h1: -3750763034362895579;
		local Int is h2: 7809847782465536322;
		local Int is p1: 1099511628211;
		local Int is p2: 1099511628221;
		times n { (Int is bi)
			local Int is b: raw:byteAt(index: bi);
			h1: (h1 ^ b) * p1;
			h2: (h2 ^ (b + 17)) * p2;
		}
		w:writeI64(v: h1);
		w:writeI64(v: h2);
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

	## Computes a fast, collision-resistant content fingerprint of the compiler binary at [exePath].
	## Memoizes the fingerprint per executable path by `(cleanPath, mtime, size)` so warm
	## builds avoid re-reading and hashing the full compiler binary; on miss or binary change,
	## hashes the full binary with 128-bit FNV-1a plus start/mid/end SHA-256 windows.
	## Returns '' if the binary cannot be read.
	Function of String is compilerFingerprint(String is exePath){
		if { exePath == '' } then { return ''; }
		local String is normExe: Uri:cleanPath(rawPath: exePath);
		if { Process:osName() == 'windows' } then {
			normExe: normExe:toLower();
		}
		local String is statKey: Dir:fileStatKey(path: exePath);
		if { statKey != '' } then {
			local String is hit: lookupCachedCompilerFp(normExe: normExe, statKey: statKey);
			if { hit != '' } then { return hit; }
		}
		local String is fp: computeCompilerFingerprintRaw(exePath: exePath);
		if { fp != '' && statKey != '' } then {
			saveCachedCompilerFp(normExe: normExe, statKey: statKey, fp: fp);
		}
		return fp;
	}

	## Returns the SHA-256 hex digest of the file at [path], or '' if [path] does not exist or cannot be read.
	Function of String is fileSha256(String is path){
		if { path == '' || !File:fileExists(path: path) } then { return ''; }
		local String is content: File:fileReadResult(path: path):unwrapOr(default: '');
		return sha256Hex(data: content);
	}

	local Function of String is merklePackageKey(
		String is compilerId,
		String is flagsKey,
		String is pkgName,
		String is layoutHash
	){
		local Int is h1: -3750763034362895579;
		local Int is h2: 7809847782465536322;
		local Int is p1: 1099511628211;
		local Int is p2: 1099511628221;
		local String is payload: "{{formatVersion}}|{{compilerId}}|{{flagsKey}}|{{pkgName}}|{{layoutHash}}";
		local Int is pn: payload:length();
		times pn { (Int is pi)
			local Int is b: payload:byteAt(index: pi);
			h1: (h1 ^ b) * p1;
			h2: (h2 ^ (b + 31)) * p2;
		}
		return "{{hex64(v: h1)}}{{hex64(v: h2)}}_{{pn}}";
	}

	## Computes a deterministic cache key for package [pkgName] from
	## [compilerId], [flagsKey], [sourcePaths], and [layoutHash].
	## When [layoutHash] is already a per-namespace Merkle hash (`nsm:` or `nsm-spec:`),
	## hashes the tuple directly without re-reading source files from disk.
	Function of String is computePackageKey(
		String is compilerId,
		String is flagsKey,
		String is pkgName,
		[String] is sourcePaths,
		String is layoutHash
	){
		if { layoutHash:startsWith(prefix: 'nsm:') || layoutHash:startsWith(prefix: 'nsm-spec:') } then {
			return merklePackageKey(
				compilerId: compilerId, flagsKey: flagsKey, pkgName: pkgName, layoutHash: layoutHash
			);
		}
		local BinaryWriter is w: (initialCapacity: 2048);
		w:writeString(s: formatVersion);
		w:writeString(s: compilerId);
		w:writeString(s: flagsKey);
		w:writeString(s: pkgName);
		w:writeString(s: layoutHash);
		local [String] is sortedPaths: [];
		each sourcePaths { (String is rawSp)
			sortedPaths:push(item: Uri:cleanPath(rawPath: rawSp));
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

	## Removes cached library `.o`, `.a`, `.meta`, `tc_ok_*.ok`, and `ast/*.speci` artifacts from [irCacheDir].
	Function is clearIrCache(){
		local String is dir: irCacheDir();
		if { !Dir:isDir(path: dir) } then { return; }
		local Array of String is entries: Dir:dirList(path: dir);
		each entries { (String is name)
			local Boolean is isLibArtifact: name:startsWith(prefix: 'cls_') || name:startsWith(prefix: 'stdlib_')
				|| name:startsWith(prefix: 'lib') || name:startsWith(prefix: 'tc_ok_')
				|| name:startsWith(prefix: 'compiler_fp_');
			local Boolean is isCacheFile: name:endsWith(suffix: '.o') || name:endsWith(suffix: '.a')
				|| name:endsWith(suffix: '.meta') || name:endsWith(suffix: '.ok')
				|| name:endsWith(suffix: '.tsv') || name:contains(needle: '.tmp.');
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
}
