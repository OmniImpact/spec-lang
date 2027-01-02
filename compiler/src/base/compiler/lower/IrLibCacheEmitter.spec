#! Package base:compiler:lower
#! Extracted library-cache tiering, slice loading, slice emission, and dependency
#! finalization helper for [IrBuilder].

Class is IrLibCacheEmitter{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Type, TypeKind]],
		['base', 'compiler', 'ir', [
			ClassAbiHash, DecodedLibMeta, IrType, IrInst, IrBlock, IrFunction, IrStruct,
			LibCachePolicy, LibCacheSlice, LibMetaSummary, SpecDepRecord,
			as IrBinaryCodec(), as PackageCacheKey()
		]],
		['base', 'core', SpecError],
		['base', 'struct', [Array, Map, as Sort()]],
		['base', 'sys', as File()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	IrBuilder is b;
	local Map of String is activeSpecSliceKey: Map();
	local Map of String is fnToSpecSliceDep: Map();
	local Map of String is cachedFileSha: Map();
	local Map of Boolean is loadedSpecSliceIds: Map();
	local Map of Boolean is inProgressSpecSliceIds: Map();
	local Map of DecodedLibMeta is preDecodedMeta: Map();
	local Map of Boolean is uncachedDefinedFns: Map();

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	Function is initLibTiers(){
		b:libTierPrefixes: LibCachePolicy:normalizeDirPrefixes(libDirs: b:libDirs);
		b:libTierNames: ['stdlib'];
		range 0 b:libTierPrefixes:length() { (Int is idx)
			b:libTierNames:push(item: "lib{{idx + 1}}");
		}
	}

	Function of Boolean is isStdlibSourcePath(String is rawPath){
		return LibCachePolicy:isStdlibPath(rawPath: rawPath, explicitLibPrefixes: b:libTierPrefixes);
	}

	local Function of Boolean is isLibraryTypeArg(Type is ty){
		if { ty:isEmpty() || LibCachePolicy:isPrimitiveLayoutArg(ty: ty) } then { return true; }
		local Boolean is ok: true;
		each ty:params { (Type is pt)
			if { ok && !isLibraryTypeArg(ty: pt) } then { ok: false; }
		}
		if { !ok } then { return false; }
		each ty:fnParams { (Type is fp)
			if { ok && !isLibraryTypeArg(ty: fp) } then { ok: false; }
		}
		if { !ok } then { return false; }
		if { ty:kind != TypeKind:NORMAL || ty:name == 'Function' } then { return true; }
		if { b:clsMap:has(key: ty:name) } then {
			local ClassInfo is tc: b:clsMap:get(key: ty:name, default: ClassInfo:EMPTY);
			return LibCachePolicy:isLibraryPath(rawPath: tc:sourceFile, libDirPrefixes: b:libTierPrefixes);
		}
		return false;
	}

	Function of Int is libTierForClass(ClassInfo is cls){
		if { cls:sourceFile == '' || LibCachePolicy:isNoEmitBuiltin(cls: cls) } then { return -1; }
		if { b:entryFilePath != '' && LibCachePolicy:normPath(rawPath: cls:sourceFile) == b:entryFilePath } then {
			return -1;
		}
		if { cls:isSpecializedGeneric } then {
			if { cls:hasGenericMethods || LibCachePolicy:hasGenericMethod(cls: cls) } then { return -1; }
			local Int is tplTier: LibCachePolicy:pathTierIndex(rawPath: cls:sourceFile, libDirPrefixes: b:libTierPrefixes);
			if { tplTier < 0 } then { return -1; }
			local String is lookupName: if({ b:specClassArgsMap:has(key: cls:name) }, { cls:name }, { cls:outerName });
			if { !b:specClassArgsMap:has(key: lookupName) } then { return -1; }
			local [Type] is emptyTys: [];
			local [Type] is targs: b:specClassArgsMap:get(key: lookupName, default: emptyTys);
			each targs { (Type is ta)
				if { !isLibraryTypeArg(ty: ta) } then { return -1; }
			}
			return tplTier;
		}
		return LibCachePolicy:pathTierIndex(rawPath: cls:sourceFile, libDirPrefixes: b:libTierPrefixes);
	}

	Function of [ClassInfo] is sortClassesByLibTier([ClassInfo] is allClasses){
		local [ClassInfo] is sorted: [];
		each allClasses { (ClassInfo is cls)
			sorted:push(item: cls);
		}
		local Int is n: sorted:length();
		local Int is i: 1;
		while { i < n } {
			local ClassInfo is cur: sorted:get(index: i);
			local Int is curT: libTierForClass(cls: cur);
			local Int is curRank: if({ curT >= 0 }, { curT }, { 999999 });
			local String is curKey: cur:qualifiedName();
			local Int is j: i - 1;
			local Boolean is moving: true;
			while { j >= 0 && moving } {
				local ClassInfo is prev: sorted:get(index: j);
				local Int is prevT: libTierForClass(cls: prev);
				local Int is prevRank: if({ prevT >= 0 }, { prevT }, { 999999 });
				if { prevRank > curRank || (prevRank == curRank && prev:qualifiedName() > curKey) } then {
					sorted:set(index: j + 1, item: prev);
					j--;
				} else {
					moving: false;
				}
			}
			sorted:set(index: j + 1, item: cur);
			i++;
		}
		return sorted;
	}

	local Function of String is fileShaCached(String is path){
		if { path == '' } then { return ''; }
		if { cachedFileSha:has(key: path) } then {
			return cachedFileSha:get(key: path, default: '');
		}
		local String is sha: PackageCacheKey:fileSha256(path: path);
		cachedFileSha:set(key: path, value: sha);
		return sha;
	}

	local Function of Boolean is typeContainsAnon(Type is ty){
		if { ty:name:contains(needle: 'AnonClass') || ty:name:contains(needle: '__anon') } then {
			return true;
		}
		if { ty:name != '' && b:clsMap:has(key: ty:name) } then {
			if { b:clsMap:get(key: ty:name, default: ClassInfo:EMPTY):isAnonymous } then {
				return true;
			}
		}
		local Boolean is found: false;
		each ty:params { (Type is pt)
			if { !found && typeContainsAnon(ty: pt) } then { found: true; }
		}
		each ty:fnParams { (Type is fp)
			if { !found && typeContainsAnon(ty: fp) } then { found: true; }
		}
		return found;
	}

	local Function of Boolean is isCacheableSpecClass(ClassInfo is cls){
		if { !cls:isSpecializedGeneric || cls:isAnonymous || cls:sourceFile == '' } then { return false; }
		if { cls:name:contains(needle: 'AnonClass') || cls:name:contains(needle: '__anon') } then { return false; }
		local String is lookupName: if({ b:specClassArgsMap:has(key: cls:name) }, { cls:name }, { cls:outerName });
		local [Type] is tArgs: b:specClassArgsMap:get(key: lookupName, default: []);
		local Boolean is hasAnon: false;
		each tArgs { (Type is ta)
			if { !hasAnon && typeContainsAnon(ty: ta) } then { hasAnon: true; }
		}
		return !hasAnon;
	}

	local Function of Boolean is tryLoadSpecDep(String is dir, String is depRec, Map of Boolean is seenFns){
		local SpecDepRecord is rec: SpecDepRecord:decode(raw: depRec);
		if { !rec:valid } then { return false; }
		if { activeSpecSliceKey:has(key: rec:depName) } then {
			return activeSpecSliceKey:get(key: rec:depName, default: '') == rec:depKey;
		}
		local String is depId: rec:depId();
		if { loadedSpecSliceIds:has(key: depId) || inProgressSpecSliceIds:has(key: depId) } then { return true; }
		if { rec:tplPath != '' && fileShaCached(path: rec:tplPath) != rec:tplSha } then { return false; }
		local LibMetaSummary is depSum: b:loadSpecDepMeta(
			depName: rec:depName, depKey: rec:depKey, irDir: dir, bc: IrBinaryCodec()
		);
		local String is metaRaw: depSum:metaRaw;
		local [String] is subDeps: depSum:specDeps;
		local Int is nShards: depSum:shardCount;
		if { nShards < 1 || metaRaw == '' } then { return false; }
		local [String] is objPaths: [];
		local String is irSliceRaw: '';
		local String is depPreKey: "__dep__:{{depId}}";
		local DecodedLibMeta is preDm: ();
		local Boolean is hasPreDm: false;
		if { preDecodedMeta:has(key: rec:depName) && b:precomputedLibKeys:get(key: rec:depName, default: '') == rec:depKey } then {
			preDm: preDecodedMeta:get(key: rec:depName, default: DecodedLibMeta());
			hasPreDm: true;
		} else if { preDecodedMeta:has(key: depPreKey) } then {
			preDm: preDecodedMeta:get(key: depPreKey, default: DecodedLibMeta());
			hasPreDm: true;
		}
		if { !b:useIrSliceCache } then {
			local Boolean is allObjsOk: true;
			range 0 nShards { (Int is si)
				local String is op: LibCachePolicy:objPath(irDir: dir, sliceName: rec:depName, cacheKey: rec:depKey, shardIndex: si);
				if { File:fileExists(path: op) } then { objPaths:push(item: op); } else { allObjsOk: false; }
			}
			if { !allObjsOk } then { return false; }
		} else if { !hasPreDm || preDm:irSliceFns:length() == 0 } then {
			local String is irPath: LibCachePolicy:irSlicePath(irDir: dir, sliceName: rec:depName, cacheKey: rec:depKey);
			if { !File:fileExists(path: irPath) } then { return false; }
			irSliceRaw: File:fileReadResult(path: irPath):unwrapOr(default: '');
			if { irSliceRaw == '' } then { return false; }
		}
		inProgressSpecSliceIds:set(key: depId, value: true);
		local Boolean is depsOk: true;
		each subDeps { (String is sd)
			if { depsOk && !tryLoadSpecDep(dir: dir, depRec: sd, seenFns: seenFns) } then { depsOk: false; }
		}
		if { !depsOk } then {
			inProgressSpecSliceIds:remove(key: depId);
			return false;
		}
		local [IrFunction] is irFns: [];
		if { b:useIrSliceCache } then {
			if { hasPreDm && preDm:irSliceFns:length() > 0 } then {
				irFns: preDm:irSliceFns;
				IrBinaryCodec:applyDecodedIrSlice(fns: irFns, localStrings: preDm:irSliceStrings, targetMod: b:mod);
			} else {
				irFns: IrBinaryCodec:decodeIrSlice(data: irSliceRaw, targetMod: b:mod);
			}
			if { irFns:length() == 0 } then {
				inProgressSpecSliceIds:remove(key: depId);
				return false;
			}
		}
		local [String] is decodedFns: [];
		local Int is savedAnon: -1;
		if { hasPreDm } then {
			savedAnon: IrBinaryCodec:applyDecodedMeta(
				dm: preDm,
				targetMod: b:mod, seenFns: seenFns, unitVariantsOut: b:pendingUnitVariants,
				unwindOut: b:canUnwindCallees, nonEscOut: b:nonEscapingFnParams,
				overriddenMethods: b:overriddenMethods, fnNamesOut: decodedFns,
				skipFnDecls: b:useIrSliceCache
			);
		} else {
			savedAnon: IrBinaryCodec:decodeStdlibMeta(
				data: metaRaw, targetMod: b:mod, seenFns: seenFns, unitVariantsOut: b:pendingUnitVariants,
				unwindOut: b:canUnwindCallees, nonEscOut: b:nonEscapingFnParams,
				overriddenMethods: b:overriddenMethods, fnNamesOut: decodedFns,
				skipFnDecls: b:useIrSliceCache
			);
		}
		inProgressSpecSliceIds:remove(key: depId);
		if { savedAnon < 0 } then { return false; }
		if { b:useIrSliceCache } then {
			each irFns { (IrFunction is irf)
				if { !seenFns:has(key: irf:name) } then {
					seenFns:set(key: irf:name, value: true);
					b:mod:addFunction(fn: irf);
				}
			}
			b:cachedIrSliceCount: b:cachedIrSliceCount + 1;
		}
		loadedSpecSliceIds:set(key: depId, value: true);
		if { savedAnon > b:anonCounter } then { b:anonCounter: savedAnon; }
		activeSpecSliceKey:set(key: rec:depName, value: rec:depKey);
		each decodedFns { (String is dfn) fnToSpecSliceDep:set(key: dfn, value: depRec); }
		each objPaths { (String is op2) b:cachedLibObjPaths:push(item: op2); }
		return true;
	}

	local Function of Boolean is tryLoadLibTierCache(
		String is dir,
		String is tierName,
		String is tierKey,
		Map of Boolean is seenFns,
		[String] is fnNamesOut: []
	){
		local String is metaRaw: '';
		local [String] is specDeps: [];
		local Int is nShards: 0;
		if { b:preloadedMetaBySlice:has(key: tierName) && b:precomputedLibKeys:get(key: tierName, default: '') == tierKey } then {
			local LibMetaSummary is sum: b:preloadedMetaBySlice:get(key: tierName, default: LibMetaSummary());
			metaRaw: sum:metaRaw;
			specDeps: sum:specDeps;
			nShards: sum:shardCount;
		} else {
			local String is metaPath: LibCachePolicy:metaPath(irDir: dir, sliceName: tierName, cacheKey: tierKey);
			if { !File:fileExists(path: metaPath) } then { return false; }
			metaRaw: File:fileReadResult(path: metaPath):unwrapOr(default: '');
			nShards: if({ metaRaw != '' }, { IrBinaryCodec:peekStdlibMetaHeader(data: metaRaw, specDepsOut: specDeps) }, { 0 });
		}
		if { nShards < 1 || metaRaw == '' } then { return false; }
		local [String] is objPaths: [];
		local String is irSliceRaw: '';
		local DecodedLibMeta is preDm: ();
		local Boolean is hasPreDm: false;
		if { preDecodedMeta:has(key: tierName) && b:precomputedLibKeys:get(key: tierName, default: '') == tierKey } then {
			preDm: preDecodedMeta:get(key: tierName, default: DecodedLibMeta());
			hasPreDm: true;
		}
		if { !b:useIrSliceCache } then {
			local Boolean is allObjsOk: true;
			range 0 nShards { (Int is si)
				local String is op: LibCachePolicy:objPath(irDir: dir, sliceName: tierName, cacheKey: tierKey, shardIndex: si);
				if { File:fileExists(path: op) } then { objPaths:push(item: op); } else { allObjsOk: false; }
			}
			if { !allObjsOk } then { return false; }
		} else if { !hasPreDm || preDm:irSliceFns:length() == 0 } then {
			local String is irPath: LibCachePolicy:irSlicePath(irDir: dir, sliceName: tierName, cacheKey: tierKey);
			if { !File:fileExists(path: irPath) } then { return false; }
			irSliceRaw: File:fileReadResult(path: irPath):unwrapOr(default: '');
			if { irSliceRaw == '' } then { return false; }
		}
		local Boolean is depsOk: true;
		each specDeps { (String is sd)
			if { depsOk && !tryLoadSpecDep(dir: dir, depRec: sd, seenFns: seenFns) } then { depsOk: false; }
		}
		if { !depsOk } then { return false; }
		local [IrFunction] is irFns: [];
		if { b:useIrSliceCache } then {
			if { hasPreDm && preDm:irSliceFns:length() > 0 } then {
				irFns: preDm:irSliceFns;
				IrBinaryCodec:applyDecodedIrSlice(fns: irFns, localStrings: preDm:irSliceStrings, targetMod: b:mod);
			} else {
				irFns: IrBinaryCodec:decodeIrSlice(data: irSliceRaw, targetMod: b:mod);
			}
			if { irFns:length() == 0 } then { return false; }
		}
		local Int is savedAnon: -1;
		if { hasPreDm } then {
			savedAnon: IrBinaryCodec:applyDecodedMeta(
				dm: preDm,
				targetMod: b:mod, seenFns: seenFns, unitVariantsOut: b:pendingUnitVariants,
				unwindOut: b:canUnwindCallees, nonEscOut: b:nonEscapingFnParams,
				overriddenMethods: b:overriddenMethods, fnNamesOut: fnNamesOut,
				skipFnDecls: b:useIrSliceCache
			);
		} else {
			savedAnon: IrBinaryCodec:decodeStdlibMeta(
				data: metaRaw, targetMod: b:mod, seenFns: seenFns, unitVariantsOut: b:pendingUnitVariants,
				unwindOut: b:canUnwindCallees, nonEscOut: b:nonEscapingFnParams,
				overriddenMethods: b:overriddenMethods, fnNamesOut: fnNamesOut,
				skipFnDecls: b:useIrSliceCache
			);
		}
		if { savedAnon < 0 } then { return false; }
		if { b:useIrSliceCache } then {
			each irFns { (IrFunction is irf)
				if { !seenFns:has(key: irf:name) } then {
					seenFns:set(key: irf:name, value: true);
					b:mod:addFunction(fn: irf);
				}
			}
			b:cachedIrSliceCount: b:cachedIrSliceCount + 1;
		}
		if { savedAnon > b:anonCounter } then { b:anonCounter: savedAnon; }
		each objPaths { (String is op2) b:cachedLibObjPaths:push(item: op2); }
		return true;
	}

	local Function of String is heldGlobalOwner(String is globalName){
		local String is rest: '';
		if { globalName:startsWith(prefix: '.held_val.') } then {
			rest: globalName:substring(start: 10, end: globalName:length());
		} else if { globalName:startsWith(prefix: '.held_init.') } then {
			rest: globalName:substring(start: 11, end: globalName:length());
		} else {
			return '';
		}
		local Int is dot: rest:indexOf(search: '.', default: -1);
		if { dot <= 0 } then { return ''; }
		return rest:substring(start: 0, end: dot);
	}

	local Function is collectSliceExtraStructs(LibCacheSlice is slice, Map of Boolean is sliceStructNames){
		local Map of Boolean is seenSt: Map();
		local [String] is queue: [];
		local Function is enqueueSt: local Function(String is sn){
			if { sn != '' && !seenSt:has(key: sn) } then {
				seenSt:set(key: sn, value: true);
				queue:push(item: sn);
			}
		};
		each b:mod:structs { (IrStruct is ms)
			local Boolean is matchSt: sliceStructNames:has(key: ms:name);
			if { !matchSt } then {
				each ms:baseNames { (String is bn)
					if { sliceStructNames:has(key: bn) && ms:name:startsWith(prefix: "{{bn}}_") } then {
						matchSt: true;
					}
				}
			}
			if { matchSt } then {
				enqueueSt(sn: ms:name);
			}
		}
		each slice:unitVariants { (String is uv)
			enqueueSt(sn: uv);
		}
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is curName: queue:get(index: qi);
			qi++;
			local IrStruct is st: b:mod:findStruct(name: curName);
			if { st:name != '' } then {
				slice:extraStructs:push(item: st);
				each st:baseNames { (String is bn2)
					enqueueSt(sn: bn2);
				}
				each st:itableKeys { (String is itk)
					enqueueSt(sn: itk);
				}
			}
		}
	}

	local Function is emitLibTierSlice(
		String is tierName,
		String is tierKey,
		[String] is tierPaths,
		[ClassInfo] is tierClasses,
		String is entryClass,
		Map of Boolean is reachableClassMethods,
		Map of Boolean is seenFns
	){
		local LibCacheSlice is slice: (
			name: tierName,
			cacheKey: tierKey,
			startStr: b:mod:stringLiterals:length(),
			startGlob: b:mod:globalNames:length(),
			startVis: b:mod:visitDestroyFns:length(),
			startSt: b:mod:structs:length(),
			sourcePaths: tierPaths
		);
		local Int is startFn: b:mod:functions:length();
		local Int is startUv: b:pendingUnitVariants:length();
		local Int is startLinkLib: b:mod:linkLibs:length();
		local Int is startLinkFw: b:mod:linkFrameworks:length();
		local Map of Boolean is sliceStructNames: Map();
		each tierClasses { (ClassInfo is cls)
			local String is sname: b:irStructNameForClass(cls: cls);
			if { sname != '' } then {
				sliceStructNames:set(key: sname, value: true);
			}
			b:emitClassMembersAndHelpers(
				cls: cls, entryClass: entryClass, reachableClassMethods: reachableClassMethods,
				seenFns: seenFns, skipSpecGenMethods: !cls:isSpecializedGeneric
			);
		}
		b:isUnmanagedClass: false;
		if { sliceStructNames:keys():length() > 0 } then {
			range 0 slice:startGlob { (Int is gi)
				local String is gName: b:mod:globalNames:get(index: gi);
				local String is ownerSt: heldGlobalOwner(globalName: gName);
				if { ownerSt != '' && sliceStructNames:has(key: ownerSt) } then {
					slice:extraGlobalIndices:push(item: gi);
				}
			}
		}
		range startFn b:mod:functions:length() { (Int is fi)
			local IrFunction is fn: b:mod:functions:get(index: fi);
			local Boolean is isSharedThunk: fn:name:startsWith(prefix: '__ctor_ref_')
				|| fn:name:startsWith(prefix: '__held_ref_')
				|| fn:name:startsWith(prefix: '__bound_def_');
			if { !isSharedThunk } then {
				slice:fnsList:push(item: fn);
				slice:fnNames:set(key: fn:name, value: true);
				b:pendingLibFnNames:set(key: fn:name, value: true);
				if { b:canUnwindCallees:has(key: fn:name) } then {
					slice:unwindCallees:push(item: fn:name);
					local String is uks: b:unwindKindsByFn:get(key: fn:name, default: '*');
					slice:unwindSummaries:push(item: "{{fn:name}}={{uks}}");
				}
			}
		}
		local Array of String is neKeys: b:nonEscapingFnParams:keys();
		Sort:sortStrings(values: neKeys);
		each neKeys { (String is nek)
			local Int is sep: nek:indexOf(search: '#', default: -1);
			if { sep < 0 } then { sep: nek:indexOf(search: '@', default: -1); }
			if { sep > 0 && slice:fnNames:has(key: nek:substring(start: 0, end: sep)) } then {
				slice:nonEscParams:push(item: nek);
			}
		}
		range startUv b:pendingUnitVariants:length() { (Int is uvi) slice:unitVariants:push(item: b:pendingUnitVariants:get(index: uvi)); }
		if { sliceStructNames:keys():length() > 0 || slice:unitVariants:length() > 0 } then {
			collectSliceExtraStructs(slice: slice, sliceStructNames: sliceStructNames);
		}
		range startLinkLib b:mod:linkLibs:length() { (Int is lli) slice:linkLibs:push(item: b:mod:linkLibs:get(index: lli)); }
		range startLinkFw b:mod:linkFrameworks:length() { (Int is lfi) slice:linkFrameworks:push(item: b:mod:linkFrameworks:get(index: lfi)); }
		slice:endStr: b:mod:stringLiterals:length();
		slice:endGlob: b:mod:globalNames:length();
		slice:endVis: b:mod:visitDestroyFns:length();
		slice:endSt: b:mod:structs:length();
		slice:savedAnon: b:anonCounter;
		if { slice:fnsList:length() > 0 } then {
			b:pendingLibSlices:push(item: slice);
		}
	}

	local Function of Boolean is finalizeOneSlice(
		LibCacheSlice is slice,
		Map of IrFunction is specFnByName
	){
		local Map of Boolean is seenUvRef: Map();
		each slice:unitVariants { (String is exUv) seenUvRef:set(key: exUv, value: true); }
		local Map of Boolean is seenSpecDep: Map();
		local Map of Boolean is seenExtCallee: Map();
		local String is selfDepPrefix: "{{slice:name}}\t";
		local Map of Boolean is seenExtraSt: Map();
		each slice:extraStructs { (IrStruct is es0) seenExtraSt:set(key: es0:name, value: true); }
		local [IrStruct] is deferredTypenameStructs: [];
		local [Boolean] is hasUncachedSpecRef: [false];
		local [IrFunction] is scanQueue: [];
		local Map of Boolean is scannedFns: Map();
		each slice:fnsList { (IrFunction is sf0)
			scanQueue:push(item: sf0);
			scannedFns:set(key: sf0:name, value: true);
		}
		local Int is sqi: 0;
		while { sqi < scanQueue:length() } {
			local IrFunction is sfn: scanQueue:get(index: sqi);
			sqi++;
			each sfn:blocks { (IrBlock is sblk)
				each sblk:insts { (IrInst is sinst)
					match sinst when [
						IrInst:AllocObj: local Function(String is _d, String is sn, String is df){
							addSpecStructIfNeeded(slice: slice, seenExtraSt: seenExtraSt, sn: sn);
							enqueueSpecFnRef(
								rawSym: df, fromStruct: false, slice: slice, selfDepPrefix: selfDepPrefix,
								seenExtCallee: seenExtCallee, fnToSpecSliceDep: fnToSpecSliceDep, seenSpecDep: seenSpecDep,
								specFnByName: specFnByName, hasUncachedSpecRef: hasUncachedSpecRef,
								scannedFns: scannedFns, scanQueue: scanQueue
							);
						},
						IrInst:AllocaStruct: local Function(String is _s, String is sn){
							addSpecStructIfNeeded(slice: slice, seenExtraSt: seenExtraSt, sn: sn);
						},
						IrInst:InitStackObj: local Function(String is _d, String is sn){
							addSpecStructIfNeeded(slice: slice, seenExtraSt: seenExtraSt, sn: sn);
						},
						IrInst:FieldPtr: local Function(String is _d, String is _op, String is sn, Int is _fi){
							addSpecStructIfNeeded(slice: slice, seenExtraSt: seenExtraSt, sn: sn);
						},
						IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is callArgs){
							if { callee:endsWith(suffix: '__singleton') && callee:length() > 11 } then {
								local String is uvs: callee:substring(start: 0, end: callee:length() - 11);
								if { !seenUvRef:has(key: uvs) } then {
									seenUvRef:set(key: uvs, value: true);
									slice:unitVariants:push(item: uvs);
								}
								addAnyStructIfNeeded(slice: slice, seenExtraSt: seenExtraSt, sn: uvs);
							}
							each callArgs { (String is ca)
								addTypenameStructIfNeeded(outStructs: deferredTypenameStructs, seenExtraSt: seenExtraSt, rawSym: ca);
							}
							enqueueSpecFnRef(
								rawSym: callee, fromStruct: false, slice: slice, selfDepPrefix: selfDepPrefix,
								seenExtCallee: seenExtCallee, fnToSpecSliceDep: fnToSpecSliceDep, seenSpecDep: seenSpecDep,
								specFnByName: specFnByName, hasUncachedSpecRef: hasUncachedSpecRef,
								scannedFns: scannedFns, scanQueue: scanQueue
							);
						},
						IrInst:IrCallVariadic: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _ft, [IrType] is _at, [String] is _a){
							enqueueSpecFnRef(
								rawSym: callee, fromStruct: false, slice: slice, selfDepPrefix: selfDepPrefix,
								seenExtCallee: seenExtCallee, fnToSpecSliceDep: fnToSpecSliceDep, seenSpecDep: seenSpecDep,
								specFnByName: specFnByName, hasUncachedSpecRef: hasUncachedSpecRef,
								scannedFns: scannedFns, scanQueue: scanQueue
							);
						},
						IrInst:GlobalAddr: local Function(String is _d, String is gn){
							addTypenameStructIfNeeded(outStructs: deferredTypenameStructs, seenExtraSt: seenExtraSt, rawSym: gn);
							enqueueSpecFnRef(
								rawSym: gn, fromStruct: false, slice: slice, selfDepPrefix: selfDepPrefix,
								seenExtCallee: seenExtCallee, fnToSpecSliceDep: fnToSpecSliceDep, seenSpecDep: seenSpecDep,
								specFnByName: specFnByName, hasUncachedSpecRef: hasUncachedSpecRef,
								scannedFns: scannedFns, scanQueue: scanQueue
							);
						},
						else: {}
					]
				}
			}
		}
		scanSliceStructRefs(slice: slice, enqueueFn: local Function(String is s, Boolean is isEnvStruct){
			enqueueSpecFnRef(
				rawSym: s, fromStruct: !isEnvStruct, slice: slice, selfDepPrefix: selfDepPrefix,
				seenExtCallee: seenExtCallee, fnToSpecSliceDep: fnToSpecSliceDep, seenSpecDep: seenSpecDep,
				specFnByName: specFnByName, hasUncachedSpecRef: hasUncachedSpecRef,
				scannedFns: scannedFns, scanQueue: scanQueue
			);
		});
		each deferredTypenameStructs { (IrStruct is ts)
			slice:extraStructs:push(item: ts);
		}
		return !hasUncachedSpecRef:get(index: 0);
	}

	local Function is addAnyStructIfNeeded(LibCacheSlice is slice, Map of Boolean is seenExtraSt, String is sn){
		if { sn == '' || seenExtraSt:has(key: sn) } then { return; }
		local IrStruct is sst: b:mod:findStruct(name: sn);
		if { sst:name != '' } then {
			seenExtraSt:set(key: sn, value: true);
			slice:extraStructs:push(item: sst);
		}
	}

	local Function is addTypenameStructIfNeeded([IrStruct] is outStructs, Map of Boolean is seenExtraSt, String is rawSym){
		if { rawSym == '' } then { return; }
		local String is sym: if({ rawSym:startsWith(prefix: '@') }, { rawSym:substring(start: 1, end: rawSym:length()) }, { rawSym });
		if { sym:startsWith(prefix: '.typename.') && sym:length() > 10 } then {
			local String is sn: sym:substring(start: 10, end: sym:length());
			if { sn != '' && !seenExtraSt:has(key: sn) } then {
				local IrStruct is sst: b:mod:findStruct(name: sn);
				if { sst:name != '' } then {
					seenExtraSt:set(key: sn, value: true);
					outStructs:push(item: sst);
				}
			}
		}
	}

	local Function is addSpecStructIfNeeded(LibCacheSlice is slice, Map of Boolean is seenExtraSt, String is sn){
		if { sn == '' || seenExtraSt:has(key: sn) || !(b:specBaseMap:has(key: sn) || sn:startsWith(prefix: '__env_')) } then { return; }
		addAnyStructIfNeeded(slice: slice, seenExtraSt: seenExtraSt, sn: sn);
	}

	local Function is enqueueSpecFnRef(
		String is rawSym, Boolean is fromStruct, LibCacheSlice is slice, String is selfDepPrefix,
		Map of Boolean is seenExtCallee, Map of String is fnToSpecSliceDep, Map of Boolean is seenSpecDep,
		Map of IrFunction is specFnByName, [Boolean] is hasUncachedSpecRef,
		Map of Boolean is scannedFns, [IrFunction] is scanQueue
	){
		if { rawSym == '' } then { return; }
		local String is sym: if({ rawSym:startsWith(prefix: '@') }, { rawSym:substring(start: 1, end: rawSym:length()) }, { rawSym });
		if { sym == '' } then { return; }
		local Boolean is isRuntimeSym: sym:startsWith(prefix: 'spec_rt_') || sym:startsWith(prefix: 'spec_pool_')
			|| sym == 'spec_claim_pool' || sym:startsWith(prefix: 'spec_str_') || sym:startsWith(prefix: 'spec_mem_')
			|| sym:startsWith(prefix: 'spec_arr_') || sym:startsWith(prefix: 'spec_map_') || sym:startsWith(prefix: 'spec_arc_')
			|| sym:startsWith(prefix: 'llvm.') || sym:startsWith(prefix: '__spec_') || sym:startsWith(prefix: '.');
		if { !isRuntimeSym && !slice:fnNames:has(key: sym) && !seenExtCallee:has(key: sym) } then {
			seenExtCallee:set(key: sym, value: true);
			slice:extCallees:push(item: sym);
		}
		if { fnToSpecSliceDep:has(key: sym) } then {
			local String is depRec: fnToSpecSliceDep:get(key: sym, default: '');
			if { depRec != '' && !depRec:startsWith(prefix: selfDepPrefix) && !seenSpecDep:has(key: depRec) } then {
				seenSpecDep:set(key: depRec, value: true);
				slice:specDeps:push(item: depRec);
			}
			return;
		}
		if { !slice:fnNames:has(key: sym) && uncachedDefinedFns:has(key: sym) } then {
			hasUncachedSpecRef:set(index: 0, item: true);
			return;
		}
		if { !slice:fnNames:has(key: sym) && specFnByName:has(key: sym) } then {
			if { fromStruct } then {
				hasUncachedSpecRef:set(index: 0, item: true);
			}
			if { !scannedFns:has(key: sym) } then {
				scannedFns:set(key: sym, value: true);
				scanQueue:push(item: specFnByName:get(key: sym, default: IrFunction()));
			}
		}
	}

	local Function is scanSliceStructRefs(LibCacheSlice is slice, Function(String, Boolean) is enqueueFn){
		local [IrStruct] is sliceStructs: [];
		range slice:startSt slice:endSt { (Int is ssti) sliceStructs:push(item: b:mod:structs:get(index: ssti)); }
		each slice:extraStructs { (IrStruct is exst) sliceStructs:push(item: exst); }
		each sliceStructs { (IrStruct is sst0)
			local Boolean is isEnv: sst0:name:startsWith(prefix: '__env_');
			if { sst0:constructFn != '' && sst0:constructFn != 'null' } then { enqueueFn(sst0:constructFn, isEnv); }
			if { sst0:destroyFn != '' && sst0:destroyFn != 'null' } then { enqueueFn(sst0:destroyFn, isEnv); }
			if { sst0:visitFn != '' && sst0:visitFn != 'null' } then { enqueueFn(sst0:visitFn, isEnv); }
			each sst0:vtableFns { (String is vf)
				if { vf != '' && vf != 'null' } then { enqueueFn(vf, isEnv); }
			}
			each sst0:itableFns { ([String] is irow)
				each irow { (String is ifn)
					if { ifn != '' && ifn != 'null' && !ifn:startsWith(prefix: '__field__:') } then { enqueueFn(ifn, isEnv); }
				}
			}
			each sst0:metaMethodFns { (String is mf)
				if { mf != '' && mf != 'null' } then { enqueueFn(mf, isEnv); }
			}
			each sst0:heldGetters { (String is hg)
				if { hg != '' && hg != 'null' } then { enqueueFn(hg, isEnv); }
			}
		}
	}

	local Function of Boolean is isSharedSyntheticThunk(String is fnName){
		return fnName:startsWith(prefix: '__ctor_ref_') || fnName:startsWith(prefix: '__held_ref_')
			|| fnName:startsWith(prefix: '__bound_def_')
			|| fnName == 'SpecUnion__destroy' || fnName == 'SpecUnion__visit'
			|| fnName == '__bound_self_destroy' || fnName == '__bound_self_visit';
	}

	local Function is finalizePendingLibSlices(){
		if { b:pendingLibSlices:length() == 0 } then { return; }
		local Map of IrFunction is specFnByName: Map();
		uncachedDefinedFns: Map();
		each b:mod:functions { (IrFunction is mf0)
			if { !mf0:isExternal } then {
				if { mf0:isSpecializedGeneric } then {
					specFnByName:set(key: mf0:name, value: mf0);
				} else if { !fnToSpecSliceDep:has(key: mf0:name) && !isSharedSyntheticThunk(fnName: mf0:name) } then {
					uncachedDefinedFns:set(key: mf0:name, value: true);
				}
			}
		}
		local [LibCacheSlice] is activeSlices: b:pendingLibSlices;
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			local [LibCacheSlice] is nextSlices: [];
			each activeSlices { (LibCacheSlice is slice)
				slice:specDeps: [];
				slice:extCallees: [];
				if { finalizeOneSlice(slice: slice, specFnByName: specFnByName) } then {
					nextSlices:push(item: slice);
				} else {
					changed: true;
					each slice:fnsList { (IrFunction is droppedFn)
						fnToSpecSliceDep:remove(key: droppedFn:name);
						uncachedDefinedFns:set(key: droppedFn:name, value: true);
					}
				}
			}
			activeSlices: nextSlices;
		}
		b:pendingLibSlices: activeSlices;
		local Map of Boolean is keptFnNames: Map();
		each activeSlices { (LibCacheSlice is ksl)
			each ksl:fnsList { (IrFunction is kfn)
				keptFnNames:set(key: kfn:name, value: true);
			}
		}
		b:pendingLibFnNames: keptFnNames;
	}

	local Function of String is merkleSpecLayoutHash(String is sName, ClassInfo is headCls, [Type] is tArgs){
		return LibCachePolicy:specMerkleLayoutHash(
			sName: sName,
			tplNs: headCls:namespaceJoined(),
			tArgs: tArgs,
			libDirPrefixes: b:libTierPrefixes,
			hashNs: local Function of String(String is ns){ return b:merkleHasher:hashForNamespace(ns: ns); },
			resolveArgClass: local Function of ClassInfo(String is tName){
				if { b:clsMap:has(key: tName) } then {
					return b:clsMap:get(key: tName, default: ClassInfo:EMPTY);
				}
				return ClassInfo:EMPTY;
			}
		);
	}

	local Function is emitSpecSlices(
		String is dir,
		[ClassInfo] is deferredSpecClasses,
		[ClassInfo] is rawClasses,
		ClassAbiHash is abiHasher,
		[Boolean] is abiPreparedRef,
		[ClassInfo] is uncachedDeferred,
		String is entryClass,
		Map of Boolean is reachableClassMethods,
		Map of Boolean is seenFns
	){
		local Map of [ClassInfo] is specGroupsByName: Map();
		local Array of String is specSliceNames: Array();
		each deferredSpecClasses { (ClassInfo is dsCls)
			if { isCacheableSpecClass(cls: dsCls) } then {
				local String is sName: LibCachePolicy:specSliceNameForClass(cls: dsCls);
				if { !specGroupsByName:has(key: sName) } then {
					specGroupsByName:set(key: sName, value: []);
					specSliceNames:add(item: sName);
				}
				specGroupsByName:get(key: sName, default: []):push(item: dsCls);
			} else {
				uncachedDeferred:push(item: dsCls);
			}
		}
		Sort:sortStrings(values: specSliceNames);
		local String is colSuffix: b:libColSuffix;
		each specSliceNames { (String is sName)
			local [ClassInfo] is sGroup: specGroupsByName:get(key: sName, default: []);
			if { sGroup:length() > 0 } then {
				local ClassInfo is headCls: sGroup:get(index: 0);
				each sGroup { (ClassInfo is cand)
					if { cand:outerName == '' } then { headCls: cand; }
				}
				local String is lookupName: if({ b:specClassArgsMap:has(key: headCls:name) }, { headCls:name }, { headCls:outerName });
				local String is baseTpl: b:specBaseMap:get(key: lookupName, default: '');
				local [Type] is tArgs: b:specClassArgsMap:get(key: lookupName, default: []);
				local String is sLayout: merkleSpecLayoutHash(sName: sName, headCls: headCls, tArgs: tArgs);
				if { sLayout != '' && colSuffix != '' } then {
					sLayout: "{{sLayout}}{{colSuffix}}";
				}
				if { sLayout == '' } then {
					if { !abiPreparedRef:get(index: 0) } then {
						abiHasher:prepare(classes: rawClasses);
						abiPreparedRef:set(index: 0, item: true);
					}
					sLayout: abiHasher:hashSpecializedClass(
						clsName: sName, specCls: headCls, baseTemplateName: baseTpl, typeArgs: tArgs
					);
				}
				local String is cleanTplPath: LibCachePolicy:normPath(rawPath: headCls:sourceFile);
				local [String] is sPaths: [cleanTplPath];
				local String is sKey: PackageCacheKey:computePackageKey(
					compilerId: b:libCacheCompilerId, flagsKey: b:libCacheFlags,
					pkgName: sName, sourcePaths: sPaths, layoutHash: sLayout
				);
				local Boolean is merkleSpecKeyed: sLayout:startsWith(prefix: 'nsm-spec:');
				local String is depRec: SpecDepRecord(
					depName: sName, depKey: sKey,
					tplPath: if({ merkleSpecKeyed }, { '' }, { cleanTplPath }),
					tplSha: if({ merkleSpecKeyed }, { '' }, { fileShaCached(path: cleanTplPath) })
				):encode();
				local Boolean is alreadyActive: activeSpecSliceKey:has(key: sName) && activeSpecSliceKey:get(key: sName, default: '') == sKey;
				if { !alreadyActive } then {
					activeSpecSliceKey:set(key: sName, value: sKey);
					loadOrEmitSpecSlice(
						dir: dir, sName: sName, sKey: sKey, sPaths: sPaths, sGroup: sGroup, depRec: depRec,
						entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns,
						loadedSpecSliceIds: loadedSpecSliceIds, fnToSpecSliceDep: fnToSpecSliceDep
					);
				}
			}
		}
	}

	local Function is loadOrEmitSpecSlice(
		String is dir, String is sName, String is sKey, [String] is sPaths, [ClassInfo] is sGroup, String is depRec,
		String is entryClass, Map of Boolean is reachableClassMethods, Map of Boolean is seenFns,
		Map of Boolean is loadedSpecSliceIds, Map of String is fnToSpecSliceDep
	){
		local [String] is decodedSpecFns: [];
		local Boolean is sHit: tryLoadLibTierCache(
			dir: dir, tierName: sName, tierKey: sKey, seenFns: seenFns, fnNamesOut: decodedSpecFns
		);
		if { sHit } then {
			loadedSpecSliceIds:set(key: "{{sName}}_{{sKey}}", value: true);
			each decodedSpecFns { (String is dfn) fnToSpecSliceDep:set(key: dfn, value: depRec); }
		} else {
			local Int is sliceStart: b:pendingLibSlices:length();
			emitLibTierSlice(
				tierName: sName, tierKey: sKey, tierPaths: sPaths, tierClasses: sGroup,
				entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns
			);
			if { b:pendingLibSlices:length() > sliceStart } then {
				local LibCacheSlice is emittedSlice: b:pendingLibSlices:get(index: b:pendingLibSlices:length() - 1);
				each emittedSlice:fnsList { (IrFunction is efn)
					fnToSpecSliceDep:set(key: efn:name, value: depRec);
				}
			}
		}
	}

	local Function is loadOrEmitClassSlice(
		String is dir, String is sliceName, String is cKey, [String] is cPaths, [ClassInfo] is cGroup,
		String is entryClass, Map of Boolean is reachableClassMethods, Map of Boolean is seenFns
	){
		local String is depId: "{{sliceName}}_{{cKey}}";
		if { loadedSpecSliceIds:has(key: depId) } then { return; }
		local String is depRec: SpecDepRecord(
			depName: sliceName, depKey: cKey, tplPath: '', tplSha: ''
		):encode();
		activeSpecSliceKey:set(key: sliceName, value: cKey);
		local [String] is decodedClsFns: [];
		local Boolean is hit: tryLoadLibTierCache(
			dir: dir, tierName: sliceName, tierKey: cKey, seenFns: seenFns, fnNamesOut: decodedClsFns
		);
		if { hit } then {
			loadedSpecSliceIds:set(key: depId, value: true);
			each decodedClsFns { (String is dfn) fnToSpecSliceDep:set(key: dfn, value: depRec); }
			return;
		}
		local Int is sliceStart: b:pendingLibSlices:length();
		emitLibTierSlice(
			tierName: sliceName, tierKey: cKey, tierPaths: cPaths, tierClasses: cGroup,
			entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns
		);
		if { b:pendingLibSlices:length() > sliceStart } then {
			local LibCacheSlice is addedSlice: b:pendingLibSlices:get(index: b:pendingLibSlices:length() - 1);
			each addedSlice:fnsList { (IrFunction is cfn) fnToSpecSliceDep:set(key: cfn:name, value: depRec); }
		}
	}

	local Function is emitClassSlices(
		String is dir,
		Array of String is clsKeys,
		Map of [ClassInfo] is classesByKey,
		Map of [String] is pathsByKey,
		[ClassInfo] is rawClasses,
		ClassAbiHash is abiHasher,
		[Boolean] is abiPreparedRef,
		String is entryClass,
		Map of Boolean is reachableClassMethods,
		Map of Boolean is seenFns
	){
		Sort:sortStrings(values: clsKeys);
		local String is colSuffix: b:libColSuffix;
		each clsKeys { (String is cName)
			local [ClassInfo] is cGroup: classesByKey:get(key: cName, default: []);
			local [String] is cPaths: pathsByKey:get(key: cName, default: []);
			if { cPaths:length() > 0 } then {
				local String is sliceName: "cls_{{cName}}";
				local String is cKey: b:precomputedLibKeys:get(key: sliceName, default: '');
				if { cKey == '' } then {
					local String is ns: if({ cGroup:length() > 0 }, { cGroup:get(index: 0):namespaceJoined() }, { '' });
					local String is mHash: b:merkleHasher:hashForNamespace(ns: ns);
					local String is layout: '';
					if { mHash != '' } then {
						layout: "nsm:{{mHash}}{{colSuffix}}";
					} else {
						if { !abiPreparedRef:get(index: 0) } then {
							abiHasher:prepare(classes: rawClasses);
							abiPreparedRef:set(index: 0, item: true);
						}
						layout: abiHasher:hashClassGroup(clsName: sliceName, clsGroup: cGroup);
					}
					cKey: PackageCacheKey:computePackageKey(
						compilerId: b:libCacheCompilerId, flagsKey: b:libCacheFlags,
						pkgName: sliceName, sourcePaths: cPaths,
						layoutHash: layout
					);
				}
				loadOrEmitClassSlice(
					dir: dir, sliceName: sliceName, cKey: cKey, cPaths: cPaths, cGroup: cGroup,
					entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns
				);
			}
		}
	}

	local Function is preDecodePreloadedMeta(){
		preDecodedMeta: Map();
		if { b:threads <= 1 } then { return; }
		local Array of String is keys: b:preloadedMetaBySlice:keys();
		local String is irDir: if({ b:useIrSliceCache }, { PackageCacheKey:irCacheDir() }, { '' });
		local >>DecodedLibMeta<< is jobQ: ();
		local Int is nJobs: 0;
		local Map of Boolean is queuedDepIds: Map();
		each keys { (String is k)
			local LibMetaSummary is sum: b:preloadedMetaBySlice:get(key: k, default: LibMetaSummary());
			if { sum:metaRaw != '' } then {
				local String is kKey: b:precomputedLibKeys:get(key: k, default: '');
				local String is sp: if({ irDir != '' && kKey != '' }, { LibCachePolicy:irSlicePath(irDir: irDir, sliceName: k, cacheKey: kKey) }, { '' });
				jobQ:push(item: DecodedLibMeta(sliceName: k, rawMeta: sum:metaRaw, irSlicePath: sp));
				nJobs: nJobs + 1;
				if { kKey != '' } then { queuedDepIds:set(key: "{{k}}_{{kKey}}", value: true); }
			}
		}
		each b:depMetaById:keys() { (String is depId)
			if { !queuedDepIds:has(key: depId) } then {
				local LibMetaSummary is dsum: b:depMetaById:get(key: depId, default: LibMetaSummary());
				if { dsum:shardCount >= 1 && dsum:metaRaw != '' } then {
					local String is dp: if({ irDir != '' }, { "{{irDir}}/{{depId}}.specir" }, { '' });
					jobQ:push(item: DecodedLibMeta(sliceName: "__dep__:{{depId}}", rawMeta: dsum:metaRaw, irSlicePath: dp));
					nJobs: nJobs + 1;
				}
			}
		}
		if { nJobs < 8 } then { return; }
		local Int is nWorkers: if({ b:threads < nJobs }, { b:threads }, { nJobs });
		local >>DecodedLibMeta<< is resQ: ();
		ThreadScope:open(
			body: local Function(ThreadScope is scope){
				local Array of Task is tasks: Array();
				times nWorkers { (Int is _wi)
					local Task is tk: scope:spawn(task: local Function(){
						local IrBinaryCodec is localBc: ();
						local Boolean is running: true;
						while { running } {
							local DecodedLibMeta is job: ();
							local Boolean is got: jobQ:tryPop(local Function(DecodedLibMeta is v){ job: v; });
							if { !got || job:sliceName == '' } then {
								running: false;
							} else {
								local DecodedLibMeta is dm: localBc:parseStdlibMeta(data: job:rawMeta);
								dm:sliceName: job:sliceName;
								if { dm:valid && job:irSlicePath != '' && File:fileExists(path: job:irSlicePath) } then {
									local String is irRaw: File:fileReadResult(path: job:irSlicePath):unwrapOr(default: '');
									if { irRaw != '' } then {
										localBc:parseIrSlice(data: irRaw, fnsOut: dm:irSliceFns, stringsOut: dm:irSliceStrings);
									}
								}
								resQ:push(item: dm);
							}
						}
					});
					tasks:add(item: tk);
				}
				scope:awaitAll(group: tasks);
			},
			onError: local Function of Boolean(SpecError is _e){ return false; }
		);
		times nJobs { (Int is _ri)
			local DecodedLibMeta is dm2: ();
			local Boolean is got2: resQ:tryPop(local Function(DecodedLibMeta is v){ dm2: v; });
			if { got2 && dm2:valid && dm2:sliceName != '' } then {
				preDecodedMeta:set(key: dm2:sliceName, value: dm2);
			}
		}
	}

	Function is emitClassesWithLibCache(
		[ClassInfo] is allClasses,
		[ClassInfo] is rawClasses,
		String is entryClass,
		Map of Boolean is reachableClassMethods,
		Map of Boolean is seenFns
	){
		if { b:libCacheCompilerId == '' } then {
			each allClasses { (ClassInfo is cls)
				b:emitClassMembersAndHelpers(cls: cls, entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns);
			}
			return;
		}
		local String is dir: PackageCacheKey:irCacheDir();
		local [ClassInfo] is deferredSpecClasses: [];
		local [ClassInfo] is deferredAnonClasses: [];
		local Map of [ClassInfo] is classesByKey: Map();
		local Map of [String] is pathsByKey: Map();
		local Map of Map of Boolean is seenPathsByKey: Map();
		local Map of String is fileToClsKey: Map();
		local Array of String is clsKeys: Array();
		each allClasses { (ClassInfo is cls)
			if { libTierForClass(cls: cls) >= 0 } then {
				if { cls:isSpecializedGeneric } then {
					deferredSpecClasses:push(item: cls);
				} else if { cls:isAnonymous } then {
					deferredAnonClasses:push(item: cls);
				} else {
					local String is cName: LibCachePolicy:classKeyName(cls: cls);
					if { !classesByKey:has(key: cName) } then {
						classesByKey:set(key: cName, value: []);
						pathsByKey:set(key: cName, value: []);
						seenPathsByKey:set(key: cName, value: Map());
						clsKeys:add(item: cName);
					}
					classesByKey:get(key: cName, default: []):push(item: cls);
					if { cls:sourceFile != '' } then {
						if { !fileToClsKey:has(key: cls:sourceFile) } then {
							fileToClsKey:set(key: cls:sourceFile, value: cName);
						}
						local Map of Boolean is spm: seenPathsByKey:get(key: cName, default: Map());
						if { !spm:has(key: cls:sourceFile) } then {
							spm:set(key: cls:sourceFile, value: true);
							pathsByKey:get(key: cName, default: []):push(item: cls:sourceFile);
						}
					}
				}
			}
		}
		each deferredAnonClasses { (ClassInfo is aCls)
			local String is ownerKey: if({ aCls:outerName != '' }, { LibCachePolicy:classKeyName(cls: aCls) }, { fileToClsKey:get(key: aCls:sourceFile, default: '') });
			if { ownerKey != '' && classesByKey:has(key: ownerKey) } then {
				classesByKey:get(key: ownerKey, default: []):push(item: aCls);
			} else {
				deferredSpecClasses:push(item: aCls);
			}
		}
		local ClassAbiHash is abiHasher: ();
		local [Boolean] is abiPreparedRef: [false];
		activeSpecSliceKey: Map();
		fnToSpecSliceDep: Map();
		cachedFileSha: Map();
		loadedSpecSliceIds: Map();
		inProgressSpecSliceIds: Map();
		preDecodePreloadedMeta();
		local [ClassInfo] is uncachedDeferred: [];
		emitSpecSlices(
			dir: dir, deferredSpecClasses: deferredSpecClasses, rawClasses: rawClasses,
			abiHasher: abiHasher, abiPreparedRef: abiPreparedRef, uncachedDeferred: uncachedDeferred,
			entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns
		);
		emitClassSlices(
			dir: dir, clsKeys: clsKeys, classesByKey: classesByKey, pathsByKey: pathsByKey,
			rawClasses: rawClasses, abiHasher: abiHasher, abiPreparedRef: abiPreparedRef,
			entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns
		);
		each clsKeys { (String is ck)
			each classesByKey:get(key: ck, default: []) { (ClassInfo is cachedCls)
				if { cachedCls:hasGenericMethods } then {
					b:emitSpecializedMethodsForClass(cls: cachedCls, seenFns: seenFns);
				}
			}
		}
		each uncachedDeferred { (ClassInfo is dsCls)
			b:emitClassMembersAndHelpers(cls: dsCls, entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns);
		}
		each allClasses { (ClassInfo is cls)
			if { libTierForClass(cls: cls) < 0 } then {
				b:emitClassMembersAndHelpers(cls: cls, entryClass: entryClass, reachableClassMethods: reachableClassMethods, seenFns: seenFns);
			}
		}
		finalizePendingLibSlices();
	}
}
