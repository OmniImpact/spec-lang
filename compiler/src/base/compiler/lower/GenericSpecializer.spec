#! Package base:compiler:lower
#! Monomorphizes generic classes (`Class is C of T`, `Class is P of A to B`) and
#! generic methods into distinct concrete specializations per used type argument.

Class is GenericSpecializer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', GenericAstTransformer],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Parameter, Type, SemType, ClassBindings]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrBinaryCodec, LibCachePolicy, LibCacheVerifier, LibMetaSummary, NamespaceMerkleHasher, PackageCacheKey]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['base', 'iterator']
	];

	ClassBindings is bindings: ();
	Map of ClassInfo is templates: Map();
	Map of ClassInfo is templatesByFull: Map();
	Map of ClassInfo is allClassesByFull: Map();
	Map of Boolean is collidingTemplateNames: Map();
	ClassInfo is curOwnerClass: ClassInfo:EMPTY;
	Map of Boolean is seenClassNames: Map();
	Map of String is specKeyToMangled: Map();
	Map of String is specBaseMap: Map();
	## Templates whose BARE name appears in any emitted type spelling —
	## a receiver, a parameter, a field, a local. Their template copy is
	## still live code (no instantiation exists to serve those sites).
	Map of Boolean is bareTemplateUsed: Map();
	Map of ClassInfo is specClassMap: Map();
	Map of [Type] is specClassArgsMap: Map();
	Array of String is pendingBaseNames: Array();
	[[Type]] is pendingTypeArgs: [];
	Array of String is pendingMangledNames: Array();

	Map of Member is genericMethods: Map();
	Map of [String] is genericMethodTypeParams: Map();
	Map of ClassInfo is genericMethodOwners: Map();
	Map of String is specMethodKeyToName: Map();
	Array of String is pendingMethodOwners: Array();
	Array of String is pendingMethodNames: Array();
	[[Type]] is pendingMethodArgTypes: [];
	Array of String is pendingMethodMangled: Array();
	String is curOwnerClassName: '';
	Boolean is useLibCache: false;
	Boolean is useIrSliceCache: false;
	String is libCacheCompilerId: '';
	String is libCacheFlags: '';
	[String] is libTierPrefixes: [];
	NamespaceMerkleHasher is merkleHasher: ();
	Map of String is precomputedLibKeys: Map();
	Map of LibMetaSummary is preloadedMetaBySlice: Map();
	Map of LibMetaSummary is depMetaById: Map();
	local Map of SemType is semTypeCache: Map();
	local Map of ClassInfo is clsByBare: Map();
	local Map of ClassInfo is clsByQName: Map();
	local Map of Boolean is collidingBareNames: Map();
	local Map of Boolean is verifiedDeps: Map();
	local Map of String is shaCache: Map();
	local String is irCacheDir: '';
	String is colSuffix: '';
	Function([String]) is onNeedReparseFiles: local Function([String] is _paths){};
	local PackageCacheKey is pk: ();
	local IrBinaryCodec is bc: ();

	Function of SemType is cachedNamedSemType(String is name){
		if { name == '' } then { return SemTypes:EMPTY; }
		local SemType is hit: semTypeCache:get(key: name, default: SemTypes:EMPTY);
		if { !hit:isEmpty() } then { return hit; }
		local SemType is st: SemTypes:named(name: name);
		semTypeCache:set(key: name, value: st);
		return st;
	}

	Function of SemType is cachedSemType(Type is t){
		if { t:name == '' } then { return SemTypes:EMPTY; }
		if { t:params:length() == 0 && !t:hasFnParams } then {
			return :cachedNamedSemType(name: t:name);
		}
		return SemTypes:fromAstType(t: t);
	}

	Function of Type is makeType(String is name, [Type] is params){
		local Type is t: (name: name);
		t:params: params;
		return t;
	}

	Function of Type is cloneType(Type is t){
		local [Type] is cps: [];
		times t:params:length() { (Int is i)
			cps:push(item: :cloneType(t: t:params:get(index: i)));
		}
		local Type is out: :makeType(name: t:name, params: cps);
		out:kind: t:kind;
		if { t:hasFnParams } then {
			local [Type] is cfp: [];
			times t:fnParams:length() { (Int is fi)
				cfp:push(item: :cloneType(t: t:fnParams:get(index: fi)));
			}
			out:fnParams: cfp;
			out:hasFnParams: true;
		}
		return out;
	}

	Function of String is typeToSymbolSegment(Type is t){
		if { t:isReadOnly() && t:params:length() >= 1 } then {
			return "RO_{{typeToSymbolSegment(t: t:params:get(index: 0))}}";
		}
		if { t:isQueue() && t:params:length() >= 1 } then {
			return "Q_{{typeToSymbolSegment(t: t:params:get(index: 0))}}";
		}
		if { t:isAtomic() && t:params:length() >= 1 } then {
			return "AT_{{typeToSymbolSegment(t: t:params:get(index: 0))}}";
		}
		if { t:isLocked() && t:params:length() >= 1 } then {
			return "LK_{{typeToSymbolSegment(t: t:params:get(index: 0))}}";
		}
		local Array of String is parts: Array([if({ t:name == '|' }, { 'Union' }, { t:name })]);
		times t:params:length() { (Int is i)
			parts:add(item: typeToSymbolSegment(t: t:params:get(index: i)));
		}
		return parts:join(separator: '_');
	}

	local Function of String is specKeyFor(String is baseName, [Type] is typeArgs){
		local Array of String is parts: Array([baseName]);
		times typeArgs:length() { (Int is i)
			parts:add(item: :cachedSemType(t: typeArgs:get(index: i)):toKey());
		}
		return parts:join(separator: ':');
	}

	local Function of String is directUsingForOwner(ClassInfo is cls, String is bareName){
		return cls:directImportQualifiedFor(bareName: bareName);
	}

	local Function of String is templateCanonicalKey(ClassInfo is tpl){
		if { collidingTemplateNames:has(key: tpl:name) } then {
			return tpl:fullQualifiedName();
		}
		return tpl:name;
	}

	Function of String is resolveGenericMethodOwner(String is recvCls){
		if { recvCls == '' || recvCls:contains(needle: ':') } then {
			return recvCls;
		}
		if { curOwnerClass:name != '' } then {
			local String is impFull: directUsingForOwner(cls: curOwnerClass, bareName: recvCls);
			if { impFull != '' && allClassesByFull:has(key: impFull) } then {
				return impFull;
			}
			local String is curNs: curOwnerClass:namespaceJoined();
			if { curNs != '' } then {
				local String is sibFull: "{{curNs}}:{{recvCls}}";
				if { allClassesByFull:has(key: sibFull) } then {
					return sibFull;
				}
			}
		}
		return recvCls;
	}

	Function of String is resolveTemplateKey(String is name){
		if { name == '' } then { return ''; }
		if { name:contains(needle: ':') && templatesByFull:has(key: name) } then {
			return templateCanonicalKey(tpl: templatesByFull:get(key: name, default: ClassInfo:EMPTY));
		}
		if { curOwnerClass:name != '' } then {
			local String is impFull: directUsingForOwner(cls: curOwnerClass, bareName: name);
			if { impFull != '' } then {
				if { templatesByFull:has(key: impFull) } then {
					return templateCanonicalKey(tpl: templatesByFull:get(key: impFull, default: ClassInfo:EMPTY));
				}
				if { allClassesByFull:has(key: impFull) } then { return ''; }
			}
			local String is curNs: curOwnerClass:namespaceJoined();
			local String is sameFull: if({ curNs != '' }, { "{{curNs}}:{{name}}" }, { name });
			if { templatesByFull:has(key: sameFull) } then {
				return templateCanonicalKey(tpl: templatesByFull:get(key: sameFull, default: ClassInfo:EMPTY));
			}
			if { allClassesByFull:has(key: sameFull) } then { return ''; }
		}
		if { templates:has(key: name) } then {
			return templateCanonicalKey(tpl: templates:get(key: name, default: ClassInfo:EMPTY));
		}
		return '';
	}

	Function of ClassInfo is findTemplate(String is key){
		if { templatesByFull:has(key: key) } then {
			return templatesByFull:get(key: key, default: ClassInfo(name: '', baseClass: '', members: []));
		}
		return templates:get(key: key, default: ClassInfo(name: '', baseClass: '', members: []));
	}

	Function of String is templateManglePrefix(String is key){
		return key:replaceAll(search: ':', replacement: '_');
	}

	local Function of String is allocateMangledClassName(String is baseName, [Type] is typeArgs){
		local Array of String is parts: Array([baseName:replaceAll(search: ':', replacement: '_')]);
		times typeArgs:length() { (Int is i)
			parts:add(item: typeToSymbolSegment(t: typeArgs:get(index: i)));
		}
		local String is stem: parts:join(separator: '__');
		local String is cand: stem;
		local Int is suffix: 1;
		while { seenClassNames:has(key: cand) } {
			cand: "{{stem}}_{{suffix}}";
			suffix: suffix + 1;
		}
		seenClassNames:set(key: cand, value: true);
		return cand;
	}

	## Any is concrete: it is the lowest-level bare Object, and every
	## type — Function, Class, containers — is implemented on top of
	## it. A bare object derived of Any is valid, so `Map of String
	## to Any` instantiates exactly as any typed argument does.
	Function of Boolean is isConcreteType(Type is t, Map of Boolean is tplParams){
		local Boolean is isQualWrapper: t:isReadOnly() || t:isQueue() || t:isAtomic() || t:isLocked();
		if {
			t:name == '' || t:name == 'Void' || tplParams:has(key: t:name)
			|| (!isQualWrapper && t:name != '|' && !seenClassNames:has(key: t:name) && !templates:has(key: t:name))
		} then {
			return false;
		}
		local Int is i: 0;
		while { i < t:params:length() } {
			if { !:isConcreteType(t: t:params:get(index: i), tplParams: tplParams) } then {
				return false;
			}
			i++;
		}
		return true;
	}

	Function of Boolean is areAllConcreteTypes([Type] is types, Map of Boolean is tplParams){
		local Int is i: 0;
		while { i < types:length() } {
			if { !:isConcreteType(t: types:get(index: i), tplParams: tplParams) } then {
				return false;
			}
			i++;
		}
		return true;
	}

	Function of String is ensureSpecialized(String is baseName, [Type] is typeArgs){
		local String is key: :specKeyFor(baseName: baseName, typeArgs: typeArgs);
		if { specKeyToMangled:has(key: key) } then {
			return specKeyToMangled:get(key: key, default: baseName);
		}
		local String is mangled: :allocateMangledClassName(baseName: baseName, typeArgs: typeArgs);
		specKeyToMangled:set(key: key, value: mangled);
		specBaseMap:set(key: mangled, value: baseName);
		specClassArgsMap:set(key: mangled, value: typeArgs);
		pendingBaseNames:add(item: baseName);
		pendingTypeArgs:push(item: typeArgs);
		pendingMangledNames:add(item: mangled);
		return mangled;
	}

	Function of String is ensureSpecializedMethod(String is ownerClassName, String is methodName, [Type] is argTypes){
		local Array of String is keyParts: Array([ownerClassName, methodName]);
		local Array of String is symParts: Array();
		local [Type] is clonedArgs: [];
		times argTypes:length() { (Int is ai)
			local Type is at: argTypes:get(index: ai);
			keyParts:add(item: :cachedSemType(t: at):toKey());
			symParts:add(item: typeToSymbolSegment(t: at));
			clonedArgs:push(item: cloneType(t: at));
		}
		local String is key: keyParts:join(separator: ':');
		if { specMethodKeyToName:has(key: key) } then {
			return specMethodKeyToName:get(key: key, default: methodName);
		}
		local String is mangled: "{{methodName}}__{{symParts:join(separator: '_')}}";
		specMethodKeyToName:set(key: key, value: mangled);
		pendingMethodOwners:add(item: ownerClassName);
		pendingMethodNames:add(item: methodName);
		pendingMethodArgTypes:push(item: clonedArgs);
		pendingMethodMangled:add(item: mangled);
		return mangled;
	}

	local Function of Boolean is strListHas([String] is xs, String is target){
		local Int is idx: 0;
		while { idx < xs:length() } {
			if { xs:get(index: idx) == target } then { return true; }
			idx++;
		}
		return false;
	}

	local Function is collectUnboundTypeIdents(Type is t, ClassInfo is cls, Array of String is out){
		local Boolean is isUnbound: t:name != '' && t:name != '|' && t:name != ':field'
			&& !t:isReadOnly() && !t:isQueue() && !t:isAtomic() && !t:isLocked()
			&& !seenClassNames:has(key: t:name) && !strListHas(xs: cls:typeParams, target: t:name)
			&& out:indexOf(search: t:name, default: -1) < 0;
		if { isUnbound } then {
			out:add(item: t:name);
		}
		times t:params:length() { (Int is i)
			:collectUnboundTypeIdents(t: t:params:get(index: i), cls: cls, out: out);
		}
		if { t:hasFnParams } then {
			times t:fnParams:length() { (Int is fi)
				:collectUnboundTypeIdents(t: t:fnParams:get(index: fi), cls: cls, out: out);
			}
		}
	}

	local Function of [String] is detectMethodTypeParams(Member is m, ClassInfo is cls){
		local [String] is result: [];
		times m:explicitTypeParams:length() { (Int is ei)
			local String is ep: m:explicitTypeParams:get(index: ei);
			if { ep != '' && !strListHas(xs: result, target: ep) } then {
				result:push(item: ep);
			}
		}
		local Map of Int is paramCounts: Map();
		local [String] is order: [];
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			local Array of String is idents: Array();
			:collectUnboundTypeIdents(t: p:paramType, cls: cls, out: idents);
			times idents:length() { (Int is ii)
				local String is id: idents:get(index: ii, default: '');
				if { !paramCounts:has(key: id) } then { order:push(item: id); }
				paramCounts:set(key: id, value: paramCounts:get(key: id, default: 0) + 1);
			}
		}
		local Array of String is retIdents: Array();
		:collectUnboundTypeIdents(t: m:memberType, cls: cls, out: retIdents);
		local Int is ki: 0;
		while { ki < order:length() } {
			local String is id: order:get(index: ki);
			local Int is cnt: paramCounts:get(key: id, default: 0);
			if { (cnt >= 2 || retIdents:indexOf(search: id, default: -1) >= 0) && !strListHas(xs: result, target: id) } then {
				result:push(item: id);
			}
			ki++;
		}
		return result;
	}

	local Function is seedBuiltinClassNames(){
		local [String] is builtins: [
			'Int', 'Int8', 'Int16', 'Int32', 'Int128', 'ISize',
			'Float', 'Float32', 'Boolean', 'String', 'Str', 'Byte',
			'UInt8', 'UInt16', 'UInt32', 'UInt64', 'UInt128', 'USize', 'Rune',
			'RawPtr', 'Void', 'Any', 'Function', 'Array', 'List', 'Map', 'Table',
			'Class', 'Object', 'Partial', 'Interface', 'Enum', 'Stringable', 'Loadable'
		];
		times builtins:length() { (Int is bi)
			seenClassNames:set(key: builtins:get(index: bi), value: true);
		}
	}

	local Function is registerGenericMethod(ClassInfo is cls, Member is m, [String] is mtps){
		cls:hasGenericMethods: true;
		local String is gmKey: "{{cls:name}}:{{m:name}}";
		genericMethods:set(key: gmKey, value: m);
		genericMethodTypeParams:set(key: gmKey, value: mtps);
		genericMethodOwners:set(key: gmKey, value: cls);
		local String is qCls: cls:qualifiedName();
		if { qCls != cls:name } then {
			local String is qKey: "{{qCls}}:{{m:name}}";
			genericMethods:set(key: qKey, value: m);
			genericMethodTypeParams:set(key: qKey, value: mtps);
			genericMethodOwners:set(key: qKey, value: cls);
		}
		local String is fullCls: cls:fullQualifiedName();
		if { fullCls != cls:name && fullCls != qCls } then {
			local String is fullKey: "{{fullCls}}:{{m:name}}";
			genericMethods:set(key: fullKey, value: m);
			genericMethodTypeParams:set(key: fullKey, value: mtps);
			genericMethodOwners:set(key: fullKey, value: cls);
		}
	}

	local Function is extractGenericMethodsFromClass(ClassInfo is cls){
		if { bindings:isSysinternal(cls: cls) } then { return; }
		local [Member] is kept: [];
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && !m:isSpecializedGeneric } then {
				local [String] is mtps: detectMethodTypeParams(m: m, cls: cls);
				if { mtps:length() > 0 } then {
					registerGenericMethod(cls: cls, m: m, mtps: mtps);
				} else {
					kept:push(item: m);
				}
			} else {
				kept:push(item: m);
			}
		}
		cls:members: kept;
	}

	local Function is discoverGenericMethodTemplates([ClassInfo] is allClasses){
		local Int is ci: 0;
		while { ci < allClasses:length() } {
			extractGenericMethodsFromClass(cls: allClasses:get(index: ci));
			ci++;
		}
	}

	local Function is enqueueNestedSpecClasses(ClassInfo is specCls, ProgramNode is program, [ClassInfo] is allClasses){
		local [ClassInfo] is nestedQueue: [];
		times specCls:members:length() { (Int is nqi)
			local Member is qm: specCls:members:get(index: nqi);
			if { qm:kind == MemberKind:CLASS } then {
				nestedQueue:push(item: qm:nestedClass);
			}
		}
		while { nestedQueue:length() > 0 } {
			local ClassInfo is nq: nestedQueue:pop();
			nq:setOuterNamespace(ns: specCls:namespaceJoined());
			allClasses:push(item: nq);
			program:classes:push(item: nq);
			times nq:members:length() { (Int is dmi)
				local Member is dm: nq:members:get(index: dmi);
				if { dm:kind == MemberKind:CLASS } then {
					nestedQueue:push(item: dm:nestedClass);
				}
			}
		}
	}

	local Function of String is probeSpecMerkleLayout(String is sName, ClassInfo is tpl, [Type] is tArgs){
		return LibCachePolicy:specMerkleLayoutHash(
			sName: sName,
			tplNs: tpl:namespaceJoined(),
			tArgs: tArgs,
			libDirPrefixes: libTierPrefixes,
			hashNs: local Function of String(String is ns){ return merkleHasher:hashForNamespace(ns: ns); },
			resolveArgClass: local Function of ClassInfo(String is tName){
				if { clsByBare:has(key: tName) && !collidingBareNames:has(key: tName) } then {
					return clsByBare:get(key: tName, default: ClassInfo:EMPTY);
				}
				if { clsByQName:has(key: tName) } then {
					return clsByQName:get(key: tName, default: ClassInfo:EMPTY);
				}
				if { allClassesByFull:has(key: tName) } then {
					return allClassesByFull:get(key: tName, default: ClassInfo:EMPTY);
				}
				if { specBaseMap:has(key: tName) } then {
					return findTemplate(key: specBaseMap:get(key: tName, default: ''));
				}
				return ClassInfo:EMPTY;
			}
		);
	}

	local Function of Boolean is tryProbeCachedSpec(ClassInfo is tpl, String is mangledName, [Type] is tArgs){
		if { !useLibCache || libCacheCompilerId == '' } then { return false; }
		if { tpl:sourceFile == '' || tpl:isAnonymous || tpl:hasGenericMethods || LibCachePolicy:hasGenericMethod(cls: tpl) } then { return false; }
		if { mangledName:contains(needle: 'AnonClass') || mangledName:contains(needle: '__anon') } then { return false; }
		if { LibCachePolicy:pathTierIndex(rawPath: tpl:sourceFile, libDirPrefixes: libTierPrefixes) < 0 } then { return false; }
		local String is tplNs: tpl:namespaceJoined();
		local String is fullSpec: if({ tplNs != '' }, { "{{tplNs}}:{{mangledName}}" }, { mangledName });
		local String is sName: "cls_spec_{{LibCachePolicy:sanitizeKey(raw: fullSpec)}}";
		local String is sLayout: probeSpecMerkleLayout(sName: sName, tpl: tpl, tArgs: tArgs);
		if { sLayout == '' } then { return false; }
		if { colSuffix != '' } then { sLayout: "{{sLayout}}{{colSuffix}}"; }
		local String is sKey: pk:computePackageKey(
			compilerId: libCacheCompilerId, flagsKey: libCacheFlags,
			pkgName: sName, sourcePaths: [], layoutHash: sLayout
		);
		if { preloadedMetaBySlice:has(key: sName) && precomputedLibKeys:get(key: sName, default: '') == sKey } then {
			return true;
		}
		local String is mPath: LibCachePolicy:metaPath(irDir: irCacheDir, sliceName: sName, cacheKey: sKey);
		if { !File:fileExists(path: mPath) } then { return false; }
		local String is raw: File:fileRead(path: mPath, default: '');
		if { raw == '' } then { return false; }
		local [String] is sDeps: [];
		local [String] is exts: [];
		local [String] is uws: [];
		local [String] is uwSums: [];
		local Int is nSh: bc:peekStdlibMetaHeader(
			data: raw, specDepsOut: sDeps, extCalleesOut: exts, unwindOut: uws, unwindSummariesOut: uwSums
		);
		if { nSh < 1 } then { return false; }
		local Boolean is ok: true;
		if { !useIrSliceCache } then {
			range 0 nSh { (Int is si)
				if { !File:fileExists(path: LibCachePolicy:objPath(irDir: irCacheDir, sliceName: sName, cacheKey: sKey, shardIndex: si)) } then {
					ok: false;
				}
			}
		} else {
			if { !File:fileExists(path: LibCachePolicy:nativeChunkPath(irDir: irCacheDir, sliceName: sName, cacheKey: sKey)) } then {
				ok: false;
			}
		}
		if { ok && sDeps:length() > 0 } then {
			ok: LibCacheVerifier:verifySpecDeps(
				specDeps: sDeps, irDir: irCacheDir, pk: pk, bc: bc, shaCache: shaCache,
				visited: Map(), verifiedDeps: verifiedDeps, depSummaries: depMetaById,
				requireObjShards: !useIrSliceCache
			);
		}
		if { !ok } then { return false; }
		verifiedDeps:set(key: "{{sName}}_{{sKey}}", value: true);
		local LibMetaSummary is sum: ();
		sum:shardCount: nSh;
		sum:metaRaw: raw;
		sum:specDeps: sDeps;
		sum:extCallees: exts;
		sum:unwindCallees: uws;
		sum:unwindSummaries: uwSums;
		precomputedLibKeys:set(key: sName, value: sKey);
		preloadedMetaBySlice:set(key: sName, value: sum);
		return true;
	}

	local Function is collectNestedClasses(ClassInfo is cls, [ClassInfo] is out){
		out:push(item: cls);
		each cls:members { (Member is m)
			if { m:kind == MemberKind:CLASS } then {
				collectNestedClasses(cls: m:nestedClass, out: out);
			}
		}
	}

	local Function is refreshReparsedTemplates(ProgramNode is program, [ClassInfo] is allClasses, [String] is paths){
		local Map of Boolean is pathSet: Map();
		each paths { (String is fp) pathSet:set(key: fp, value: true); }
		local [ClassInfo] is freshFlat: [];
		each program:classes { (ClassInfo is topC)
			if { pathSet:has(key: topC:sourceFile) && !topC:isSpecializedGeneric } then {
				collectNestedClasses(cls: topC, out: freshFlat);
			}
		}
		local Map of ClassInfo is freshByKey: Map();
		local [ClassInfo] is freshAnons: [];
		each freshFlat { (ClassInfo is pc)
			local String is k: "{{pc:sourceFile}}|{{pc:namespaceJoined()}}|{{pc:qualifiedName()}}";
			freshByKey:set(key: k, value: pc);
			if { pc:isAnonymous } then { freshAnons:push(item: pc); }
			local String is cFull: pc:fullQualifiedName();
			allClassesByFull:set(key: cFull, value: pc);
			clsByQName:set(key: pc:qualifiedName(), value: pc);
			if { !collidingBareNames:has(key: pc:name) } then {
				clsByBare:set(key: pc:name, value: pc);
			}
			if { pc:typeParams:length() > 0 } then {
				templatesByFull:set(key: cFull, value: pc);
				if { !templates:has(key: pc:name) || pc:namespaceJoined() != '' } then {
					templates:set(key: pc:name, value: pc);
				}
			}
			extractGenericMethodsFromClass(cls: pc);
		}
		local Map of Boolean is seenAll: Map();
		range 0 allClasses:length() { (Int is ai)
			local ClassInfo is oldC: allClasses:get(index: ai);
			local String is k: "{{oldC:sourceFile}}|{{oldC:namespaceJoined()}}|{{oldC:qualifiedName()}}";
			if { freshByKey:has(key: k) } then {
				local ClassInfo is freshC: freshByKey:get(key: k, default: oldC);
				each oldC:members { (Member is om)
					if { om:isSpecializedGeneric } then {
						freshC:hasGenericMethods: true;
						freshC:members:push(item: om);
					}
				}
				allClasses:set(index: ai, item: freshC);
			}
			seenAll:set(key: k, value: true);
		}
		each freshAnons { (ClassInfo is fa)
			local String is fk: "{{fa:sourceFile}}|{{fa:namespaceJoined()}}|{{fa:qualifiedName()}}";
			if { !seenAll:has(key: fk) } then {
				allClasses:push(item: fa);
			}
		}
	}

	local Function is batchRehydratePendingWave(
		Int is startIdx,
		Int is endIdx,
		ProgramNode is program,
		[ClassInfo] is allClasses,
		[Boolean] is waveCachedHits
	){
		local [String] is needReparse: [];
		local Map of Boolean is seenRp: Map();
		range startIdx endIdx { (Int is pi)
			local String is bName: pendingBaseNames:get(index: pi, default: '');
			local [Type] is tArgs: pendingTypeArgs:get(index: pi);
			local String is mName: pendingMangledNames:get(index: pi, default: '');
			local ClassInfo is tpl: findTemplate(key: bName);
			local Boolean is hit: false;
			if { tpl:name != '' } then {
				hit: tryProbeCachedSpec(tpl: tpl, mangledName: mName, tArgs: tArgs);
				if { !hit && (tpl:bodiesOmitted || tpl:skipBodyCheck) && tpl:sourceFile != '' && !seenRp:has(key: tpl:sourceFile) } then {
					seenRp:set(key: tpl:sourceFile, value: true);
					needReparse:push(item: tpl:sourceFile);
				}
			}
			waveCachedHits:push(item: hit);
		}
		if { needReparse:length() > 0 } then {
			onNeedReparseFiles(needReparse);
			refreshReparsedTemplates(program: program, allClasses: allClasses, paths: needReparse);
		}
	}

	local Function is instantiatePendingClass(Int is wi, Boolean is cachedHit, ProgramNode is program, [ClassInfo] is allClasses, Map of Boolean is emptyTpl){
		local String is baseName: pendingBaseNames:get(index: wi, default: '');
		local [Type] is tArgs: pendingTypeArgs:get(index: wi);
		local String is mangledName: pendingMangledNames:get(index: wi, default: '');
		local ClassInfo is tpl: findTemplate(key: baseName);
		if { tpl:name == '' } then { return; }
		curOwnerClassName: mangledName;
		curOwnerClass: tpl;
		local Map of Type is subst: Map();
		local Int is ti: 0;
		while { ti < tpl:typeParams:length() && ti < tArgs:length() } {
			subst:set(key: tpl:typeParams:get(index: ti), value: tArgs:get(index: ti));
			ti++;
		}
		local GenericAstTransformer is tx: (
			gs: :,
			subst: subst,
			tplParams: emptyTpl,
			selfTemplateName: tpl:name,
			selfSpecName: mangledName,
			omitMethodBodies: cachedHit
		);
		local [Member] is specMembers: [];
		times tpl:members:length() { (Int is mi)
			specMembers:push(item: tx:transformMember(m: tpl:members:get(index: mi)));
		}
		local ClassInfo is specCls: (name: mangledName, baseClass: tpl:baseClass, members: specMembers);
		local [String] is specBases: [];
		times tpl:baseClasses:length() { (Int is sbi)
			if { sbi < tpl:baseTypeNodes:length() } then {
				local Type is sbt: tx:transformType(t: tpl:baseTypeNodes:get(index: sbi));
				specBases:push(item: sbt:name);
			} else {
				specBases:push(item: tpl:baseClasses:get(index: sbi));
			}
		}
		specCls:withBaseClasses(name: mangledName, baseClasses: specBases, members: specMembers);
		specCls:setOuter(name: tpl:outerName);
		specCls:setOuterNamespace(ns: tpl:namespaceJoined());
		specCls:setLine(line: tpl:line);
		specCls:setSourceFile(file: tpl:sourceFile);
		specCls:setTypeParams(params: []);
		specCls:isSpecializedGeneric: true;
		if { cachedHit } then { specCls:bodiesOmitted: true; }
		specBaseMap:set(key: mangledName, value: baseName);
		specClassMap:set(key: mangledName, value: specCls);
		specClassArgsMap:set(key: mangledName, value: tArgs);
		clsByBare:set(key: mangledName, value: specCls);
		clsByQName:set(key: specCls:qualifiedName(), value: specCls);
		allClassesByFull:set(key: specCls:fullQualifiedName(), value: specCls);
		allClasses:push(item: specCls);
		program:classes:push(item: specCls);
		enqueueNestedSpecClasses(specCls: specCls, program: program, allClasses: allClasses);
	}

	local Function is instantiatePendingMethod(Int is mwi, Map of Boolean is emptyTpl){
		local String is mOwner: pendingMethodOwners:get(index: mwi, default: '');
		local String is mName: pendingMethodNames:get(index: mwi, default: '');
		local [Type] is mArgTypes: pendingMethodArgTypes:get(index: mwi);
		local String is mMangled: pendingMethodMangled:get(index: mwi, default: '');
		local String is gmKey: "{{mOwner}}:{{mName}}";
		local String is selfTplName: '';
		local String is selfSpName: '';
		local Map of Type is mSubst: Map();
		local ClassInfo is ownerCls: (name: '', baseClass: '', members: []);
		if { genericMethods:has(key: gmKey) } then {
			ownerCls: genericMethodOwners:get(key: gmKey, default: ownerCls);
		} else {
			if { specBaseMap:has(key: mOwner) } then {
				local String is bOwner: specBaseMap:get(key: mOwner, default: '');
				gmKey: "{{bOwner}}:{{mName}}";
				ownerCls: specClassMap:get(key: mOwner, default: ownerCls);
				selfTplName: bOwner;
				selfSpName: mOwner;
				local ClassInfo is bTpl: findTemplate(key: bOwner);
				local [Type] is emptyTypes: [];
				local [Type] is bArgs: specClassArgsMap:get(key: mOwner, default: emptyTypes);
				local Int is bti: 0;
				while { bti < bTpl:typeParams:length() && bti < bArgs:length() } {
					mSubst:set(key: bTpl:typeParams:get(index: bti, default: ''), value: bArgs:get(index: bti));
					bti++;
				}
			}
		}
		local Member is gm: genericMethods:get(key: gmKey, default: Member(kind: MemberKind:METHOD));
		local [String] is emptyTps: [];
		local [String] is tpNames: genericMethodTypeParams:get(key: gmKey, default: emptyTps);
		if { gm:name != '' && ownerCls:name != '' } then {
			curOwnerClassName: ownerCls:name;
			curOwnerClass: ownerCls;
			local Int is tpi: 0;
			while { tpi < tpNames:length() && tpi < mArgTypes:length() } {
				mSubst:set(key: tpNames:get(index: tpi), value: mArgTypes:get(index: tpi));
				tpi++;
			}
			local GenericAstTransformer is tx: (
				gs: :,
				subst: mSubst,
				tplParams: emptyTpl,
				selfTemplateName: selfTplName,
				selfSpecName: selfSpName
			);
			local Member is specM: tx:transformMember(m: gm);
			specM:name: mMangled;
			specM:isSpecializedGeneric: true;
			ownerCls:hasGenericMethods: true;
			ownerCls:members:push(item: specM);
		}
	}

	local Function is resetAndIndexClasses(ProgramNode is program, [ClassInfo] is allClasses){
		templates: Map();
		templatesByFull: Map();
		allClassesByFull: Map();
		collidingTemplateNames: Map();
		curOwnerClass: ClassInfo:EMPTY;
		seenClassNames: Map();
		specKeyToMangled: Map();
		pendingBaseNames: Array();
		pendingTypeArgs: [];
		pendingMangledNames: Array();
		genericMethods: Map();
		genericMethodTypeParams: Map();
		genericMethodOwners: Map();
		specMethodKeyToName: Map();
		pendingMethodOwners: Array();
		pendingMethodNames: Array();
		pendingMethodArgTypes: [];
		pendingMethodMangled: Array();
		clsByBare: Map();
		clsByQName: Map();
		collidingBareNames: Map();
		verifiedDeps: Map();
		shaCache: Map();
		irCacheDir: if({ useLibCache }, { pk:irCacheDir() }, { '' });

		seedBuiltinClassNames();

		local Int is ci: 0;
		while { ci < program:classes:length() } {
			local ClassInfo is pcls: program:classes:get(index: ci);
			seenClassNames:set(key: pcls:name, value: true);
			seenClassNames:set(key: pcls:qualifiedName(), value: true);
			if { clsByBare:has(key: pcls:name) } then {
				collidingBareNames:set(key: pcls:name, value: true);
			} else {
				clsByBare:set(key: pcls:name, value: pcls);
			}
			ci++;
		}
		ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			seenClassNames:set(key: cls:name, value: true);
			seenClassNames:set(key: cls:qualifiedName(), value: true);
			clsByQName:set(key: cls:qualifiedName(), value: cls);
			if { !bindings:isSysinternal(cls: cls) } then {
				local String is cFull: cls:fullQualifiedName();
				allClassesByFull:set(key: cFull, value: cls);
				if { cls:typeParams:length() > 0 } then {
					if { templates:has(key: cls:name) } then {
						collidingTemplateNames:set(key: cls:name, value: true);
					}
					templatesByFull:set(key: cFull, value: cls);
					if { !templates:has(key: cls:name) || cls:namespaceJoined() != '' } then {
						templates:set(key: cls:name, value: cls);
					}
				}
			}
			ci++;
		}
	}

	local Function is batchRehydratePendingMethodWave(
		Int is startIdx,
		Int is endIdx,
		ProgramNode is program,
		[ClassInfo] is allClasses
	){
		local [String] is needReparse: [];
		local Map of Boolean is seenRp: Map();
		range startIdx endIdx { (Int is mwi)
			local String is mOwner: pendingMethodOwners:get(index: mwi, default: '');
			local String is mName: pendingMethodNames:get(index: mwi, default: '');
			local String is gmKey: "{{mOwner}}:{{mName}}";
			local ClassInfo is ownerCls: ClassInfo:EMPTY;
			if { genericMethodOwners:has(key: gmKey) } then {
				ownerCls: genericMethodOwners:get(key: gmKey, default: ClassInfo:EMPTY);
			} else if { specBaseMap:has(key: mOwner) } then {
				local String is bOwner: specBaseMap:get(key: mOwner, default: '');
				local String is bKey: "{{bOwner}}:{{mName}}";
				if { genericMethodOwners:has(key: bKey) } then {
					ownerCls: genericMethodOwners:get(key: bKey, default: ClassInfo:EMPTY);
				}
			}
			if { ownerCls:name != '' && (ownerCls:bodiesOmitted || ownerCls:skipBodyCheck) && ownerCls:sourceFile != '' && !seenRp:has(key: ownerCls:sourceFile) } then {
				seenRp:set(key: ownerCls:sourceFile, value: true);
				needReparse:push(item: ownerCls:sourceFile);
			}
		}
		if { needReparse:length() > 0 } then {
			onNeedReparseFiles(needReparse);
			refreshReparsedTemplates(program: program, allClasses: allClasses, paths: needReparse);
		}
	}

	local Function is drainPendingWaves(ProgramNode is program, [ClassInfo] is allClasses, [Int] is cursors, Map of Boolean is emptyTpl){
		local Int is wi: cursors:get(index: 0);
		local Int is mwi: cursors:get(index: 1);
		while { wi < pendingMangledNames:length() || mwi < pendingMethodMangled:length() } {
			while { wi < pendingMangledNames:length() } {
				local Int is waveEnd: pendingMangledNames:length();
				local [Boolean] is waveHits: [];
				batchRehydratePendingWave(
					startIdx: wi, endIdx: waveEnd, program: program, allClasses: allClasses, waveCachedHits: waveHits
				);
				local Int is waveIdx: 0;
				while { wi < waveEnd } {
					instantiatePendingClass(
						wi: wi, cachedHit: waveHits:get(index: waveIdx),
						program: program, allClasses: allClasses, emptyTpl: emptyTpl
					);
					wi++;
					waveIdx++;
				}
			}
			if { mwi < pendingMethodMangled:length() } then {
				local Int is mWaveEnd: pendingMethodMangled:length();
				batchRehydratePendingMethodWave(
					startIdx: mwi, endIdx: mWaveEnd, program: program, allClasses: allClasses
				);
				while { mwi < mWaveEnd } {
					instantiatePendingMethod(mwi: mwi, emptyTpl: emptyTpl);
					mwi++;
				}
			}
		}
		cursors:set(index: 0, item: wi);
		cursors:set(index: 1, item: mwi);
	}

	local Function of Boolean is retransformReparsedNonTemplates(
		[ClassInfo] is allClasses,
		GenericAstTransformer is baseTx,
		[Int] is deferredIdx,
		[Boolean] is deferredOrigOmitted,
		[[Member]] is deferredNewMembers
	){
		local Boolean is changed: false;
		times deferredIdx:length() { (Int is di)
			if { deferredOrigOmitted:get(index: di) } then {
				local ClassInfo is curCls: allClasses:get(index: deferredIdx:get(index: di));
				if { !curCls:bodiesOmitted && !curCls:skipBodyCheck } then {
					deferredOrigOmitted:set(index: di, item: false);
					curOwnerClassName: curCls:name;
					curOwnerClass: curCls;
					local [Member] is freshMembers: [];
					each curCls:members { (Member is fm)
						if { !fm:isSpecializedGeneric } then {
							freshMembers:push(item: baseTx:transformMember(m: fm));
						}
					}
					deferredNewMembers:set(index: di, item: freshMembers);
					changed: true;
				}
			}
		}
		return changed;
	}

	local Function is commitDeferredNonTemplateClasses(
		[ClassInfo] is allClasses,
		[Int] is deferredIdx,
		[[Member]] is deferredNewMembers,
		[Boolean] is deferredHasBases,
		[[String]] is deferredNewBases
	){
		times deferredIdx:length() { (Int is di)
			local ClassInfo is curCls: allClasses:get(index: deferredIdx:get(index: di));
			local [Member] is targetMembers: deferredNewMembers:get(index: di);
			each curCls:members { (Member is cm)
				if { cm:isSpecializedGeneric } then {
					targetMembers:push(item: cm);
				}
			}
			curCls:members: targetMembers;
			if { deferredHasBases:get(index: di) } then {
				curCls:withBaseClasses(name: curCls:name, baseClasses: deferredNewBases:get(index: di), members: curCls:members);
			}
		}
	}

	Function is specialize(ProgramNode is program, [ClassInfo] is allClasses){
		resetAndIndexClasses(program: program, allClasses: allClasses);

		discoverGenericMethodTemplates(allClasses: allClasses);
		if { templates:keys():length() == 0 && genericMethods:keys():length() == 0 } then {
			return;
		}

		local Map of Type is emptySubst: Map();
		local Map of Boolean is emptyTpl: Map();
		local GenericAstTransformer is baseTx: (
			gs: :,
			subst: emptySubst,
			tplParams: emptyTpl,
			selfTemplateName: '',
			selfSpecName: ''
		);
		# Defer mutating non-template classes' member/base types until after
		# wave rehydration finishes so any re-typechecked omitted generic
		# template (`reTc`) sees the pristine un-mangled AST.
		local [Int] is deferredIdx: [];
		local [Boolean] is deferredOrigOmitted: [];
		local [[Member]] is deferredNewMembers: [];
		local [Boolean] is deferredHasBases: [];
		local [[String]] is deferredNewBases: [];
		local Int is ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			if { cls:typeParams:length() == 0 && !bindings:isSysinternal(cls: cls) } then {
				curOwnerClassName: cls:name;
				curOwnerClass: cls;
				local [Member] is newMembers: [];
				times cls:members:length() { (Int is mi)
					newMembers:push(item: baseTx:transformMember(m: cls:members:get(index: mi)));
				}
				local [String] is newBases: [];
				local Boolean is hasBases: cls:baseTypeNodes:length() > 0;
				if { hasBases } then {
					times cls:baseClasses:length() { (Int is bi)
						if { bi < cls:baseTypeNodes:length() } then {
							local Type is btNew: baseTx:transformType(t: cls:baseTypeNodes:get(index: bi));
							newBases:push(item: btNew:name);
						} else {
							newBases:push(item: cls:baseClasses:get(index: bi));
						}
					}
				}
				deferredIdx:push(item: ci);
				deferredOrigOmitted:push(item: cls:bodiesOmitted || cls:skipBodyCheck);
				deferredNewMembers:push(item: newMembers);
				deferredHasBases:push(item: hasBases);
				deferredNewBases:push(item: newBases);
			}
			ci++;
		}

		local [Int] is cursors: [0, 0];
		drainPendingWaves(program: program, allClasses: allClasses, cursors: cursors, emptyTpl: emptyTpl);
		while {
			retransformReparsedNonTemplates(
				allClasses: allClasses, baseTx: baseTx, deferredIdx: deferredIdx,
				deferredOrigOmitted: deferredOrigOmitted, deferredNewMembers: deferredNewMembers
			)
		} {
			drainPendingWaves(program: program, allClasses: allClasses, cursors: cursors, emptyTpl: emptyTpl);
		}
		commitDeferredNonTemplateClasses(
			allClasses: allClasses, deferredIdx: deferredIdx, deferredNewMembers: deferredNewMembers,
			deferredHasBases: deferredHasBases, deferredNewBases: deferredNewBases
		);
		curOwnerClassName: '';
	}
}
