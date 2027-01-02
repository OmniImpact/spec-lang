#! Package base:compiler:loader
#! Parallel Pass-1 `.speci` wave decoder for [Loader].
##
## Decodes `.speci` binary AST blobs (and reads source files + computes FNV-1a
## AST cache keys for cache misses) across worker threads inside a caller-owned
## [ThreadScope], sharing zero mutable state across workers.

Class is SpeciWaveItem{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo]
	];

	String is filePath: '';
	String is normKey: '';
	Boolean is isLib: false;
	Boolean is exists: false;
	Boolean is hit: false;
	Boolean is memHit: false;
	String is fKey: '';
	String is source: '';
	String is rawSpeci: '';
	[ClassInfo] is classes: [];
}

Class is SpeciWaveTaskInput{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	[String] is filePaths: [];
	[String] is normKeys: [];
	[Boolean] is isLibs: [];
	[String] is memRaws: [];
	String is astCacheDir: '';
	String is compId: '';
	String is flags: '';
}

Class is SpeciWaveDecoder{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [AstBinaryCodec, ClassInfo]],
		['base', 'compiler', 'ir', [LibCachePolicy, as PackageCacheKey()]],
		['base', 'compiler', 'loader', [SpeciWaveItem, SpeciWaveTaskInput]],
		['base', 'struct', Map],
		['base', 'sys', as File()],
		['base', 'sys', 'thread', [ThreadScope, Task]]
	];

	## Decodes a single chunk of files (reads source, computes AST key, and
	## decodes cached `.speci` blobs when present). Pure per-worker operation.
	local Function of [SpeciWaveItem] is decodeChunk(SpeciWaveTaskInput is inp){
		local [SpeciWaveItem] is out: [];
		local AstBinaryCodec is codec: ();
		local Int is n: inp:filePaths:length();
		times n { (Int is i)
			local String is fp: inp:filePaths:get(index: i);
			local String is nk: inp:normKeys:get(index: i);
			local Boolean is isLib: inp:isLibs:get(index: i);
			local String is memRaw: inp:memRaws:get(index: i);
			local SpeciWaveItem is item: (filePath: fp, normKey: nk, isLib: isLib);
			if { memRaw != '' } then {
				local [ClassInfo] is memClasses: codec:decodeClasses(data: memRaw);
				if { memClasses:length() > 0 } then {
					item:exists: true;
					item:hit: true;
					item:memHit: true;
					item:classes: memClasses;
				} else {
					populateFromDisk(item: item, inp: inp, codec: codec);
				}
			} else {
				populateFromDisk(item: item, inp: inp, codec: codec);
			}
			out:push(item: item);
		}
		return out;
	}

	local Function is populateFromDisk(SpeciWaveItem is item, SpeciWaveTaskInput is inp, AstBinaryCodec is codec){
		local String is fp: item:filePath;
		if { !File:fileExists(path: fp) } then {
			item:exists: false;
			return;
		}
		item:exists: true;
		local String is src: File:fileRead(path: fp, default: '');
		if { inp:astCacheDir != '' && inp:compId != '' } then {
			local String is fKey: PackageCacheKey:fileAstCacheKey(
				compilerId: inp:compId, flagsKey: inp:flags, filePath: fp, source: src
			);
			local String is cachePath: "{{inp:astCacheDir}}/{{fKey}}.speci";
			if { File:fileExists(path: cachePath) } then {
				local String is rawAst: File:fileRead(path: cachePath, default: '');
				local [ClassInfo] is cachedClasses: codec:decodeClasses(data: rawAst);
				if { cachedClasses:length() > 0 } then {
					item:hit: true;
					item:rawSpeci: rawAst;
					item:classes: cachedClasses;
					return;
				}
			}
			item:fKey: fKey;
		}
		item:source: src;
	}

	## Decodes [wave] across up to [threads] workers inside [scope], returning
	## results in exact input order.
	Function of [SpeciWaveItem] is decodeWave(
		[String] is wave,
		String is astCacheDir,
		String is compId,
		String is flags,
		[String] is libDirPrefixes,
		Map of String is memLibAstCache,
		ThreadScope is scope,
		Int is threads,
		String is entryFilePath: ''
	){
		local Int is n: wave:length();
		if { n == 0 } then { return []; }
		local Int is nWorkers: if({ threads < 1 }, { 1 }, { threads });
		if { n < 4 } then { nWorkers: 1; }
		if { nWorkers > n } then { nWorkers: n; }

		local [SpeciWaveTaskInput] is chunks: [];
		times nWorkers {
			chunks:push(item: SpeciWaveTaskInput(astCacheDir: astCacheDir, compId: compId, flags: flags));
		}
		local Int is baseSize: n / nWorkers;
		local Int is rem: n % nWorkers;
		local Int is idx: 0;
		times nWorkers { (Int is wi)
			local Int is sz: baseSize + if({ wi < rem }, { 1 }, { 0 });
			local SpeciWaveTaskInput is ch: chunks:get(index: wi);
			times sz {
				local String is fp: wave:get(index: idx);
				local String is normFp: LibCachePolicy:normPath(rawPath: fp);
				local Boolean is isEntry: entryFilePath != '' && normFp == entryFilePath;
				local Boolean is isLib: !isEntry && LibCachePolicy:isLibraryPath(rawPath: fp, libDirPrefixes: libDirPrefixes);
				local String is nk: if({ isLib }, { normFp }, { '' });
				local String is mraw: if({ isLib && memLibAstCache:has(key: nk) }, { memLibAstCache:get(key: nk, default: '') }, { '' });
				ch:filePaths:push(item: fp);
				ch:normKeys:push(item: nk);
				ch:isLibs:push(item: isLib);
				ch:memRaws:push(item: mraw);
				idx++;
			}
		}

		if { nWorkers == 1 } then {
			return decodeChunk(inp: chunks:get(index: 0));
		}

		local [Task of [SpeciWaveItem]] is tasks: [];
		times nWorkers { (Int is wi)
			local >>SpeciWaveTaskInput<< is chQ: ();
			chQ:push(item: chunks:get(index: wi));
			local Task of [SpeciWaveItem] is t: scope:spawnTyped(task: local Function of [SpeciWaveItem](){
				local SpeciWaveTaskInput is myInp: chQ:pop(default: SpeciWaveTaskInput());
				return SpeciWaveDecoder():decodeChunk(inp: myInp);
			});
			tasks:push(item: t);
		}
		local [SpeciWaveItem] is allOut: [];
		times nWorkers { (Int is wi)
			local [SpeciWaveItem] is part: tasks:get(index: wi):await();
			each part { (SpeciWaveItem is it)
				allOut:push(item: it);
			}
		}
		return allOut;
	}
}
