#! Package base:compiler:ir
#! Binary serializer and deserializer for cached library slice `.meta` manifests.

Class is IrBinaryCodec{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [DecodedLibMeta, IrModule, IrSliceCodec, IrStruct, IrFunction, IrParam, IrType]],
		['base', 'data', [BinaryWriter, BinaryReader]],
		['base', 'struct', Map],
		['base', 'iterator']
	];

	String is metaMagic: 'SPIM';
	Int is metaVersion: 15;
	local Boolean is streamTruncated: false;

	local Function of Int is typeToByte(IrType is ty){
		return match(on: ty, when: [
			IrType:Void: { 0 },
			IrType:I1: { 1 },
			IrType:I8: { 2 },
			IrType:I16: { 3 },
			IrType:I32: { 4 },
			IrType:I64: { 5 },
			IrType:I128: { 6 },
			IrType:F32: { 7 },
			IrType:F64: { 8 },
			IrType:Ptr: { 9 }
		]);
	}

	local Function of IrType is byteToType(Int is b){
		local [IrType] is tys: [
			IrType:Void, IrType:I1, IrType:I8, IrType:I16, IrType:I32,
			IrType:I64, IrType:I128, IrType:F32, IrType:F64, IrType:Ptr
		];
		if { b >= 0 && b < tys:length() } then {
			return tys:get(index: b);
		}
		return IrType:Void;
	}

	local Function of Int is readCount(BinaryReader is r){
		local Int is n: r:readUVarintOr(default: 0);
		if { r:hasError() || n < 0 || n > r:remaining() } then {
			streamTruncated: true;
			return 0;
		}
		return n;
	}

	local Function is writeStringList(BinaryWriter is w, [String] is items){
		w:writeUVarint(v: items:length());
		each items { (String is s)
			w:writeString(s: s);
		}
	}

	local Function of [String] is readStringList(BinaryReader is r){
		local Int is n: readCount(r: r);
		local [String] is out: [];
		times n { (Int is _i)
			if { !streamTruncated } then {
				out:push(item: r:readStringOr(default: ''));
				if { r:hasError() } then { streamTruncated: true; }
			}
		}
		return out;
	}

	local Function is writeIntList(BinaryWriter is w, [Int] is items){
		w:writeUVarint(v: items:length());
		each items { (Int is v)
			w:writeVarint(v: v);
		}
	}

	local Function of [Int] is readIntList(BinaryReader is r){
		local Int is n: readCount(r: r);
		local [Int] is out: [];
		times n { (Int is _i)
			if { !streamTruncated } then {
				out:push(item: r:readVarintOr(default: 0));
				if { r:hasError() } then { streamTruncated: true; }
			}
		}
		return out;
	}

	local Function is writeMetaStruct(BinaryWriter is w, IrStruct is st){
		w:writeString(s: st:name);
		w:writeString(s: st:qualifiedName);
		w:writeString(s: st:fullName);
		w:writeString(s: st:sourceFileBase);
		w:writeBool(v: st:isAnonymous);
		w:writeString(s: st:constructFn);
		w:writeString(s: st:destroyFn);
		w:writeString(s: st:visitFn);
		w:writeUVarint(v: st:fieldNames:length());
		range 0 st:fieldNames:length() { (Int is fi)
			w:writeString(s: st:fieldNames:get(index: fi));
			w:writeByte(v: typeToByte(ty: st:fieldTypes:get(index: fi)));
			local Boolean is isArc: if({ fi < st:fieldIsArc:length() }, { st:fieldIsArc:get(index: fi) }, { false });
			w:writeBool(v: isArc);
		}
		writeStringList(w: w, items: st:baseNames);
		writeStringList(w: w, items: st:vtableMethodNames);
		writeStringList(w: w, items: st:vtableFns);
		writeStringList(w: w, items: st:metaMethodNames);
		writeStringList(w: w, items: st:metaMethodFns);
		writeIntList(w: w, items: st:metaMethodFlags);
		writeIntList(w: w, items: st:metaMethodLines);
		writeStringList(w: w, items: st:metaFieldNames);
		writeStringList(w: w, items: st:metaFieldTypes);
		writeIntList(w: w, items: st:metaFieldIndices);
		writeIntList(w: w, items: st:metaFieldFlags);
		writeStringList(w: w, items: st:heldNames);
		writeStringList(w: w, items: st:heldGetters);
		writeStringList(w: w, items: st:itableKeys);
		w:writeUVarint(v: st:itableFns:length());
		each st:itableFns { ([String] is row)
			writeStringList(w: w, items: row);
		}
	}

	local Function of IrStruct is readMetaStruct(BinaryReader is r){
		local IrStruct is st: (name: r:readStringOr(default: ''));
		st:qualifiedName: r:readStringOr(default: '');
		st:fullName: r:readStringOr(default: '');
		st:sourceFileBase: r:readStringOr(default: '');
		st:isAnonymous: r:readBoolOr(default: false);
		st:constructFn: r:readStringOr(default: 'null');
		st:destroyFn: r:readStringOr(default: 'null');
		st:visitFn: r:readStringOr(default: 'null');
		local Int is nf: readCount(r: r);
		times nf { (Int is _fi2)
			if { !streamTruncated } then {
				local String is fnm: r:readStringOr(default: '');
				local IrType is fty: byteToType(b: r:readByteOr(default: 5));
				local Boolean is farc: r:readBoolOr(default: false);
				if { r:hasError() } then { streamTruncated: true; } else { st:addFieldArc(name: fnm, ty: fty, isArc: farc); }
			}
		}
		st:baseNames: readStringList(r: r);
		st:vtableMethodNames: readStringList(r: r);
		st:vtableFns: readStringList(r: r);
		st:metaMethodNames: readStringList(r: r);
		st:metaMethodFns: readStringList(r: r);
		st:metaMethodFlags: readIntList(r: r);
		st:metaMethodLines: readIntList(r: r);
		st:metaFieldNames: readStringList(r: r);
		st:metaFieldTypes: readStringList(r: r);
		st:metaFieldIndices: readIntList(r: r);
		st:metaFieldFlags: readIntList(r: r);
		st:heldNames: readStringList(r: r);
		st:heldGetters: readStringList(r: r);
		st:itableKeys: readStringList(r: r);
		local Int is nIt: readCount(r: r);
		times nIt { (Int is _iti)
			if { !streamTruncated } then {
				st:itableFns:push(item: readStringList(r: r));
			}
		}
		if { r:hasError() } then { streamTruncated: true; }
		return st;
	}

	## Encodes a compact library slice metadata manifest for cached `.o` slices:
	## slices `[start..end)` of strings, globals, visit entries, and structs added by the slice,
	## [unitVariants], [anonCounter], and signatures for [fns] (decoded with `isExternal: true`).
	Function of String is encodeStdlibMeta(
		IrModule is mod,
		Int is startString,
		Int is endString,
		Int is startGlobal,
		Int is endGlobal,
		Int is startVisit,
		Int is endVisit,
		Int is startStruct,
		Int is endStruct,
		[String] is unitVariants,
		Int is anonCounter,
		[IrFunction] is fns,
		Int is shardCount: 1,
		[String] is unwindCallees: [],
		[String] is unwindSummaries: [],
		[String] is nonEscParams: [],
		[IrStruct] is extraStructs: [],
		[Int] is extraGlobalIndices: [],
		[String] is specDeps: [],
		[String] is extCallees: [],
		[String] is linkLibs: [],
		[String] is linkFrameworks: []
	){
		local BinaryWriter is w: (initialCapacity: 8192);
		w:writeHeader(magic: metaMagic, version: metaVersion);
		w:writeUVarint(v: anonCounter);
		w:writeUVarint(v: shardCount);
		writeStringList(w: w, items: specDeps);
		writeStringList(w: w, items: extCallees);
		writeStringList(w: w, items: unwindCallees);
		writeStringList(w: w, items: unwindSummaries);
		local Map of Boolean is fnNameSet: Map();
		each fns { (IrFunction is f0) fnNameSet:set(key: f0:name, value: true); }
		local [String] is stdConcatFns: [];
		each mod:knownConcatFns { (String is cf)
			if { fnNameSet:has(key: cf) } then { stdConcatFns:push(item: cf); }
		}
		local [String] is stdIntToStrFns: [];
		each mod:knownIntToStrFns { (String is inf)
			if { fnNameSet:has(key: inf) } then { stdIntToStrFns:push(item: inf); }
		}
		writeStringList(w: w, items: unitVariants);
		writeStringList(w: w, items: stdConcatFns);
		writeStringList(w: w, items: stdIntToStrFns);
		w:writeUVarint(v: (endStruct - startStruct) + extraStructs:length());
		range startStruct endStruct { (Int is sti)
			writeMetaStruct(w: w, st: mod:structs:get(index: sti));
		}
		each extraStructs { (IrStruct is est)
			writeMetaStruct(w: w, st: est);
		}
		w:writeUVarint(v: endString - startString);
		range startString endString { (Int is si)
			w:writeString(s: mod:stringLiterals:get(index: si));
		}
		w:writeUVarint(v: (endGlobal - startGlobal) + extraGlobalIndices:length());
		range startGlobal endGlobal { (Int is gi)
			w:writeString(s: mod:globalNames:get(index: gi));
			w:writeByte(v: typeToByte(ty: mod:globalTypes:get(index: gi)));
			w:writeString(s: mod:globalInits:get(index: gi));
			w:writeBool(v: mod:globalThreadLocal:get(index: gi, default: false));
			w:writeUVarint(v: mod:globalArrayLen:get(index: gi, default: 0));
		}
		each extraGlobalIndices { (Int is egi)
			w:writeString(s: mod:globalNames:get(index: egi));
			w:writeByte(v: typeToByte(ty: mod:globalTypes:get(index: egi)));
			w:writeString(s: mod:globalInits:get(index: egi));
			w:writeBool(v: mod:globalThreadLocal:get(index: egi, default: false));
			w:writeUVarint(v: mod:globalArrayLen:get(index: egi, default: 0));
		}
		w:writeUVarint(v: endVisit - startVisit);
		range startVisit endVisit { (Int is vi)
			w:writeString(s: mod:visitDestroyFns:get(index: vi));
			w:writeString(s: mod:visitFns:get(index: vi));
		}
		w:writeUVarint(v: fns:length());
		each fns { (IrFunction is fn)
			w:writeString(s: fn:name);
			w:writeByte(v: typeToByte(ty: fn:retType));
			w:writeBool(v: fn:alwaysInline);
			w:writeBool(v: fn:isVariadic);
			w:writeBool(v: fn:isCAbi);
			w:writeUVarint(v: fn:params:length());
			each fn:params { (IrParam is p)
				w:writeString(s: p:name);
				w:writeByte(v: typeToByte(ty: p:ty));
			}
		}
		writeStringList(w: w, items: nonEscParams);
		writeStringList(w: w, items: linkLibs);
		writeStringList(w: w, items: linkFrameworks);
		return w:toString();
	}

	## Peeks the shard count, [specDepsOut], [extCalleesOut], [unwindOut], and [unwindSummariesOut]
	## from a library slice metadata manifest without mutating any [IrModule]. Returns 0 if invalid.
	Function of Int is peekStdlibMetaHeader(
		String is data,
		[String] is specDepsOut,
		[String] is extCalleesOut: [],
		[String] is unwindOut: [],
		[String] is unwindSummariesOut: []
	){
		streamTruncated: false;
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: metaMagic, default: 0) != metaVersion } then {
			return 0;
		}
		r:readUVarintOr(default: 0);
		local Int is sc: r:readUVarintOr(default: 0);
		local [String] is deps: readStringList(r: r);
		local [String] is exts: readStringList(r: r);
		local [String] is uws: readStringList(r: r);
		local [String] is uwSums: readStringList(r: r);
		if { streamTruncated || r:hasError() } then { return 0; }
		each deps { (String is d) specDepsOut:push(item: d); }
		each exts { (String is ex) extCalleesOut:push(item: ex); }
		each uws { (String is uw) unwindOut:push(item: uw); }
		each uwSums { (String is uwsItem) unwindSummariesOut:push(item: uwsItem); }
		return sc;
	}

	local Function of Boolean is isNonEscOverridden(String is neKey, Map of Boolean is overriddenMethods){
		if { overriddenMethods:isEmpty() } then { return false; }
		local Int is sep: neKey:indexOf(search: '#', default: -1);
		if { sep < 0 } then { sep: neKey:indexOf(search: '@', default: -1); }
		if { sep <= 0 } then { return false; }
		local String is fnSym: neKey:substring(start: 0, end: sep);
		if { overriddenMethods:has(key: fnSym) } then { return true; }
		local Int is lastUs: -1;
		local Int is ui: fnSym:length() - 1;
		while { ui >= 0 && lastUs < 0 } {
			if { fnSym:byteAt(index: ui) == 95 } then { lastUs: ui; }
			ui--;
		}
		if { lastUs > 0 && lastUs + 1 < fnSym:length() } then {
			local Boolean is allDigits: true;
			range lastUs + 1 fnSym:length() { (Int is di)
				local Int is db: fnSym:byteAt(index: di);
				if { db < 48 || db > 57 } then { allDigits: false; }
			}
			if { allDigits && overriddenMethods:has(key: fnSym:substring(start: 0, end: lastUs)) } then {
				return true;
			}
		}
		return false;
	}

	local Function of IrFunction is readMetaFn(BinaryReader is r){
		local String is fnm: r:readStringOr(default: '');
		local IrType is rty: byteToType(b: r:readByteOr(default: 0));
		local Boolean is aInl: r:readBoolOr(default: false);
		local Boolean is isVar: r:readBoolOr(default: false);
		local Boolean is isCabi: r:readBoolOr(default: false);
		local IrFunction is fn: (name: fnm, retType: rty);
		fn:isExternal: true;
		fn:alwaysInline: aInl;
		fn:isVariadic: isVar;
		fn:isCAbi: isCabi;
		local Int is nParams: readCount(r: r);
		times nParams { (Int is _pi)
			if { !streamTruncated } then {
				local String is pnm: r:readStringOr(default: '');
				local IrType is pty: byteToType(b: r:readByteOr(default: 5));
				if { r:hasError() } then { streamTruncated: true; } else { fn:addParam(name: pnm, ty: pty); }
			}
		}
		if { r:hasError() } then { streamTruncated: true; }
		return fn;
	}

	## Decodes a library slice metadata manifest atomically into [targetMod], [seenFns], and
	## output collections. Returns the saved anonCounter (>= 0), or -1 on error without mutating outputs.
	local Function is readOrSkipMetaFn(BinaryReader is r, DecodedLibMeta is out){
		local String is fnm: r:readStringOr(default: '');
		local IrType is rty: byteToType(b: r:readByteOr(default: 0));
		local Boolean is aInl: r:readBoolOr(default: false);
		local Boolean is isVar: r:readBoolOr(default: false);
		local Boolean is isCabi: r:readBoolOr(default: false);
		local Int is nParams: readCount(r: r);
		if { isCabi } then {
			local IrFunction is fn: (name: fnm, retType: rty);
			fn:isExternal: true;
			fn:alwaysInline: aInl;
			fn:isVariadic: isVar;
			fn:isCAbi: true;
			times nParams { (Int is _pi)
				if { !streamTruncated } then {
					local String is pnm: r:readStringOr(default: '');
					local IrType is pty: byteToType(b: r:readByteOr(default: 5));
					if { r:hasError() } then { streamTruncated: true; } else { fn:addParam(name: pnm, ty: pty); }
				}
			}
			if { r:hasError() } then { streamTruncated: true; }
			out:fns:push(item: fn);
			return;
		}
		times nParams { (Int is _pi)
			if { !streamTruncated } then {
				r:readStringOr(default: '');
				r:readByteOr(default: 5);
				if { r:hasError() } then { streamTruncated: true; }
			}
		}
		if { r:hasError() } then { streamTruncated: true; }
		out:fnNames:push(item: fnm);
	}

	## Pure, thread-safe parser for a `.meta` manifest blob.
	## Returns a [DecodedLibMeta] with `valid: true` on success.
	Function of DecodedLibMeta is parseStdlibMeta(String is data, Boolean is skipFnDecls: false){
		local DecodedLibMeta is out: ();
		streamTruncated: false;
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: metaMagic, default: 0) != metaVersion } then {
			return out;
		}
		out:savedAnon: r:readUVarintOr(default: 0);
		r:readUVarintOr(default: 1);
		out:specDeps: readStringList(r: r);
		readStringList(r: r);
		out:unwindCallees: readStringList(r: r);
		readStringList(r: r);
		out:unitVariants: readStringList(r: r);
		out:concatFns: readStringList(r: r);
		out:intToStrFns: readStringList(r: r);

		local Int is nStructs: readCount(r: r);
		times nStructs { (Int is _sti)
			if { !streamTruncated } then { out:structs:push(item: readMetaStruct(r: r)); }
		}
		local Int is nStrings: readCount(r: r);
		times nStrings { (Int is _si)
			if { !streamTruncated } then {
				out:strings:push(item: r:readStringOr(default: ''));
				if { r:hasError() } then { streamTruncated: true; }
			}
		}
		local Int is nGlobals: readCount(r: r);
		times nGlobals { (Int is _gi)
			if { !streamTruncated } then {
				out:globalNames:push(item: r:readStringOr(default: ''));
				out:globalTypes:push(item: byteToType(b: r:readByteOr(default: 9)));
				out:globalInits:push(item: r:readStringOr(default: '0'));
				out:globalTls:push(item: r:readBoolOr(default: false));
				out:globalArrLens:push(item: r:readUVarintOr(default: 0));
				if { r:hasError() } then { streamTruncated: true; }
			}
		}
		local Int is nVisits: readCount(r: r);
		times nVisits { (Int is _vi)
			if { !streamTruncated } then {
				out:visitDests:push(item: r:readStringOr(default: ''));
				out:visitFns:push(item: r:readStringOr(default: ''));
				if { r:hasError() } then { streamTruncated: true; }
			}
		}
		local Int is nFns: readCount(r: r);
		times nFns { (Int is _fi)
			if { !streamTruncated } then {
				if { skipFnDecls } then {
					readOrSkipMetaFn(r: r, out: out);
				} else {
					out:fns:push(item: readMetaFn(r: r));
				}
			}
		}
		out:nonEscs: readStringList(r: r);
		out:linkLibs: readStringList(r: r);
		out:linkFrameworks: readStringList(r: r);
		if { streamTruncated || r:hasError() } then { return out; }
		out:valid: true;
		return out;
	}

	## Merges a pre-parsed [DecodedLibMeta] into [targetMod] and output maps/lists.
	Function of Int is applyDecodedMeta(
		DecodedLibMeta is dm,
		IrModule is targetMod,
		Map of Boolean is seenFns,
		[String] is unitVariantsOut,
		Map of Boolean is unwindOut: Map(),
		Map of Boolean is nonEscOut: Map(),
		[String] is specDepsOut: [],
		Map of Boolean is overriddenMethods: Map(),
		[String] is fnNamesOut: [],
		Boolean is skipFnDecls: false
	){
		if { !dm:valid } then { return -1; }
		each dm:specDeps { (String is sd) specDepsOut:push(item: sd); }
		each dm:unwindCallees { (String is uc) unwindOut:set(key: uc, value: true); }
		each dm:unitVariants { (String is uv) unitVariantsOut:push(item: uv); }
		each dm:concatFns { (String is cf) targetMod:knownConcatFns:push(item: cf); }
		each dm:intToStrFns { (String is inf) targetMod:knownIntToStrFns:push(item: inf); }
		each dm:structs { (IrStruct is st) targetMod:addStruct(s: st); }
		each dm:strings { (String is sv) targetMod:internStringLiteral(value: sv); }
		range 0 dm:globalNames:length() { (Int is gi2)
			if { dm:globalTls:get(index: gi2) } then {
				targetMod:addThreadLocalGlobal(
					name: dm:globalNames:get(index: gi2), ty: dm:globalTypes:get(index: gi2),
					arrayLen: dm:globalArrLens:get(index: gi2), initVal: dm:globalInits:get(index: gi2)
				);
			} else {
				targetMod:addGlobal(name: dm:globalNames:get(index: gi2), ty: dm:globalTypes:get(index: gi2), initVal: dm:globalInits:get(index: gi2));
			}
		}
		range 0 dm:visitDests:length() { (Int is vi2)
			targetMod:addVisitEntry(destroyFn: dm:visitDests:get(index: vi2), visitFn: dm:visitFns:get(index: vi2));
		}
		each dm:fns { (IrFunction is fn)
			fnNamesOut:push(item: fn:name);
			if { !seenFns:has(key: fn:name) } then {
				seenFns:set(key: fn:name, value: true);
				if { !skipFnDecls || fn:isCAbi } then {
					targetMod:addFunction(fn: fn);
				}
			}
		}
		each dm:fnNames { (String is fnm)
			fnNamesOut:push(item: fnm);
			if { !seenFns:has(key: fnm) } then {
				seenFns:set(key: fnm, value: true);
			}
		}
		each dm:nonEscs { (String is ne)
			if { !isNonEscOverridden(neKey: ne, overriddenMethods: overriddenMethods) } then {
				nonEscOut:set(key: ne, value: true);
			}
		}
		each dm:linkLibs { (String is ll) targetMod:addLinkLib(lib: ll); }
		each dm:linkFrameworks { (String is lf) targetMod:addLinkFramework(fw: lf); }
		return dm:savedAnon;
	}

	Function of Int is decodeStdlibMeta(
		String is data,
		IrModule is targetMod,
		Map of Boolean is seenFns,
		[String] is unitVariantsOut,
		Map of Boolean is unwindOut: Map(),
		Map of Boolean is nonEscOut: Map(),
		[String] is specDepsOut: [],
		Map of Boolean is overriddenMethods: Map(),
		[String] is fnNamesOut: [],
		Boolean is skipFnDecls: false
	){
		local DecodedLibMeta is dm: parseStdlibMeta(data: data, skipFnDecls: skipFnDecls);
		return applyDecodedMeta(
			dm: dm, targetMod: targetMod, seenFns: seenFns, unitVariantsOut: unitVariantsOut,
			unwindOut: unwindOut, nonEscOut: nonEscOut, specDepsOut: specDepsOut,
			overriddenMethods: overriddenMethods, fnNamesOut: fnNamesOut,
			skipFnDecls: skipFnDecls
		);
	}

	## Encodes [fns] together with their referenced literals from [strings] into a `.specir` payload.
	Function of String is encodeIrSlice([IrFunction] is fns, [String] is strings){
		return IrSliceCodec():encodeIrSlice(fns: fns, strings: strings);
	}

	## Pure, thread-safe parser for a `.specir` payload.
	Function of Boolean is parseIrSlice(String is data, [IrFunction] is fnsOut, [String] is stringsOut){
		return IrSliceCodec():parseIrSlice(data: data, fnsOut: fnsOut, stringsOut: stringsOut);
	}

	## Interns [localStrings] into [targetMod] and remaps string references inside [fns].
	Function is applyDecodedIrSlice([IrFunction] is fns, [String] is localStrings, IrModule is targetMod){
		IrSliceCodec():applyDecodedIrSlice(fns: fns, localStrings: localStrings, targetMod: targetMod);
	}

	## Decodes a `.specir` payload into [IrFunction]s, remapping `ConstString` IDs into [targetMod].
	Function of [IrFunction] is decodeIrSlice(String is data, IrModule is targetMod){
		return IrSliceCodec():decodeIrSlice(data: data, targetMod: targetMod);
	}
}
