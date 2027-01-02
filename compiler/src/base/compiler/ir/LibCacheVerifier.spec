#! Package base:compiler:ir
#! Verifies cached library `.meta` manifests, `.o` shards, and transitive specialized-generic dependencies.

Class is LibCacheVerifier{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBinaryCodec, LibCachePolicy, LibCacheProbeJob, LibCacheProbeResult, LibMetaSummary, PackageCacheKey, SpecDepRecord]],
		['base', 'struct', Map],
		['base', 'sys', as File()],
		['base', 'iterator']
	];

	## Verifies a list of [specDeps] recursively against [irDir], caching template SHAs in [shaCache],
	## memoizing verified dependency IDs in [verifiedDeps], and recording loaded [LibMetaSummary]
	## entries in [depSummaries] keyed by `depId` so Stage 3 does not re-read `.meta` from disk.
	held Function of Boolean is verifySpecDeps(
		[String] is specDeps,
		String is irDir,
		PackageCacheKey is pk,
		IrBinaryCodec is bc,
		Map of String is shaCache,
		Map of Boolean is visited: Map(),
		Map of Boolean is verifiedDeps: Map(),
		Map of LibMetaSummary is depSummaries: Map(),
		Boolean is requireObjShards: true
	){
		local Boolean is ok: true;
		each specDeps { (String is rawDep)
			if { ok } then {
				ok: LibCacheVerifier:verifyOneSpecDep(
					rawDep: rawDep, irDir: irDir, pk: pk, bc: bc, shaCache: shaCache,
					visited: visited, verifiedDeps: verifiedDeps, depSummaries: depSummaries,
					requireObjShards: requireObjShards
				);
			}
		}
		return ok;
	}

	held local Function of Boolean is verifyOneSpecDep(
		String is rawDep,
		String is irDir,
		PackageCacheKey is pk,
		IrBinaryCodec is bc,
		Map of String is shaCache,
		Map of Boolean is visited,
		Map of Boolean is verifiedDeps,
		Map of LibMetaSummary is depSummaries,
		Boolean is requireObjShards: true
	){
		local SpecDepRecord is rec: SpecDepRecord:decode(raw: rawDep);
		if { !rec:valid } then { return false; }
		local String is depId: rec:depId();
		if { verifiedDeps:has(key: depId) } then {
			return verifiedDeps:get(key: depId, default: false);
		}
		if { visited:has(key: depId) } then { return true; }
		visited:set(key: depId, value: true);
		if { rec:tplPath != '' } then {
			local String is curSha: '';
			if { shaCache:has(key: rec:tplPath) } then {
				curSha: shaCache:get(key: rec:tplPath, default: '');
			} else {
				curSha: pk:fileSha256(path: rec:tplPath);
				shaCache:set(key: rec:tplPath, value: curSha);
			}
			if { curSha == '' || curSha != rec:tplSha } then {
				verifiedDeps:set(key: depId, value: false);
				return false;
			}
		}
		local String is mPath: LibCachePolicy:metaPath(irDir: irDir, sliceName: rec:depName, cacheKey: rec:depKey);
		if { !File:fileExists(path: mPath) } then {
			verifiedDeps:set(key: depId, value: false);
			return false;
		}
		local String is raw: File:fileRead(path: mPath, default: '');
		local [String] is subDeps: [];
		local [String] is subExts: [];
		local [String] is subUws: [];
		local [String] is subUwSums: [];
		local Int is nSh: if({ raw != '' }, {
			bc:peekStdlibMetaHeader(data: raw, specDepsOut: subDeps, extCalleesOut: subExts, unwindOut: subUws, unwindSummariesOut: subUwSums)
		}, { 0 });
		if { nSh < 1 } then {
			verifiedDeps:set(key: depId, value: false);
			return false;
		}
		local Boolean is objsOk: true;
		if { requireObjShards } then {
			range 0 nSh { (Int is si)
				if { !File:fileExists(path: LibCachePolicy:objPath(irDir: irDir, sliceName: rec:depName, cacheKey: rec:depKey, shardIndex: si)) } then {
					objsOk: false;
				}
			}
		} else {
			if { !File:fileExists(path: LibCachePolicy:nativeChunkPath(irDir: irDir, sliceName: rec:depName, cacheKey: rec:depKey)) } then {
				objsOk: false;
			}
		}
		if { !objsOk } then {
			verifiedDeps:set(key: depId, value: false);
			return false;
		}
		local Boolean is subOk: true;
		if { subDeps:length() > 0 } then {
			subOk: LibCacheVerifier:verifySpecDeps(
				specDeps: subDeps, irDir: irDir, pk: pk, bc: bc, shaCache: shaCache,
				visited: visited, verifiedDeps: verifiedDeps, depSummaries: depSummaries,
				requireObjShards: requireObjShards
			);
		}
		verifiedDeps:set(key: depId, value: subOk);
		if { subOk } then {
			local LibMetaSummary is depSum: ();
			depSum:shardCount: nSh;
			depSum:metaRaw: raw;
			depSum:specDeps: subDeps;
			depSum:extCallees: subExts;
			depSum:unwindCallees: subUws;
			depSum:unwindSummaries: subUwSums;
			depSummaries:set(key: depId, value: depSum);
		}
		return subOk;
	}

	## Probes [job] against [irDir], returning a typed [LibCacheProbeResult] carrying the
	## preloaded [LibMetaSummary] on hit so downstream stages do not re-read `.meta` from disk.
	held Function of LibCacheProbeResult is probeJob(
		LibCacheProbeJob is job,
		String is compFp,
		String is libCacheFlags,
		String is irDir,
		PackageCacheKey is pk,
		IrBinaryCodec is bc,
		Map of String is shaCache,
		Map of Boolean is verifiedDeps: Map(),
		Map of LibMetaSummary is depSummaries: Map(),
		Boolean is requireObjShards: true
	){
		local String is jKey: pk:computePackageKey(
			compilerId: compFp, flagsKey: libCacheFlags,
			pkgName: job:name, sourcePaths: job:paths, layoutHash: job:layout
		);
		local String is mPath: LibCachePolicy:metaPath(irDir: irDir, sliceName: job:name, cacheKey: jKey);
		if { !File:fileExists(path: mPath) } then {
			return LibCacheProbeResult(name: job:name, key: jKey, hit: false);
		}
		local String is raw: File:fileRead(path: mPath, default: '');
		local [String] is sDeps: [];
		local [String] is exts: [];
		local [String] is uws: [];
		local [String] is uwSums: [];
		local Int is nSh: if({ raw != '' }, {
			bc:peekStdlibMetaHeader(data: raw, specDepsOut: sDeps, extCalleesOut: exts, unwindOut: uws, unwindSummariesOut: uwSums)
		}, { 0 });
		if { nSh < 1 } then {
			return LibCacheProbeResult(name: job:name, key: jKey, hit: false);
		}
		local Boolean is ok: true;
		if { requireObjShards } then {
			range 0 nSh { (Int is si)
				if { !File:fileExists(path: LibCachePolicy:objPath(irDir: irDir, sliceName: job:name, cacheKey: jKey, shardIndex: si)) } then {
					ok: false;
				}
			}
		} else {
			if { !File:fileExists(path: LibCachePolicy:nativeChunkPath(irDir: irDir, sliceName: job:name, cacheKey: jKey)) } then {
				ok: false;
			}
		}
		if { ok && sDeps:length() > 0 } then {
			ok: LibCacheVerifier:verifySpecDeps(
				specDeps: sDeps, irDir: irDir, pk: pk, bc: bc, shaCache: shaCache,
				visited: Map(), verifiedDeps: verifiedDeps, depSummaries: depSummaries,
				requireObjShards: requireObjShards
			);
		}
		if { !ok } then {
			return LibCacheProbeResult(name: job:name, key: jKey, hit: false);
		}
		verifiedDeps:set(key: "{{job:name}}_{{jKey}}", value: true);
		local LibMetaSummary is sum: ();
		sum:shardCount: nSh;
		sum:metaRaw: raw;
		sum:specDeps: sDeps;
		sum:extCallees: exts;
		sum:unwindCallees: uws;
		sum:unwindSummaries: uwSums;
		return LibCacheProbeResult(name: job:name, key: jKey, hit: true, summary: sum);
	}
}
