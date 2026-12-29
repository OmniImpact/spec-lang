#! Package base:compiler:ast
#! Binary serializer and deserializer for Spec AST nodes (ClassInfo, Member,
#! Statement, Expression, Type, and SemType).

Class is AstBinaryCodec{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Primitive, TypeKind, Type, SemType, Statement, Expression, CallData, ControlKind, NamedArg]],
		['base', 'data', [BinaryWriter, BinaryReader]],
		['base', 'struct', Map],
		['base', 'iterator']
	];

	String is magic: 'SPAC';
	Int is version: 16;
	local Boolean is streamTruncated: false;

	local Function of Int is readCount(BinaryReader is r){
		local Int is n: r:readUVarintOr(default: -1);
		if { n < 0 || n > r:remaining() } then {
			streamTruncated: true;
			return 0;
		}
		return n;
	}

	local Function of Int is primToByte(Primitive is p){
		return match(on: p, when: [
			Primitive:NONE: { 0 }, Primitive:INT: { 1 }, Primitive:INT8: { 2 }, Primitive:INT16: { 3 },
			Primitive:INT32: { 4 }, Primitive:INT128: { 5 }, Primitive:ISIZE: { 6 }, Primitive:FLOAT: { 7 },
			Primitive:FLOAT32: { 8 }, Primitive:BOOLEAN: { 9 }, Primitive:BYTE: { 10 },
			Primitive:UINT8: { 11 }, Primitive:UINT16: { 12 }, Primitive:UINT32: { 13 }, Primitive:UINT64: { 14 },
			Primitive:UINT128: { 15 }, Primitive:USIZE: { 16 }, Primitive:RUNE: { 17 }, Primitive:RAWPTR: { 18 },
			Primitive:VOID: { 19 }
		]);
	}

	local Function of Primitive is byteToPrim(Int is b){
		local [Primitive] is tbl: [
			Primitive:NONE, Primitive:INT, Primitive:INT8, Primitive:INT16,
			Primitive:INT32, Primitive:INT128, Primitive:ISIZE, Primitive:FLOAT,
			Primitive:FLOAT32, Primitive:BOOLEAN, Primitive:BYTE,
			Primitive:UINT8, Primitive:UINT16, Primitive:UINT32, Primitive:UINT64,
			Primitive:UINT128, Primitive:USIZE, Primitive:RUNE, Primitive:RAWPTR,
			Primitive:VOID
		];
		if { b >= 0 && b < tbl:length() } then { return tbl:get(index: b); }
		return Primitive:NONE;
	}

	local Function of Int is typeKindToByte(TypeKind is k){
		return match(on: k, when: [
			TypeKind:NORMAL: { 0 }, TypeKind:READ_ONLY: { 1 }, TypeKind:QUEUE: { 2 }, TypeKind:ATOMIC: { 3 }, TypeKind:LOCKED: { 4 }, TypeKind:SELF: { 5 }
		]);
	}

	local Function of TypeKind is byteToTypeKind(Int is b){
		local [TypeKind] is tbl: [TypeKind:NORMAL, TypeKind:READ_ONLY, TypeKind:QUEUE, TypeKind:ATOMIC, TypeKind:LOCKED, TypeKind:SELF];
		if { b >= 0 && b < tbl:length() } then { return tbl:get(index: b); }
		return TypeKind:NORMAL;
	}

	local Function of Int is memberKindToByte(MemberKind is k){
		return match(on: k, when: [
			MemberKind:METHOD: { 0 }, MemberKind:FIELD: { 1 }, MemberKind:CLASS: { 2 }, MemberKind:ENUM: { 3 }
		]);
	}

	local Function of MemberKind is byteToMemberKind(Int is b){
		local [MemberKind] is tbl: [MemberKind:METHOD, MemberKind:FIELD, MemberKind:CLASS, MemberKind:ENUM];
		if { b >= 0 && b < tbl:length() } then { return tbl:get(index: b); }
		return MemberKind:FIELD;
	}

	local Function is writeAtom(BinaryWriter is w, String is s, [String] is atoms, Map of Int is atomIds){
		if { atomIds:has(key: s) } then {
			w:writeUVarint(v: atomIds:get(key: s, default: 0));
			return;
		}
		local Int is id: atoms:length();
		atoms:push(item: s);
		atomIds:set(key: s, value: id);
		w:writeUVarint(v: id);
	}

	local Function of String is readAtom(BinaryReader is r, [String] is atoms){
		local Int is id: r:readUVarintOr(default: 0);
		if { id >= 0 && id < atoms:length() } then { return atoms:get(index: id); }
		return '';
	}

	local Function is writeAtomList(BinaryWriter is w, [String] is items, [String] is atoms, Map of Int is atomIds){
		w:writeUVarint(v: items:length());
		each items { (String is s)
			writeAtom(w: w, s: s, atoms: atoms, atomIds: atomIds);
		}
	}

	local Function of [String] is readAtomList(BinaryReader is r, [String] is atoms){
		local Int is n: readCount(r: r);
		local [String] is out: [];
		times n { (Int is _i)
			if { !streamTruncated && r:remaining() > 0 } then {
				out:push(item: readAtom(r: r, atoms: atoms));
			} else {
				streamTruncated: true;
			}
		}
		return out;
	}

	local Function is writeStringTable(BinaryWriter is w, [String] is items){
		w:writeUVarint(v: items:length());
		each items { (String is s)
			w:writeString(s: s);
		}
	}

	local Function of [String] is readStringTable(BinaryReader is r){
		local Int is n: readCount(r: r);
		local [String] is out: [];
		times n { (Int is _i)
			if { !streamTruncated && r:remaining() > 0 } then {
				out:push(item: r:readStringOr(default: ''));
			} else {
				streamTruncated: true;
			}
		}
		return out;
	}

	local Function is writeType(BinaryWriter is w, Type is ty, [String] is atoms, Map of Int is atomIds){
		writeAtom(w: w, s: ty:name, atoms: atoms, atomIds: atomIds);
		w:writeByte(v: typeKindToByte(k: ty:kind));
		w:writeUVarint(v: ty:params:length());
		each ty:params { (Type is p)
			writeType(w: w, ty: p, atoms: atoms, atomIds: atomIds);
		}
		w:writeBool(v: ty:hasFnParams);
		if { ty:hasFnParams } then {
			w:writeUVarint(v: ty:fnParams:length());
			each ty:fnParams { (Type is fp)
				writeType(w: w, ty: fp, atoms: atoms, atomIds: atomIds);
			}
		}
	}

	local Function of Type is readType(BinaryReader is r, [String] is atoms){
		local String is nm: readAtom(r: r, atoms: atoms);
		local TypeKind is kd: byteToTypeKind(b: r:readByteOr(default: 0));
		local Int is np: readCount(r: r);
		local [Type] is ps: [];
		times np { (Int is _i)
			ps:push(item: readType(r: r, atoms: atoms));
		}
		local Boolean is hasFp: r:readBoolOr(default: false);
		local [Type] is fps: [];
		if { hasFp } then {
			local Int is nfp: readCount(r: r);
			times nfp { (Int is _j)
				fps:push(item: readType(r: r, atoms: atoms));
			}
		}
		local Type is ty: (name: nm);
		ty:kind: kd;
		ty:params: ps;
		ty:hasFnParams: hasFp;
		ty:fnParams: fps;
		return ty;
	}

	local Function is writeSemType(BinaryWriter is w, SemType is st, [String] is atoms, Map of Int is atomIds){
		match st when [
			SemType:Empty: { w:writeByte(v: 0); },
			SemType:Prim: local Function(Primitive is kind){
				w:writeByte(v: 1);
				w:writeByte(v: primToByte(p: kind));
			},
			SemType:StrView: { w:writeByte(v: 2); },
			SemType:ArrayOf: local Function(SemType is elem){
				w:writeByte(v: 3);
				writeSemType(w: w, st: elem, atoms: atoms, atomIds: atomIds);
			},
			SemType:ListOf: local Function(SemType is elem){
				w:writeByte(v: 4);
				writeSemType(w: w, st: elem, atoms: atoms, atomIds: atomIds);
			},
			SemType:MapOf: local Function(SemType is key, SemType is val){
				w:writeByte(v: 5);
				writeSemType(w: w, st: key, atoms: atoms, atomIds: atomIds);
				writeSemType(w: w, st: val, atoms: atoms, atomIds: atomIds);
			},
			SemType:FnOf: local Function(SemType is ret, [SemType] is fnParams, Boolean is hasFnParams){
				w:writeByte(v: 6);
				writeSemType(w: w, st: ret, atoms: atoms, atomIds: atomIds);
				w:writeBool(v: hasFnParams);
				w:writeUVarint(v: fnParams:length());
				each fnParams { (SemType is fp)
					writeSemType(w: w, st: fp, atoms: atoms, atomIds: atomIds);
				}
			},
			SemType:Named: local Function([String] is path, [SemType] is params){
				w:writeByte(v: 7);
				writeAtomList(w: w, items: path, atoms: atoms, atomIds: atomIds);
				w:writeUVarint(v: params:length());
				each params { (SemType is p)
					writeSemType(w: w, st: p, atoms: atoms, atomIds: atomIds);
				}
			},
			SemType:UnionOf: local Function([SemType] is members){
				w:writeByte(v: 8);
				w:writeUVarint(v: members:length());
				each members { (SemType is m)
					writeSemType(w: w, st: m, atoms: atoms, atomIds: atomIds);
				}
			},
			SemType:ReadOnlyOf: local Function(SemType is inner){
				w:writeByte(v: 9);
				writeSemType(w: w, st: inner, atoms: atoms, atomIds: atomIds);
			},
			SemType:QueueOf: local Function(SemType is elem){
				w:writeByte(v: 10);
				writeSemType(w: w, st: elem, atoms: atoms, atomIds: atomIds);
			},
			SemType:AtomicOf: local Function(SemType is scalar){
				w:writeByte(v: 11);
				writeSemType(w: w, st: scalar, atoms: atoms, atomIds: atomIds);
			},
			SemType:LockedOf: local Function(SemType is inner){
				w:writeByte(v: 12);
				writeSemType(w: w, st: inner, atoms: atoms, atomIds: atomIds);
			}
		];
	}

	local Function of SemType is readSemType(BinaryReader is r, [String] is atoms){
		local Int is tag: r:readByteOr(default: 0);
		if { tag == 0 } then { return SemType:Empty; }
		if { tag == 1 } then { return SemType:Prim(kind: byteToPrim(b: r:readByteOr(default: 0))); }
		if { tag == 2 } then { return SemType:StrView; }
		if { tag == 3 } then { return SemType:ArrayOf(elem: readSemType(r: r, atoms: atoms)); }
		if { tag == 4 } then { return SemType:ListOf(elem: readSemType(r: r, atoms: atoms)); }
		if { tag == 5 } then {
			local SemType is k: readSemType(r: r, atoms: atoms);
			local SemType is v: readSemType(r: r, atoms: atoms);
			return SemType:MapOf(key: k, val: v);
		}
		if { tag == 6 } then {
			local SemType is ret: readSemType(r: r, atoms: atoms);
			local Boolean is hasFp: r:readBoolOr(default: false);
			local Int is nfp: readCount(r: r);
			local [SemType] is fps: [];
			times nfp { (Int is _i) fps:push(item: readSemType(r: r, atoms: atoms)); }
			return SemType:FnOf(ret: ret, fnParams: fps, hasFnParams: hasFp);
		}
		if { tag == 7 } then {
			local [String] is path: readAtomList(r: r, atoms: atoms);
			local Int is np: readCount(r: r);
			local [SemType] is ps: [];
			times np { (Int is _i) ps:push(item: readSemType(r: r, atoms: atoms)); }
			return SemType:Named(path: path, params: ps);
		}
		if { tag == 8 } then {
			local Int is nm: readCount(r: r);
			local [SemType] is ms: [];
			times nm { (Int is _i) ms:push(item: readSemType(r: r, atoms: atoms)); }
			return SemType:UnionOf(members: ms);
		}
		if { tag == 9 } then { return SemType:ReadOnlyOf(inner: readSemType(r: r, atoms: atoms)); }
		if { tag == 10 } then { return SemType:QueueOf(elem: readSemType(r: r, atoms: atoms)); }
		if { tag == 11 } then { return SemType:AtomicOf(scalar: readSemType(r: r, atoms: atoms)); }
		if { tag == 12 } then { return SemType:LockedOf(inner: readSemType(r: r, atoms: atoms)); }
		return SemType:Empty;
	}

	local Function is writeNamedArgs(BinaryWriter is w, [NamedArg] is args, [String] is atoms, Map of Int is atomIds){
		w:writeUVarint(v: args:length());
		each args { (NamedArg is a)
			writeAtom(w: w, s: a:name, atoms: atoms, atomIds: atomIds);
			writeExpr(w: w, expr: a:value, atoms: atoms, atomIds: atomIds);
		}
	}

	local Function of [NamedArg] is readNamedArgs(BinaryReader is r, [String] is atoms){
		local Int is n: readCount(r: r);
		local [NamedArg] is out: [];
		times n { (Int is _i)
			local String is nm: readAtom(r: r, atoms: atoms);
			local Expression is val: readExpr(r: r, atoms: atoms);
			out:push(item: NamedArg(name: nm, value: val));
		}
		return out;
	}

	local Function is writeParams(BinaryWriter is w, [Parameter] is params, [String] is atoms, Map of Int is atomIds){
		w:writeUVarint(v: params:length());
		each params { (Parameter is p)
			writeAtom(w: w, s: p:name, atoms: atoms, atomIds: atomIds);
			writeType(w: w, ty: p:paramType, atoms: atoms, atomIds: atomIds);
			local Int is pf: if({ p:hasDefault }, { 1 }, { 0 }) + if({ p:isVariadic }, { 2 }, { 0 });
			w:writeByte(v: pf);
			if { p:hasDefault } then {
				writeExpr(w: w, expr: p:defaultExpr, atoms: atoms, atomIds: atomIds);
			}
		}
	}

	local Function of [Parameter] is readParams(BinaryReader is r, [String] is atoms){
		local Int is n: readCount(r: r);
		local [Parameter] is out: [];
		times n { (Int is _i)
			local Parameter is p: ();
			p:name: readAtom(r: r, atoms: atoms);
			p:paramType: readType(r: r, atoms: atoms);
			local Int is pf: r:readByteOr(default: 0);
			p:hasDefault: (pf & 1) != 0;
			p:isVariadic: (pf & 2) != 0;
			if { p:hasDefault } then {
				p:defaultExpr: readExpr(r: r, atoms: atoms);
			}
			out:push(item: p);
		}
		return out;
	}

	local Function is writeExprMeta(BinaryWriter is w, Expression is expr, [String] is atoms, Map of Int is atomIds){
		local Int is fl: 0;
		if { expr:line != 0 || expr:col != 0 || expr:length != 0 } then { fl: fl | 1; }
		if { !expr:semType:isEmpty() } then { fl: fl | 2; }
		if { expr:usingAsAlias != '' } then { fl: fl | 4; }
		if { expr:parenthesized } then { fl: fl | 8; }
		if { expr:isConcurrentTask } then { fl: fl | 16; }
		if { expr:implicitCtorType != '' } then { fl: fl | 32; }
		if { expr:methodRefOwner != '' || expr:methodRefName != '' } then { fl: fl | 64; }
		if { expr:castTargetType:name != '' || expr:castTargetType:kind != TypeKind:NORMAL } then { fl: fl | 128; }
		if { expr:pathRootType != '' } then { fl: fl | 256; }
		w:writeUVarint(v: fl);
		if { (fl & 1) != 0 } then {
			w:writeUVarint(v: if({ expr:line >= 0 }, { expr:line }, { 0 }));
			w:writeUVarint(v: if({ expr:col >= 0 }, { expr:col }, { 0 }));
			w:writeUVarint(v: if({ expr:length >= 0 }, { expr:length }, { 0 }));
		}
		if { (fl & 2) != 0 } then { writeSemType(w: w, st: expr:semType, atoms: atoms, atomIds: atomIds); }
		if { (fl & 4) != 0 } then { writeAtom(w: w, s: expr:usingAsAlias, atoms: atoms, atomIds: atomIds); }
		if { (fl & 32) != 0 } then {
			writeAtom(w: w, s: expr:implicitCtorType, atoms: atoms, atomIds: atomIds);
			w:writeUVarint(v: if({ expr:implicitCtorOverload >= 0 }, { expr:implicitCtorOverload }, { 0 }));
			writeSemType(w: w, st: expr:implicitCtorInnerSem, atoms: atoms, atomIds: atomIds);
		}
		if { (fl & 64) != 0 } then {
			writeAtom(w: w, s: expr:methodRefOwner, atoms: atoms, atomIds: atomIds);
			writeAtom(w: w, s: expr:methodRefName, atoms: atoms, atomIds: atomIds);
			w:writeUVarint(v: if({ expr:methodRefOverload >= 0 }, { expr:methodRefOverload }, { 0 }));
			local Int is mrf: if({ expr:methodRefIsHeld }, { 1 }, { 0 })
				+ if({ expr:methodRefIsCtor }, { 2 }, { 0 })
				+ if({ expr:isSysAbiFnPtr }, { 4 }, { 0 });
			w:writeByte(v: mrf);
			w:writeVarint(v: expr:methodRefBoundArity);
		}
		if { (fl & 128) != 0 } then { writeType(w: w, ty: expr:castTargetType, atoms: atoms, atomIds: atomIds); }
		if { (fl & 256) != 0 } then { writeAtom(w: w, s: expr:pathRootType, atoms: atoms, atomIds: atomIds); }
	}

	local Function is readExprMeta(BinaryReader is r, Expression is expr, [String] is atoms){
		local Int is fl: r:readUVarintOr(default: 0);
		if { (fl & 1) != 0 } then {
			expr:line: r:readUVarintOr(default: 0);
			expr:col: r:readUVarintOr(default: 0);
			expr:length: r:readUVarintOr(default: 0);
		}
		if { (fl & 2) != 0 } then { expr:semType: readSemType(r: r, atoms: atoms); }
		if { (fl & 4) != 0 } then { expr:usingAsAlias: readAtom(r: r, atoms: atoms); }
		if { (fl & 8) != 0 } then { expr:parenthesized: true; }
		if { (fl & 16) != 0 } then { expr:isConcurrentTask: true; }
		if { (fl & 32) != 0 } then {
			expr:implicitCtorType: readAtom(r: r, atoms: atoms);
			expr:implicitCtorOverload: r:readUVarintOr(default: 0);
			expr:implicitCtorInnerSem: readSemType(r: r, atoms: atoms);
		}
		if { (fl & 64) != 0 } then {
			expr:methodRefOwner: readAtom(r: r, atoms: atoms);
			expr:methodRefName: readAtom(r: r, atoms: atoms);
			expr:methodRefOverload: r:readUVarintOr(default: 0);
			local Int is mrf: r:readByteOr(default: 0);
			expr:methodRefIsHeld: (mrf & 1) != 0;
			expr:methodRefIsCtor: (mrf & 2) != 0;
			expr:isSysAbiFnPtr: (mrf & 4) != 0;
			expr:methodRefBoundArity: r:readVarintOr(default: -1);
		}
		if { (fl & 128) != 0 } then { expr:castTargetType: readType(r: r, atoms: atoms); }
		if { (fl & 256) != 0 } then { expr:pathRootType: readAtom(r: r, atoms: atoms); }
	}

	local Function of Int is controlKindToByte(ControlKind is k){
		return match k when [
			ControlKind:NONE: { 0 }, ControlKind:BRANCH_IF: { 1 }, ControlKind:BRANCH_TRY: { 2 }, ControlKind:BRANCH_MATCH: { 3 }, ControlKind:NORETURN: { 4 }
		];
	}

	local Function of ControlKind is byteToControlKind(Int is b){
		local [ControlKind] is tbl: [ControlKind:NONE, ControlKind:BRANCH_IF, ControlKind:BRANCH_TRY, ControlKind:BRANCH_MATCH, ControlKind:NORETURN];
		if { b >= 0 && b < tbl:length() } then {
			return tbl:get(index: b, default: ControlKind:NONE);
		}
		return ControlKind:NONE;
	}

	local Function is writeCallData(BinaryWriter is w, CallData is call, [String] is atoms, Map of Int is atomIds){
		writeExpr(w: w, expr: call:target, atoms: atoms, atomIds: atomIds);
		writeAtom(w: w, s: call:name, atoms: atoms, atomIds: atomIds);
		writeNamedArgs(w: w, args: call:args, atoms: atoms, atomIds: atomIds);
		writeAtom(w: w, s: call:bareProvider, atoms: atoms, atomIds: atomIds);
		local Int is cf: if({ call:isBareCall }, { 1 }, { 0 })
			+ if({ call:isInfixCall }, { 2 }, { 0 })
			+ if({ call:isImplicitCtor }, { 4 }, { 0 })
			+ if({ call:endedWithBlock }, { 8 }, { 0 })
			+ if({ call:scopedRemainder }, { 16 }, { 0 });
		w:writeByte(v: cf);
		w:writeUVarint(v: if({ call:overloadIndex >= 0 }, { call:overloadIndex }, { 0 }));
		w:writeByte(v: controlKindToByte(k: call:controlKind) + if({ call:isTotalBranch }, { 128 }, { 0 }));
	}

	local Function of CallData is readCallData(BinaryReader is r, [String] is atoms){
		local Expression is target: readExpr(r: r, atoms: atoms);
		local String is nm: readAtom(r: r, atoms: atoms);
		local [NamedArg] is args: readNamedArgs(r: r, atoms: atoms);
		local CallData is call: (target: target, name: nm, args: args);
		call:bareProvider: readAtom(r: r, atoms: atoms);
		local Int is cf: r:readByteOr(default: 0);
		call:isBareCall: (cf & 1) != 0;
		call:isInfixCall: (cf & 2) != 0;
		call:isImplicitCtor: (cf & 4) != 0;
		call:endedWithBlock: (cf & 8) != 0;
		call:scopedRemainder: (cf & 16) != 0;
		call:overloadIndex: r:readUVarintOr(default: 0);
		local Int is ck: r:readByteOr(default: 0);
		call:controlKind: byteToControlKind(b: ck & 127);
		call:isTotalBranch: (ck & 128) != 0;
		return call;
	}

	local Function is writeExpr(BinaryWriter is w, Expression is expr, [String] is atoms, Map of Int is atomIds){
		match expr when [
			Expression:StringLit: local Function(String is value){
				w:writeByte(v: 0);
				writeAtom(w: w, s: value, atoms: atoms, atomIds: atomIds);
			},
			Expression:NumberLit: local Function(Int is value, String is text){
				w:writeByte(v: 1);
				w:writeVarint(v: value);
				writeAtom(w: w, s: text, atoms: atoms, atomIds: atomIds);
			},
			Expression:FloatLit: local Function(String is text){
				w:writeByte(v: 2);
				writeAtom(w: w, s: text, atoms: atoms, atomIds: atomIds);
			},
			Expression:BoolLit: local Function(Boolean is value){
				w:writeByte(v: 3);
				w:writeBool(v: value);
			},
			Expression:Ident: local Function(String is name){
				w:writeByte(v: 4);
				writeAtom(w: w, s: name, atoms: atoms, atomIds: atomIds);
			},
			Expression:Path: local Function([String] is segments){
				w:writeByte(v: 5);
				writeAtomList(w: w, items: segments, atoms: atoms, atomIds: atomIds);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				w:writeByte(v: 6);
				w:writeUVarint(v: items:length());
				each items { (Expression is it) writeExpr(w: w, expr: it, atoms: atoms, atomIds: atomIds); }
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				w:writeByte(v: 7);
				w:writeUVarint(v: keys:length());
				range 0 keys:length() { (Int is mi)
					writeExpr(w: w, expr: keys:get(index: mi), atoms: atoms, atomIds: atomIds);
					writeExpr(w: w, expr: values:get(index: mi), atoms: atoms, atomIds: atomIds);
				}
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				w:writeByte(v: 8);
				writeExpr(w: w, expr: inner, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: target, atoms: atoms, atomIds: atomIds);
				w:writeUVarint(v: args:length());
				each args { (Expression is a) writeExpr(w: w, expr: a, atoms: atoms, atomIds: atomIds); }
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				w:writeByte(v: 9);
				writeExpr(w: w, expr: target, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: fieldName, atoms: atoms, atomIds: atomIds);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				w:writeByte(v: 10);
				writeExpr(w: w, expr: target, atoms: atoms, atomIds: atomIds);
				writeExpr(w: w, expr: index, atoms: atoms, atomIds: atomIds);
			},
			Expression:Call: local Function(CallData is call){
				w:writeByte(v: 11);
				writeCallData(w: w, call: call, atoms: atoms, atomIds: atomIds);
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				w:writeByte(v: 12);
				writeAtom(w: w, s: op, atoms: atoms, atomIds: atomIds);
				writeExpr(w: w, expr: left, atoms: atoms, atomIds: atomIds);
				writeExpr(w: w, expr: right, atoms: atoms, atomIds: atomIds);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				w:writeByte(v: 13);
				writeAtom(w: w, s: op, atoms: atoms, atomIds: atomIds);
				writeExpr(w: w, expr: operand, atoms: atoms, atomIds: atomIds);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				w:writeByte(v: 14);
				writeType(w: w, ty: returnType, atoms: atoms, atomIds: atomIds);
				writeParams(w: w, params: params, atoms: atoms, atomIds: atomIds);
				writeStmtList(w: w, stmts: body, atoms: atoms, atomIds: atomIds);
			},
			Expression:AnonClass: local Function(ClassInfo is cls, [NamedArg] is inputArgs){
				w:writeByte(v: 15);
				writeClass(w: w, cls: cls, includeBodies: true, atoms: atoms, atomIds: atomIds);
				writeNamedArgs(w: w, args: inputArgs, atoms: atoms, atomIds: atomIds);
			},
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				w:writeByte(v: 16);
				writeAtom(w: w, s: className, atoms: atoms, atomIds: atomIds);
				writeNamedArgs(w: w, args: args, atoms: atoms, atomIds: atomIds);
			},
			Expression:Unknown: { w:writeByte(v: 17); }
		];
		writeExprMeta(w: w, expr: expr, atoms: atoms, atomIds: atomIds);
	}

	local Function of Expression is readExprBody(BinaryReader is r, Int is tag, [String] is atoms){
		if { tag == 0 } then { return Expression:StringLit(value: readAtom(r: r, atoms: atoms)); }
		if { tag == 1 } then {
			local Int is v: r:readVarintOr(default: 0);
			return Expression:NumberLit(value: v, text: readAtom(r: r, atoms: atoms));
		}
		if { tag == 2 } then { return Expression:FloatLit(text: readAtom(r: r, atoms: atoms)); }
		if { tag == 3 } then { return Expression:BoolLit(value: r:readBoolOr(default: false)); }
		if { tag == 4 } then { return Expression:Ident(name: readAtom(r: r, atoms: atoms)); }
		if { tag == 5 } then { return Expression:Path(segments: readAtomList(r: r, atoms: atoms)); }
		if { tag == 6 } then {
			local Int is ni: readCount(r: r);
			local [Expression] is items: [];
			times ni { (Int is _i) items:push(item: readExpr(r: r, atoms: atoms)); }
			return Expression:ArrayLit(items: items);
		}
		if { tag == 7 } then {
			local Int is nm: readCount(r: r);
			local [Expression] is ks: [];
			local [Expression] is vs: [];
			times nm { (Int is _i)
				ks:push(item: readExpr(r: r, atoms: atoms));
				vs:push(item: readExpr(r: r, atoms: atoms));
			}
			return Expression:MapLit(keys: ks, values: vs);
		}
		if { tag == 8 } then {
			local Expression is inner: readExpr(r: r, atoms: atoms);
			local String is target: readAtom(r: r, atoms: atoms);
			local Int is na: readCount(r: r);
			local [Expression] is args: [];
			times na { (Int is _i) args:push(item: readExpr(r: r, atoms: atoms)); }
			return Expression:Cast(inner: inner, target: target, args: args);
		}
		if { tag == 9 } then {
			local Expression is t: readExpr(r: r, atoms: atoms);
			return Expression:FieldAccess(target: t, fieldName: readAtom(r: r, atoms: atoms));
		}
		if { tag == 10 } then {
			local Expression is t2: readExpr(r: r, atoms: atoms);
			return Expression:Index(target: t2, index: readExpr(r: r, atoms: atoms));
		}
		if { tag == 11 } then { return Expression:Call(call: readCallData(r: r, atoms: atoms)); }
		if { tag == 12 } then {
			local String is op: readAtom(r: r, atoms: atoms);
			local Expression is l: readExpr(r: r, atoms: atoms);
			return Expression:Binary(op: op, left: l, right: readExpr(r: r, atoms: atoms));
		}
		if { tag == 13 } then {
			local String is uop: readAtom(r: r, atoms: atoms);
			return Expression:Unary(op: uop, operand: readExpr(r: r, atoms: atoms));
		}
		if { tag == 14 } then {
			local Type is rt: readType(r: r, atoms: atoms);
			local [Parameter] is ps: readParams(r: r, atoms: atoms);
			return Expression:AnonFn(returnType: rt, params: ps, body: readStmtList(r: r, atoms: atoms));
		}
		if { tag == 15 } then {
			local ClassInfo is cls: readClass(r: r, atoms: atoms);
			return Expression:AnonClass(cls: cls, inputArgs: readNamedArgs(r: r, atoms: atoms));
		}
		if { tag == 16 } then {
			local String is cn: readAtom(r: r, atoms: atoms);
			return Expression:UsingAs(className: cn, args: readNamedArgs(r: r, atoms: atoms));
		}
		return Expression:Unknown;
	}

	local Function of Expression is readExpr(BinaryReader is r, [String] is atoms){
		local Int is tag: r:readByteOr(default: 17);
		local Expression is expr: readExprBody(r: r, tag: tag, atoms: atoms);
		readExprMeta(r: r, expr: expr, atoms: atoms);
		return expr;
	}

	local Function is writeStmt(BinaryWriter is w, Statement is stmt, [String] is atoms, Map of Int is atomIds){
		match stmt when [
			Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
				w:writeByte(v: 0);
				writeAtomList(w: w, items: modifiers, atoms: atoms, atomIds: atomIds);
				writeType(w: w, ty: varType, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: varName, atoms: atoms, atomIds: atomIds);
				w:writeBool(v: hasInit);
				if { hasInit } then { writeExpr(w: w, expr: initExpr, atoms: atoms, atomIds: atomIds); }
			},
			Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
				w:writeByte(v: 1);
				writeExpr(w: w, expr: assignTarget, atoms: atoms, atomIds: atomIds);
				writeExpr(w: w, expr: assignValue, atoms: atoms, atomIds: atomIds);
			},
			Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
				w:writeByte(v: 2);
				w:writeBool(v: hasReturnExpr);
				if { hasReturnExpr } then { writeExpr(w: w, expr: returnExpr, atoms: atoms, atomIds: atomIds); }
			},
			Statement:ClassDecl: local Function(ClassInfo is nestedClass){
				w:writeByte(v: 3);
				writeClass(w: w, cls: nestedClass, includeBodies: true, atoms: atoms, atomIds: atomIds);
			},
			Statement:Expr: local Function(Expression is exprStmt){
				w:writeByte(v: 4);
				writeExpr(w: w, expr: exprStmt, atoms: atoms, atomIds: atomIds);
			},
			Statement:Forward: local Function([NamedArg] is forwardArgs){
				w:writeByte(v: 5);
				writeNamedArgs(w: w, args: forwardArgs, atoms: atoms, atomIds: atomIds);
			}
		];
		w:writeUVarint(v: if({ stmt:line >= 0 }, { stmt:line }, { 0 }));
		w:writeUVarint(v: if({ stmt:col >= 0 }, { stmt:col }, { 1 }));
	}

	local Function of Statement is readStmt(BinaryReader is r, [String] is atoms){
		local Int is tag: r:readByteOr(default: 4);
		local Statement is st: Statement:Expr(exprStmt: Expression:Unknown);
		if { tag == 0 } then {
			local [String] is mods: readAtomList(r: r, atoms: atoms);
			local Type is vt: readType(r: r, atoms: atoms);
			local String is vn: readAtom(r: r, atoms: atoms);
			local Boolean is hi: r:readBoolOr(default: false);
			local Expression is ie: if({ hi }, { readExpr(r: r, atoms: atoms) }, { Expression:Unknown });
			st: Statement:VarDecl(modifiers: mods, varType: vt, varName: vn, initExpr: ie, hasInit: hi);
		} else if { tag == 1 } then {
			local Expression is at: readExpr(r: r, atoms: atoms);
			st: Statement:Assign(assignTarget: at, assignValue: readExpr(r: r, atoms: atoms));
		} else if { tag == 2 } then {
			local Boolean is hr: r:readBoolOr(default: false);
			local Expression is re: if({ hr }, { readExpr(r: r, atoms: atoms) }, { Expression:Unknown });
			st: Statement:Return(returnExpr: re, hasReturnExpr: hr);
		} else if { tag == 3 } then {
			st: Statement:ClassDecl(nestedClass: readClass(r: r, atoms: atoms));
		} else if { tag == 4 } then {
			st: Statement:Expr(exprStmt: readExpr(r: r, atoms: atoms));
		} else if { tag == 5 } then {
			st: Statement:Forward(forwardArgs: readNamedArgs(r: r, atoms: atoms));
		}
		st:line: r:readUVarintOr(default: 0);
		st:col: r:readUVarintOr(default: 1);
		return st;
	}

	local Function is writeStmtList(BinaryWriter is w, [Statement] is stmts, [String] is atoms, Map of Int is atomIds){
		w:writeUVarint(v: stmts:length());
		each stmts { (Statement is s)
			writeStmt(w: w, stmt: s, atoms: atoms, atomIds: atomIds);
		}
	}

	local Function of [Statement] is readStmtList(BinaryReader is r, [String] is atoms){
		local Int is n: readCount(r: r);
		local [Statement] is out: [];
		times n { (Int is _i)
			if { !streamTruncated && r:remaining() > 0 } then {
				out:push(item: readStmt(r: r, atoms: atoms));
			} else {
				streamTruncated: true;
			}
		}
		return out;
	}

	local Function of Boolean is stmtsHaveCallerControl([Statement] is stmts){
		local Boolean is hit: false;
		times stmts:length() { (Int is i)
			if { !hit } then {
				match stmts:get(index: i) when [
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is ie, Boolean is hi){
						if { hi && exprHasCallerControl(expr: ie) } then { hit: true; }
					},
					Statement:Assign: local Function(Expression is tg, Expression is ve){
						if { exprHasCallerControl(expr: tg) || exprHasCallerControl(expr: ve) } then { hit: true; }
					},
					Statement:Return: local Function(Expression is re, Boolean is hr){
						if { hr && exprHasCallerControl(expr: re) } then { hit: true; }
					},
					Statement:Expr: local Function(Expression is e){
						if { exprHasCallerControl(expr: e) } then { hit: true; }
					},
					else: {}
				]
			}
		}
		return hit;
	}

	local Function of Boolean is exprHasCallerControl(Expression is expr){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				if { cd:name == 'returnCaller' || cd:name == 'breakLoop' || cd:name == 'continueLoop' } then {
					return true;
				}
				if { !cd:isBareCall && exprHasCallerControl(expr: cd:target) } then { return true; }
				local Boolean is hit: false;
				times cd:args:length() { (Int is ai)
					if { !hit && exprHasCallerControl(expr: cd:args:get(index: ai):value) } then { hit: true; }
				}
				return hit;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsHaveCallerControl(stmts: body);
			},
			Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is vs){
				local Boolean is hit: false;
				times vs:length() { (Int is i)
					if { !hit && exprHasCallerControl(expr: vs:get(index: i)) } then { hit: true; }
				}
				return hit;
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _t, [Expression] is _a){
				return exprHasCallerControl(expr: inner);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return exprHasCallerControl(expr: l) || exprHasCallerControl(expr: r);
			},
			Expression:Unary: local Function of Boolean(String is _op, Expression is op){
				return exprHasCallerControl(expr: op);
			},
			else: { false }
		]);
	}

	local Function of Boolean is methodNeedsBodyForInterface(Member is m){
		if { m:isScopeTemplate } then { return true; }
		if { m:explicitTypeParams:length() > 0 } then { return true; }
		if { m:params:length() == 1 && m:params:get(index: 0):isVariadic } then { return true; }
		local Boolean is hasFnParam: false;
		each m:params { (Parameter is p)
			if { p:paramType:name == 'Function' || p:paramType:hasFnParams } then { hasFnParam: true; }
		}
		if { hasFnParam } then { return true; }
		return m:body:length() > 0 && stmtsHaveCallerControl(stmts: m:body);
	}

	local Function is writeMember(BinaryWriter is w, Member is m, Boolean is includeBodies, [String] is boundTypeParams, [String] is atoms, Map of Int is atomIds){
		w:writeByte(v: memberKindToByte(k: m:kind));
		w:writeUVarint(v: if({ m:line >= 0 }, { m:line }, { 0 }));
		writeAtom(w: w, s: m:sourceFile, atoms: atoms, atomIds: atomIds);
		writeAtomList(w: w, items: m:modifiers, atoms: atoms, atomIds: atomIds);
		writeType(w: w, ty: m:memberType, atoms: atoms, atomIds: atomIds);
		writeAtom(w: w, s: m:name, atoms: atoms, atomIds: atomIds);
		if { m:kind == MemberKind:METHOD } then {
			writeParams(w: w, params: m:params, atoms: atoms, atomIds: atomIds);
			writeAtomList(w: w, items: m:explicitTypeParams, atoms: atoms, atomIds: atomIds);
			local Boolean is keepGenericBody: !m:isAbstract && m:isGenericTemplate(boundTypeParams: boundTypeParams);
			local Boolean is keepBody: includeBodies || keepGenericBody || methodNeedsBodyForInterface(m: m);
			local Int is mf: if({ m:isAbstract }, { 1 }, { 0 }) + if({ keepBody }, { 2 }, { 0 })
				+ ((m:cachedPurity & 3) << 2) + if({ m:isScopeTemplate }, { 16 }, { 0 });
			w:writeByte(v: mf);
			w:writeUVarint(v: if({ m:cachedSyncCbMask >= 0 }, { m:cachedSyncCbMask + 1 }, { 0 }));
			w:writeUVarint(v: if({ m:cachedMutParamMask >= 0 }, { m:cachedMutParamMask + 1 }, { 0 }));
			w:writeUVarint(v: if({ m:cachedEscapeParamMask >= 0 }, { m:cachedEscapeParamMask + 1 }, { 0 }));
			if { keepBody } then {
				writeStmtList(w: w, stmts: m:body, atoms: atoms, atomIds: atomIds);
			}
			return;
		}
		if { m:kind == MemberKind:FIELD } then {
			w:writeBool(v: m:hasInit);
			if { m:hasInit } then {
				writeExpr(w: w, expr: m:initExpr, atoms: atoms, atomIds: atomIds);
			}
			return;
		}
		if { m:kind == MemberKind:CLASS || m:kind == MemberKind:ENUM } then {
			writeClass(w: w, cls: m:nestedClass, includeBodies: includeBodies, atoms: atoms, atomIds: atomIds);
		}
	}

	local Function of Member is readMember(BinaryReader is r, [String] is atoms){
		local Member is m: ();
		m:kind: byteToMemberKind(b: r:readByteOr(default: 1));
		m:line: r:readUVarintOr(default: 0);
		m:sourceFile: readAtom(r: r, atoms: atoms);
		m:modifiers: readAtomList(r: r, atoms: atoms);
		m:memberType: readType(r: r, atoms: atoms);
		m:name: readAtom(r: r, atoms: atoms);
		if { m:kind == MemberKind:METHOD } then {
			m:params: readParams(r: r, atoms: atoms);
			m:explicitTypeParams: readAtomList(r: r, atoms: atoms);
			local Int is mf: r:readByteOr(default: 0);
			m:isAbstract: (mf & 1) != 0;
			m:cachedPurity: (mf >> 2) & 3;
			m:isScopeTemplate: (mf & 16) != 0;
			local Int is rawSyncM: r:readUVarintOr(default: 0);
			local Int is rawMutM: r:readUVarintOr(default: 0);
			local Int is rawEscM: r:readUVarintOr(default: 0);
			m:cachedSyncCbMask: if({ rawSyncM > 0 }, { rawSyncM - 1 }, { -1 });
			m:cachedMutParamMask: if({ rawMutM > 0 }, { rawMutM - 1 }, { -1 });
			m:cachedEscapeParamMask: if({ rawEscM > 0 }, { rawEscM - 1 }, { -1 });
			if { (mf & 2) != 0 } then {
				m:body: readStmtList(r: r, atoms: atoms);
			}
			return m;
		}
		if { m:kind == MemberKind:FIELD } then {
			m:hasInit: r:readBoolOr(default: false);
			if { m:hasInit } then {
				m:initExpr: readExpr(r: r, atoms: atoms);
			}
			return m;
		}
		if { m:kind == MemberKind:CLASS || m:kind == MemberKind:ENUM } then {
			m:nestedClass: readClass(r: r, atoms: atoms);
		}
		return m;
	}

	local Function of Boolean is typeUsesScope(Type is ty){
		if { ty:isSelfType() || ty:name == 'BackingType' } then { return true; }
		local Boolean is hit: false;
		each ty:params { (Type is p)
			if { !hit && typeUsesScope(ty: p) } then { hit: true; }
		}
		return hit;
	}

	local Function of Boolean is classHasScopeTemplateSignature(ClassInfo is cls){
		local Boolean is hit: false;
		each cls:members { (Member is m)
			if { !hit && m:kind == MemberKind:METHOD && m:body:length() > 0 } then {
				if { typeUsesScope(ty: m:memberType) } then { hit: true; }
				each m:params { (Parameter is p)
					if { !hit && typeUsesScope(ty: p:paramType) } then { hit: true; }
				}
			}
		}
		return hit;
	}

	local Function is writeClass(BinaryWriter is w, ClassInfo is cls, Boolean is includeBodies, [String] is atoms, Map of Int is atomIds){
		writeAtom(w: w, s: cls:name, atoms: atoms, atomIds: atomIds);
		writeAtom(w: w, s: cls:declKind, atoms: atoms, atomIds: atomIds);
		writeAtom(w: w, s: cls:outerName, atoms: atoms, atomIds: atomIds);
		writeAtom(w: w, s: cls:outerNamespace, atoms: atoms, atomIds: atomIds);
		w:writeUVarint(v: if({ cls:line >= 0 }, { cls:line }, { 0 }));
		writeAtom(w: w, s: cls:sourceFile, atoms: atoms, atomIds: atomIds);
		writeAtom(w: w, s: cls:baseClass, atoms: atoms, atomIds: atomIds);
		writeAtomList(w: w, items: cls:baseClasses, atoms: atoms, atomIds: atomIds);
		w:writeUVarint(v: cls:baseTypeNodes:length());
		each cls:baseTypeNodes { (Type is bt)
			writeType(w: w, ty: bt, atoms: atoms, atomIds: atomIds);
		}
		w:writeBool(v: cls:isAnonymous);
		w:writeBool(v: cls:isContained);
		w:writeBool(v: cls:isValueType);
		w:writeBool(v: cls:hasScopeTemplate);
		writeAtom(w: w, s: cls:enumBackingType, atoms: atoms, atomIds: atomIds);
		writeAtomList(w: w, items: cls:enumVariantNames, atoms: atoms, atomIds: atomIds);
		w:writeUVarint(v: cls:enumVariantTags:length());
		each cls:enumVariantTags { (Expression is vt)
			writeExpr(w: w, expr: vt, atoms: atoms, atomIds: atomIds);
		}
		writeAtomList(w: w, items: cls:typeParams, atoms: atoms, atomIds: atomIds);
		w:writeUVarint(v: cls:typeParamDefaults:length());
		each cls:typeParamDefaults { (Type is td)
			writeType(w: w, ty: td, atoms: atoms, atomIds: atomIds);
		}
		local Boolean is isInlineCtrl: cls:name == 'Loops' || cls:name == 'Conditional'
			|| cls:name == 'Iterator' || cls:name == 'Control';
		local Boolean is keepBodies: includeBodies || isInlineCtrl
			|| cls:hasScopeTemplate || cls:declKind == 'Object' || classHasScopeTemplateSignature(cls: cls);
		w:writeBool(v: !keepBodies);
		if { !keepBodies } then {
			w:writeBool(v: cls:hasSurfaceDeps);
			if { cls:hasSurfaceDeps } then {
				writeAtomList(w: w, items: cls:surfaceDeps, atoms: atoms, atomIds: atomIds);
			}
		}
		local [Member] is persistMembers: [];
		local Map of Boolean is tplNames: Map();
		each cls:scopeTemplates { (Member is tm)
			tplNames:set(key: tm:name, value: true);
			persistMembers:push(item: tm);
		}
		each cls:members { (Member is m)
			if { !(m:kind == MemberKind:FIELD && m:name:startsWith(prefix: '_import_'))
				&& !(m:kind == MemberKind:METHOD && tplNames:has(key: m:name)) } then {
				persistMembers:push(item: m);
			}
		}
		w:writeUVarint(v: persistMembers:length());
		each persistMembers { (Member is m)
			writeMember(w: w, m: m, includeBodies: keepBodies, boundTypeParams: cls:typeParams, atoms: atoms, atomIds: atomIds);
		}
	}

	local Function of ClassInfo is readClass(BinaryReader is r, [String] is atoms){
		local String is nm: readAtom(r: r, atoms: atoms);
		local String is dk: readAtom(r: r, atoms: atoms);
		local String is onm: readAtom(r: r, atoms: atoms);
		local String is ons: readAtom(r: r, atoms: atoms);
		local Int is ln: r:readUVarintOr(default: 0);
		local String is sf: readAtom(r: r, atoms: atoms);
		local String is bc: readAtom(r: r, atoms: atoms);
		local [String] is bcs: readAtomList(r: r, atoms: atoms);
		local Int is nbt: readCount(r: r);
		local [Type] is bts: [];
		times nbt { (Int is _i) bts:push(item: readType(r: r, atoms: atoms)); }
		local Boolean is anon: r:readBoolOr(default: false);
		local Boolean is cont: r:readBoolOr(default: false);
		local Boolean is valTy: r:readBoolOr(default: false);
		local Boolean is hasScTpl: r:readBoolOr(default: false);
		local String is enumBt: readAtom(r: r, atoms: atoms);
		local [String] is enumVns: readAtomList(r: r, atoms: atoms);
		local Int is nvt: readCount(r: r);
		local [Expression] is enumVts: [];
		times nvt { (Int is _i) enumVts:push(item: readExpr(r: r, atoms: atoms)); }
		local [String] is tps: readAtomList(r: r, atoms: atoms);
		local Int is ntd: readCount(r: r);
		local [Type] is tds: [];
		times ntd { (Int is _i) tds:push(item: readType(r: r, atoms: atoms)); }
		local Boolean is omitted: r:readBoolOr(default: false);
		local Boolean is hasSurf: false;
		local [String] is surfDeps: [];
		if { omitted } then {
			hasSurf: r:readBoolOr(default: false);
			if { hasSurf } then {
				surfDeps: readAtomList(r: r, atoms: atoms);
			}
		}
		local Int is nm2: readCount(r: r);
		local [Member] is ms: [];
		times nm2 { (Int is _i) ms:push(item: readMember(r: r, atoms: atoms)); }
		local ClassInfo is cls: (name: nm, baseClass: bc, members: ms);
		cls:declKind: dk;
		cls:outerName: onm;
		cls:outerNamespace: ons;
		cls:line: ln;
		cls:sourceFile: sf;
		cls:baseClasses: bcs;
		cls:baseTypeNodes: bts;
		cls:isAnonymous: anon;
		cls:isContained: cont;
		cls:isValueType: valTy;
		cls:hasScopeTemplate: hasScTpl;
		cls:enumBackingType: enumBt;
		cls:enumVariantNames: enumVns;
		cls:enumVariantTags: enumVts;
		cls:bodiesOmitted: omitted;
		cls:hasSurfaceDeps: hasSurf;
		cls:surfaceDeps: surfDeps;
		cls:typeParams: tps;
		cls:typeParamDefaults: tds;
		return cls;
	}

	## Encodes [classes] into a self-contained binary AST blob.
	## When [includeMethodBodies] is false, non-generic method bodies are omitted
	## while generic template classes and generic methods retain their bodies.
	Function of String is encodeClasses([ClassInfo] is classes, Boolean is includeMethodBodies: true){
		local [String] is atoms: [];
		local Map of Int is atomIds: Map();
		local BinaryWriter is bodyW: (initialCapacity: 8192);
		bodyW:writeUVarint(v: classes:length());
		each classes { (ClassInfo is cls)
			writeClass(w: bodyW, cls: cls, includeBodies: includeMethodBodies, atoms: atoms, atomIds: atomIds);
		}
		local String is bodyBytes: bodyW:toString();
		local BinaryWriter is outW: (initialCapacity: bodyBytes:length() + 4096);
		outW:writeHeader(magic: magic, version: version);
		writeStringTable(w: outW, items: atoms);
		outW:writeRawBytes(raw: bodyBytes);
		return outW:toString();
	}

	## Decodes a binary blob produced by [encodeClasses]. Returns an empty list on error.
	Function of [ClassInfo] is decodeClasses(String is data){
		streamTruncated: false;
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: magic, default: 0) != version } then {
			return [];
		}
		local [String] is atoms: readStringTable(r: r);
		local Int is n: readCount(r: r);
		local [ClassInfo] is out: [];
		times n { (Int is _i)
			if { !streamTruncated && r:remaining() > 0 } then {
				out:push(item: readClass(r: r, atoms: atoms));
			} else {
				streamTruncated: true;
			}
		}
		if { streamTruncated || r:hasError() || r:remaining() != 0 } then { return []; }
		return out;
	}

	## Encodes a single [Statement] into a binary blob.
	Function of String is encodeStatement(Statement is stmt){
		local [String] is atoms: [];
		local Map of Int is atomIds: Map();
		local BinaryWriter is bodyW: (initialCapacity: 256);
		writeStmt(w: bodyW, stmt: stmt, atoms: atoms, atomIds: atomIds);
		local String is bodyBytes: bodyW:toString();
		local BinaryWriter is outW: (initialCapacity: bodyBytes:length() + 256);
		outW:writeHeader(magic: magic, version: version);
		writeStringTable(w: outW, items: atoms);
		outW:writeRawBytes(raw: bodyBytes);
		return outW:toString();
	}

	## Decodes a single [Statement] from a blob produced by [encodeStatement].
	Function of Statement is decodeStatement(String is data){
		streamTruncated: false;
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: magic, default: 0) != version } then {
			return Statement:Expr(exprStmt: Expression:Unknown);
		}
		local [String] is atoms: readStringTable(r: r);
		if { streamTruncated || r:remaining() == 0 } then {
			return Statement:Expr(exprStmt: Expression:Unknown);
		}
		local Statement is st: readStmt(r: r, atoms: atoms);
		if { streamTruncated || r:hasError() || r:remaining() != 0 } then {
			return Statement:Expr(exprStmt: Expression:Unknown);
		}
		return st;
	}

	## Encodes a single [Expression] into a binary blob.
	Function of String is encodeExpression(Expression is expr){
		local [String] is atoms: [];
		local Map of Int is atomIds: Map();
		local BinaryWriter is bodyW: (initialCapacity: 256);
		writeExpr(w: bodyW, expr: expr, atoms: atoms, atomIds: atomIds);
		local String is bodyBytes: bodyW:toString();
		local BinaryWriter is outW: (initialCapacity: bodyBytes:length() + 256);
		outW:writeHeader(magic: magic, version: version);
		writeStringTable(w: outW, items: atoms);
		outW:writeRawBytes(raw: bodyBytes);
		return outW:toString();
	}

	## Decodes a single [Expression] from a blob produced by [encodeExpression].
	Function of Expression is decodeExpression(String is data){
		streamTruncated: false;
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: magic, default: 0) != version } then {
			return Expression:Unknown;
		}
		local [String] is atoms: readStringTable(r: r);
		if { streamTruncated || r:remaining() == 0 } then {
			return Expression:Unknown;
		}
		local Expression is ex: readExpr(r: r, atoms: atoms);
		if { streamTruncated || r:hasError() || r:remaining() != 0 } then {
			return Expression:Unknown;
		}
		return ex;
	}
}
