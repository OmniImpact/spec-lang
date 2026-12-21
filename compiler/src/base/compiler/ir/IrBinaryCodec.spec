#! Package base:compiler:ir
#! Binary serializer and deserializer for Spec IR functions and their referenced string literals.

Class is IrBinaryCodec{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrParam, IrDebugVar, IrType]],
		['base', 'data', [BinaryWriter, BinaryReader]],
		['base', 'struct', Map],
		['base', 'iterator']
	];

	String is magic: 'SPIR';
	Int is version: 3;
	String is metaMagic: 'SPIM';
	Int is metaVersion: 13;
	Int is lastDecodedShardCount: 1;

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
		if { id >= 0 && id < atoms:length() } then {
			return atoms:get(index: id);
		}
		return '';
	}

	local Function is writeTypeList(BinaryWriter is w, [IrType] is tys){
		w:writeUVarint(v: tys:length());
		each tys { (IrType is ty)
			w:writeByte(v: typeToByte(ty: ty));
		}
	}

	local Function of [IrType] is readTypeList(BinaryReader is r){
		local Int is n: r:readUVarintOr(default: 0);
		local [IrType] is out: [];
		times n { (Int is _i)
			out:push(item: byteToType(b: r:readByteOr(default: 0)));
		}
		return out;
	}

	local Function is writeAtomList(BinaryWriter is w, [String] is items, [String] is atoms, Map of Int is atomIds){
		w:writeUVarint(v: items:length());
		each items { (String is s)
			writeAtom(w: w, s: s, atoms: atoms, atomIds: atomIds);
		}
	}

	local Function of [String] is readAtomList(BinaryReader is r, [String] is atoms){
		local Int is n: r:readUVarintOr(default: 0);
		local [String] is out: [];
		times n { (Int is _i)
			out:push(item: readAtom(r: r, atoms: atoms));
		}
		return out;
	}

	local Function is writeStringList(BinaryWriter is w, [String] is items){
		w:writeUVarint(v: items:length());
		each items { (String is s)
			w:writeString(s: s);
		}
	}

	local Function of [String] is readStringList(BinaryReader is r){
		local Int is n: r:readUVarintOr(default: 0);
		local [String] is out: [];
		times n { (Int is _i)
			out:push(item: r:readStringOr(default: ''));
		}
		return out;
	}

	local Function of Int is parseNonNegInt(String is s){
		if { s:length() == 0 } then { return -1; }
		local Int is val: 0;
		times s:length() { (Int is i)
			local Int is b: s:byteAt(index: i);
			if { b < 48 || b > 57 } then { return -1; }
			val: val * 10 + (b - 48);
		}
		return val;
	}

	local Function of Int is internLocalStr(
		Int is globalId,
		[String] is modStrings,
		[String] is localStrings,
		Map of Int is strRemap
	){
		local String is key: "{{globalId}}";
		if { strRemap:has(key: key) } then {
			return strRemap:get(key: key, default: 0);
		}
		local String is val: if({ globalId >= 0 && globalId < modStrings:length() }, {
			modStrings:get(index: globalId)
		}, { '' });
		local Int is localId: localStrings:length();
		localStrings:push(item: val);
		strRemap:set(key: key, value: localId);
		return localId;
	}

	local Function is writeInst(
		BinaryWriter is w,
		IrInst is inst,
		[String] is modStrings,
		[String] is localStrings,
		Map of Int is strRemap,
		[String] is atoms,
		Map of Int is atomIds
	){
		match inst when [
			IrInst:ConstInt: local Function(String is dst, Int is value){
				w:writeByte(v: 0);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				w:writeVarint(v: value);
			},
			IrInst:ConstIntTy: local Function(String is dst, Int is value, IrType is ty){
				w:writeByte(v: 1);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				w:writeVarint(v: value);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:ConstFloat: local Function(String is dst, String is text){
				w:writeByte(v: 2);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: text, atoms: atoms, atomIds: atomIds);
			},
			IrInst:ConstFloat32: local Function(String is dst, String is text){
				w:writeByte(v: 3);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: text, atoms: atoms, atomIds: atomIds);
			},
			IrInst:ConstBool: local Function(String is dst, Boolean is value){
				w:writeByte(v: 4);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				w:writeBool(v: value);
			},
			IrInst:ConstString: local Function(String is dst, Int is strId){
				w:writeByte(v: 5);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				w:writeUVarint(v: internLocalStr(globalId: strId, modStrings: modStrings, localStrings: localStrings, strRemap: strRemap));
			},
			IrInst:Alloca: local Function(String is slot, IrType is ty){
				w:writeByte(v: 6);
				writeAtom(w: w, s: slot, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
				w:writeByte(v: 7);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: slot, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is ty){
				w:writeByte(v: 8);
				writeAtom(w: w, s: slot, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: val, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				w:writeByte(v: 9);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: op, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: lhs, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: rhs, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:UnaryOp: local Function(String is dst, String is op, String is operand, IrType is ty){
				w:writeByte(v: 10);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: op, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: operand, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				w:writeByte(v: 11);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: op, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: lhs, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: rhs, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				w:writeByte(v: 12);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				w:writeBool(v: hasDst);
				w:writeByte(v: typeToByte(ty: retType));
				writeAtom(w: w, s: callee, atoms: atoms, atomIds: atomIds);
				writeTypeList(w: w, tys: argTypes);
				writeAtomList(w: w, items: args, atoms: atoms, atomIds: atomIds);
			},
			IrInst:IrCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				w:writeByte(v: 26);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				w:writeBool(v: hasDst);
				w:writeByte(v: typeToByte(ty: retType));
				writeAtom(w: w, s: callee, atoms: atoms, atomIds: atomIds);
				writeTypeList(w: w, tys: fixedTypes);
				writeTypeList(w: w, tys: argTypes);
				writeAtomList(w: w, items: args, atoms: atoms, atomIds: atomIds);
			},
			IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				w:writeByte(v: 13);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				w:writeBool(v: hasDst);
				w:writeByte(v: typeToByte(ty: retType));
				writeAtom(w: w, s: fnPtr, atoms: atoms, atomIds: atomIds);
				writeTypeList(w: w, tys: argTypes);
				writeAtomList(w: w, items: args, atoms: atoms, atomIds: atomIds);
			},
			IrInst:GlobalAddr: local Function(String is dst, String is globalName){
				w:writeByte(v: 14);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				if { globalName:startsWith(prefix: '.str.') } then {
					local Int is gid: parseNonNegInt(s: globalName:substring(start: 5, end: globalName:length()));
					if { gid >= 0 } then {
						local Int is lid: internLocalStr(globalId: gid, modStrings: modStrings, localStrings: localStrings, strRemap: strRemap);
						writeAtom(w: w, s: ".str.{{lid}}", atoms: atoms, atomIds: atomIds);
					} else {
						writeAtom(w: w, s: globalName, atoms: atoms, atomIds: atomIds);
					}
				} else {
					writeAtom(w: w, s: globalName, atoms: atoms, atomIds: atomIds);
				}
			},
			IrInst:AllocObj: local Function(String is dst, String is structName, String is destroyFn){
				w:writeByte(v: 15);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: structName, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: destroyFn, atoms: atoms, atomIds: atomIds);
			},
			IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){
				w:writeByte(v: 16);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: objPtr, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: structName, atoms: atoms, atomIds: atomIds);
				w:writeVarint(v: fieldIndex);
			},
			IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
				w:writeByte(v: 17);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: basePtr, atoms: atoms, atomIds: atomIds);
				w:writeVarint(v: index);
			},
			IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				w:writeByte(v: 18);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: val, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: fromType));
				w:writeByte(v: typeToByte(ty: toType));
			},
			IrInst:IrCastU: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				w:writeByte(v: 19);
				writeAtom(w: w, s: dst, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: val, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: fromType));
				w:writeByte(v: typeToByte(ty: toType));
			},
			IrInst:Retain: local Function(String is val){
				w:writeByte(v: 20);
				writeAtom(w: w, s: val, atoms: atoms, atomIds: atomIds);
			},
			IrInst:Release: local Function(String is val){
				w:writeByte(v: 21);
				writeAtom(w: w, s: val, atoms: atoms, atomIds: atomIds);
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
				w:writeByte(v: 22);
				w:writeBool(v: hasVal);
				writeAtom(w: w, s: val, atoms: atoms, atomIds: atomIds);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Br: local Function(String is target){
				w:writeByte(v: 23);
				writeAtom(w: w, s: target, atoms: atoms, atomIds: atomIds);
			},
			IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){
				w:writeByte(v: 24);
				writeAtom(w: w, s: cond, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: thenLabel, atoms: atoms, atomIds: atomIds);
				writeAtom(w: w, s: elseLabel, atoms: atoms, atomIds: atomIds);
			}
		];
	}

	local Function of IrInst is readInst(BinaryReader is r, [Int] is strIdRemap, [String] is atoms){
		local Int is tag: r:readByteOr(default: 23);
		if { tag == 0 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			return IrInst:ConstInt(dst: dst, value: r:readVarintOr(default: 0));
		}
		if { tag == 1 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local Int is val: r:readVarintOr(default: 0);
			return IrInst:ConstIntTy(dst: dst, value: val, ty: byteToType(b: r:readByteOr(default: 5)));
		}
		if { tag == 2 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			return IrInst:ConstFloat(dst: dst, text: readAtom(r: r, atoms: atoms));
		}
		if { tag == 3 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			return IrInst:ConstFloat32(dst: dst, text: readAtom(r: r, atoms: atoms));
		}
		if { tag == 4 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			return IrInst:ConstBool(dst: dst, value: r:readBoolOr(default: false));
		}
		if { tag == 5 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local Int is lid: r:readUVarintOr(default: 0);
			local Int is gid: if({ lid >= 0 && lid < strIdRemap:length() }, { strIdRemap:get(index: lid) }, { lid });
			return IrInst:ConstString(dst: dst, strId: gid);
		}
		if { tag == 6 } then {
			local String is slot: readAtom(r: r, atoms: atoms);
			return IrInst:Alloca(slot: slot, ty: byteToType(b: r:readByteOr(default: 5)));
		}
		if { tag == 7 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is slot: readAtom(r: r, atoms: atoms);
			return IrInst:Load(dst: dst, slot: slot, ty: byteToType(b: r:readByteOr(default: 5)));
		}
		if { tag == 8 } then {
			local String is slot: readAtom(r: r, atoms: atoms);
			local String is val: readAtom(r: r, atoms: atoms);
			return IrInst:Store(slot: slot, val: val, ty: byteToType(b: r:readByteOr(default: 5)));
		}
		if { tag == 9 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is op: readAtom(r: r, atoms: atoms);
			local String is lhs: readAtom(r: r, atoms: atoms);
			local String is rhs: readAtom(r: r, atoms: atoms);
			return IrInst:BinOp(dst: dst, op: op, lhs: lhs, rhs: rhs, ty: byteToType(b: r:readByteOr(default: 5)));
		}
		if { tag == 10 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is op: readAtom(r: r, atoms: atoms);
			local String is operand: readAtom(r: r, atoms: atoms);
			return IrInst:UnaryOp(dst: dst, op: op, operand: operand, ty: byteToType(b: r:readByteOr(default: 5)));
		}
		if { tag == 11 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is op: readAtom(r: r, atoms: atoms);
			local String is lhs: readAtom(r: r, atoms: atoms);
			local String is rhs: readAtom(r: r, atoms: atoms);
			return IrInst:Cmp(dst: dst, op: op, lhs: lhs, rhs: rhs, ty: byteToType(b: r:readByteOr(default: 5)));
		}
		return readInstHigh(tag: tag, r: r, strIdRemap: strIdRemap, atoms: atoms);
	}

	local Function of IrInst is readInstHigh(Int is tag, BinaryReader is r, [Int] is strIdRemap, [String] is atoms){
		if { tag == 12 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local Boolean is hasDst: r:readBoolOr(default: false);
			local IrType is retType: byteToType(b: r:readByteOr(default: 0));
			local String is callee: readAtom(r: r, atoms: atoms);
			local [IrType] is argTypes: readTypeList(r: r);
			return IrInst:IrCall(dst: dst, hasDst: hasDst, retType: retType, callee: callee, argTypes: argTypes, args: readAtomList(r: r, atoms: atoms));
		}
		if { tag == 26 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local Boolean is hasDst: r:readBoolOr(default: false);
			local IrType is retType: byteToType(b: r:readByteOr(default: 0));
			local String is callee: readAtom(r: r, atoms: atoms);
			local [IrType] is fixedTypes: readTypeList(r: r);
			local [IrType] is argTypes: readTypeList(r: r);
			return IrInst:IrCallVariadic(
				dst: dst, hasDst: hasDst, retType: retType, callee: callee,
				fixedTypes: fixedTypes, argTypes: argTypes, args: readAtomList(r: r, atoms: atoms)
			);
		}
		if { tag == 13 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local Boolean is hasDst: r:readBoolOr(default: false);
			local IrType is retType: byteToType(b: r:readByteOr(default: 0));
			local String is fnPtr: readAtom(r: r, atoms: atoms);
			local [IrType] is argTypes: readTypeList(r: r);
			return IrInst:IndirectCall(dst: dst, hasDst: hasDst, retType: retType, fnPtr: fnPtr, argTypes: argTypes, args: readAtomList(r: r, atoms: atoms));
		}
		if { tag == 14 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is gname: readAtom(r: r, atoms: atoms);
			if { gname:startsWith(prefix: '.str.') } then {
				local Int is lid: parseNonNegInt(s: gname:substring(start: 5, end: gname:length()));
				if { lid >= 0 && lid < strIdRemap:length() } then {
					gname: ".str.{{strIdRemap:get(index: lid)}}";
				}
			}
			return IrInst:GlobalAddr(dst: dst, globalName: gname);
		}
		if { tag == 15 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is structName: readAtom(r: r, atoms: atoms);
			return IrInst:AllocObj(dst: dst, structName: structName, destroyFn: readAtom(r: r, atoms: atoms));
		}
		if { tag == 16 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is objPtr: readAtom(r: r, atoms: atoms);
			local String is structName: readAtom(r: r, atoms: atoms);
			return IrInst:FieldPtr(dst: dst, objPtr: objPtr, structName: structName, fieldIndex: r:readVarintOr(default: 0));
		}
		if { tag == 17 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is basePtr: readAtom(r: r, atoms: atoms);
			return IrInst:PtrElem(dst: dst, basePtr: basePtr, index: r:readVarintOr(default: 0));
		}
		if { tag == 18 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is val: readAtom(r: r, atoms: atoms);
			local IrType is fromType: byteToType(b: r:readByteOr(default: 9));
			return IrInst:IrCast(dst: dst, val: val, fromType: fromType, toType: byteToType(b: r:readByteOr(default: 9)));
		}
		if { tag == 19 } then {
			local String is dst: readAtom(r: r, atoms: atoms);
			local String is val: readAtom(r: r, atoms: atoms);
			local IrType is fromType: byteToType(b: r:readByteOr(default: 5));
			return IrInst:IrCastU(dst: dst, val: val, fromType: fromType, toType: byteToType(b: r:readByteOr(default: 5)));
		}
		if { tag == 20 } then { return IrInst:Retain(val: readAtom(r: r, atoms: atoms)); }
		if { tag == 21 } then { return IrInst:Release(val: readAtom(r: r, atoms: atoms)); }
		if { tag == 22 } then {
			local Boolean is hasVal: r:readBoolOr(default: false);
			local String is val: readAtom(r: r, atoms: atoms);
			return IrInst:Ret(hasVal: hasVal, val: val, ty: byteToType(b: r:readByteOr(default: 0)));
		}
		if { tag == 23 } then { return IrInst:Br(target: readAtom(r: r, atoms: atoms)); }
		if { tag == 24 } then {
			local String is cond: readAtom(r: r, atoms: atoms);
			local String is thenLabel: readAtom(r: r, atoms: atoms);
			return IrInst:CondBr(cond: cond, thenLabel: thenLabel, elseLabel: readAtom(r: r, atoms: atoms));
		}
		return IrInst:Br(target: '');
	}

	local Function is writeBlock(
		BinaryWriter is w,
		IrBlock is blk,
		[String] is modStrings,
		[String] is localStrings,
		Map of Int is strRemap,
		[String] is atoms,
		Map of Int is atomIds
	){
		writeAtom(w: w, s: blk:label, atoms: atoms, atomIds: atomIds);
		w:writeUVarint(v: blk:insts:length());
		times blk:insts:length() { (Int is i)
			writeInst(
				w: w, inst: blk:insts:get(index: i),
				modStrings: modStrings, localStrings: localStrings, strRemap: strRemap,
				atoms: atoms, atomIds: atomIds
			);
			local Int is ln: if({ i < blk:instLines:length() }, { blk:instLines:get(index: i) }, { 0 });
			local Int is col: if({ i < blk:instCols:length() }, { blk:instCols:get(index: i) }, { 1 });
			w:writeUVarint(v: if({ ln >= 0 }, { ln }, { 0 }));
			w:writeUVarint(v: if({ col >= 0 }, { col }, { 1 }));
		}
	}

	local Function of IrBlock is readBlock(BinaryReader is r, [Int] is strIdRemap, [String] is atoms){
		local IrBlock is blk: (label: readAtom(r: r, atoms: atoms));
		local Int is n: r:readUVarintOr(default: 0);
		times n { (Int is _i)
			local IrInst is inst: readInst(r: r, strIdRemap: strIdRemap, atoms: atoms);
			local Int is ln: r:readUVarintOr(default: 0);
			local Int is col: r:readUVarintOr(default: 1);
			blk:appendAt(inst: inst, line: ln, col: col);
		}
		return blk;
	}

	local Function is writeFunction(
		BinaryWriter is w,
		IrFunction is fn,
		[String] is modStrings,
		[String] is localStrings,
		Map of Int is strRemap,
		[String] is atoms,
		Map of Int is atomIds
	){
		writeAtom(w: w, s: fn:name, atoms: atoms, atomIds: atomIds);
		w:writeByte(v: typeToByte(ty: fn:retType));
		w:writeBool(v: fn:isExternal);
		w:writeBool(v: fn:isVariadic);
		w:writeBool(v: fn:isCAbi);
		w:writeBool(v: fn:alwaysInline);
		writeAtom(w: w, s: fn:sourceFile, atoms: atoms, atomIds: atomIds);
		w:writeUVarint(v: if({ fn:line >= 0 }, { fn:line }, { 0 }));

		w:writeUVarint(v: fn:params:length());
		each fn:params { (IrParam is p)
			writeAtom(w: w, s: p:name, atoms: atoms, atomIds: atomIds);
			w:writeByte(v: typeToByte(ty: p:ty));
		}

		w:writeUVarint(v: fn:debugVars:length());
		each fn:debugVars { (IrDebugVar is dv)
			writeAtom(w: w, s: dv:name, atoms: atoms, atomIds: atomIds);
			writeAtom(w: w, s: dv:slot, atoms: atoms, atomIds: atomIds);
			w:writeByte(v: typeToByte(ty: dv:irType));
			writeAtom(w: w, s: dv:specType, atoms: atoms, atomIds: atomIds);
			w:writeVarint(v: dv:argIndex);
			w:writeUVarint(v: if({ dv:line >= 0 }, { dv:line }, { 0 }));
			w:writeBool(v: dv:isBoxed);
		}

		w:writeUVarint(v: fn:blocks:length());
		each fn:blocks { (IrBlock is blk)
			writeBlock(
				w: w, blk: blk, modStrings: modStrings, localStrings: localStrings,
				strRemap: strRemap, atoms: atoms, atomIds: atomIds
			);
		}
	}

	local Function of IrFunction is readFunction(BinaryReader is r, [Int] is strIdRemap, [String] is atoms){
		local String is nm: readAtom(r: r, atoms: atoms);
		local IrType is retTy: byteToType(b: r:readByteOr(default: 0));
		local IrFunction is fn: (name: nm, retType: retTy);
		fn:isExternal: r:readBoolOr(default: false);
		fn:isVariadic: r:readBoolOr(default: false);
		fn:isCAbi: r:readBoolOr(default: false);
		fn:alwaysInline: r:readBoolOr(default: false);
		fn:sourceFile: readAtom(r: r, atoms: atoms);
		fn:line: r:readUVarintOr(default: 0);

		local Int is nParams: r:readUVarintOr(default: 0);
		times nParams { (Int is _pi)
			local String is pnm: readAtom(r: r, atoms: atoms);
			local IrType is pty: byteToType(b: r:readByteOr(default: 5));
			fn:addParam(name: pnm, ty: pty);
		}

		local Int is nDbg: r:readUVarintOr(default: 0);
		times nDbg { (Int is _di)
			local String is dnm: readAtom(r: r, atoms: atoms);
			local String is dslot: readAtom(r: r, atoms: atoms);
			local IrType is dty: byteToType(b: r:readByteOr(default: 5));
			local String is dsty: readAtom(r: r, atoms: atoms);
			local Int is darg: r:readVarintOr(default: 0);
			local Int is dln: r:readUVarintOr(default: 0);
			local Boolean is dbox: r:readBoolOr(default: false);
			fn:addDebugVar(name: dnm, slot: dslot, irType: dty, specType: dsty, argIndex: darg, line: dln, isBoxed: dbox);
		}

		local Int is nBlks: r:readUVarintOr(default: 0);
		times nBlks { (Int is _bi)
			fn:blocks:push(item: readBlock(r: r, strIdRemap: strIdRemap, atoms: atoms));
		}
		return fn;
	}

	## Encodes [fns] and their referenced string literals from [modStrings] into a binary blob.
	Function of String is encodeFunctions([IrFunction] is fns, [String] is modStrings){
		local BinaryWriter is bodyW: (initialCapacity: 4096);
		local [String] is localStrings: [];
		local Map of Int is strRemap: Map();
		local [String] is atoms: [];
		local Map of Int is atomIds: Map();
		bodyW:writeUVarint(v: fns:length());
		each fns { (IrFunction is fn)
			writeFunction(
				w: bodyW, fn: fn, modStrings: modStrings, localStrings: localStrings,
				strRemap: strRemap, atoms: atoms, atomIds: atomIds
			);
		}

		local BinaryWriter is outW: (initialCapacity: bodyW:toString():length() + 4096);
		outW:writeHeader(magic: magic, version: version);
		writeStringList(w: outW, items: localStrings);
		writeStringList(w: outW, items: atoms);
		outW:writeRawBytes(raw: bodyW:toString());
		return outW:toString();
	}

	## Decodes a binary blob produced by [encodeFunctions], re-interning strings into [targetMod].
	Function of [IrFunction] is decodeFunctions(String is data, IrModule is targetMod){
		local BinaryReader is r: BinaryReader:fromString(data: data);
		local Int is ver: r:readHeaderOr(expectedMagic: magic, default: 0);
		if { ver != version } then {
			return [];
		}
		local [String] is localStrings: readStringList(r: r);
		local [String] is atoms: readStringList(r: r);
		local [Int] is strIdRemap: [];
		each localStrings { (String is s)
			strIdRemap:push(item: targetMod:internStringLiteral(value: s));
		}
		local Int is nFns: r:readUVarintOr(default: 0);
		local [IrFunction] is out: [];
		times nFns { (Int is _fi)
			out:push(item: readFunction(r: r, strIdRemap: strIdRemap, atoms: atoms));
		}
		if { r:hasError() } then {
			return [];
		}
		return out;
	}

	## Encodes the metadata manifest for a cached stdlib object shard:
	## expected module base indices ([startString], [startGlobal], [startVisit], [startStruct]),
	## slices `[start..end)` of strings, globals, visit entries, and structs added by stdlib,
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
		[String] is nonEscParams: [],
		[IrStruct] is extraStructs: [],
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
		w:writeUVarint(v: startString);
		w:writeUVarint(v: startGlobal);
		w:writeUVarint(v: startVisit);
		w:writeUVarint(v: startStruct);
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
		w:writeUVarint(v: endGlobal - startGlobal);
		range startGlobal endGlobal { (Int is gi)
			w:writeString(s: mod:globalNames:get(index: gi));
			w:writeByte(v: typeToByte(ty: mod:globalTypes:get(index: gi)));
			w:writeString(s: mod:globalInits:get(index: gi));
			w:writeBool(v: mod:globalThreadLocal:get(index: gi, default: false));
			w:writeUVarint(v: mod:globalArrayLen:get(index: gi, default: 0));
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

	local Function is writeIntList(BinaryWriter is w, [Int] is items){
		w:writeUVarint(v: items:length());
		each items { (Int is v)
			w:writeVarint(v: v);
		}
	}

	local Function of [Int] is readIntList(BinaryReader is r){
		local Int is n: r:readUVarintOr(default: 0);
		local [Int] is out: [];
		times n { (Int is _i)
			out:push(item: r:readVarintOr(default: 0));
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

	## Peeks the shard count, [specDepsOut], [extCalleesOut], and [unwindOut] from a stdlib metadata
	## manifest without mutating any [IrModule]. Returns 0 if the header is invalid.
	Function of Int is peekStdlibMetaHeader(
		String is data,
		[String] is specDepsOut,
		[String] is extCalleesOut: [],
		[String] is unwindOut: []
	){
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: metaMagic, default: 0) != metaVersion } then {
			return 0;
		}
		r:readUVarintOr(default: 0);
		local Int is sc: r:readUVarintOr(default: 0);
		local [String] is deps: readStringList(r: r);
		each deps { (String is d) specDepsOut:push(item: d); }
		local [String] is exts: readStringList(r: r);
		each exts { (String is ex) extCalleesOut:push(item: ex); }
		local [String] is uws: readStringList(r: r);
		each uws { (String is uw) unwindOut:push(item: uw); }
		if { r:hasError() } then { return 0; }
		return sc;
	}

	## Peeks the shard count from a stdlib metadata manifest without mutating any [IrModule].
	## Returns 0 if the header is invalid.
	Function of Int is peekStdlibMetaShardCount(String is data){
		local [String] is ignored: [];
		return peekStdlibMetaHeader(data: data, specDepsOut: ignored);
	}

	local Function of Boolean is isNonEscOverridden(String is neKey, Map of Boolean is overriddenMethods){
		if { overriddenMethods:keys():length() == 0 } then { return false; }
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

	## Decodes a stdlib metadata manifest into [targetMod], [seenFns], and [unitVariantsOut], returning the saved anonCounter (>= 0) or -1 on error.
	Function of Int is decodeStdlibMeta(
		String is data,
		IrModule is targetMod,
		Map of Boolean is seenFns,
		[String] is unitVariantsOut,
		Map of Boolean is unwindOut: Map(),
		Map of Boolean is nonEscOut: Map(),
		[String] is specDepsOut: [],
		Map of Boolean is overriddenMethods: Map(),
		[String] is fnNamesOut: []
	){
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: metaMagic, default: 0) != metaVersion } then {
			return -1;
		}
		local Int is savedAnon: r:readUVarintOr(default: 0);
		lastDecodedShardCount: r:readUVarintOr(default: 1);
		local [String] is sdeps: readStringList(r: r);
		each sdeps { (String is sd) specDepsOut:push(item: sd); }
		readStringList(r: r);
		local [String] is ucs: readStringList(r: r);
		each ucs { (String is uc) unwindOut:set(key: uc, value: true); }
		r:readUVarintOr(default: 0);
		r:readUVarintOr(default: 0);
		r:readUVarintOr(default: 0);
		r:readUVarintOr(default: 0);
		local [String] is uvs: readStringList(r: r);
		each uvs { (String is uv) unitVariantsOut:push(item: uv); }
		local [String] is cFns: readStringList(r: r);
		each cFns { (String is cf) targetMod:knownConcatFns:push(item: cf); }
		local [String] is iFns: readStringList(r: r);
		each iFns { (String is inf) targetMod:knownIntToStrFns:push(item: inf); }
		local Int is nStructs: r:readUVarintOr(default: 0);
		times nStructs { (Int is _sti)
			local IrStruct is st: (name: r:readStringOr(default: ''));
			st:qualifiedName: r:readStringOr(default: '');
			st:fullName: r:readStringOr(default: '');
			st:sourceFileBase: r:readStringOr(default: '');
			st:isAnonymous: r:readBoolOr(default: false);
			st:constructFn: r:readStringOr(default: 'null');
			st:destroyFn: r:readStringOr(default: 'null');
			st:visitFn: r:readStringOr(default: 'null');
			local Int is nf: r:readUVarintOr(default: 0);
			times nf { (Int is _fi2)
				local String is fnm: r:readStringOr(default: '');
				local IrType is fty: byteToType(b: r:readByteOr(default: 5));
				local Boolean is farc: r:readBoolOr(default: false);
				st:addFieldArc(name: fnm, ty: fty, isArc: farc);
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
			local Int is nIt: r:readUVarintOr(default: 0);
			times nIt { (Int is _iti)
				st:itableFns:push(item: readStringList(r: r));
			}
			targetMod:addStruct(s: st);
		}
		local Int is nStrings: r:readUVarintOr(default: 0);
		times nStrings { (Int is _si)
			targetMod:internStringLiteral(value: r:readStringOr(default: ''));
		}
		local Int is nGlobals: r:readUVarintOr(default: 0);
		times nGlobals { (Int is _gi)
			local String is gn: r:readStringOr(default: '');
			local IrType is gt: byteToType(b: r:readByteOr(default: 9));
			local String is gi: r:readStringOr(default: '0');
			local Boolean is gTls: r:readBoolOr(default: false);
			local Int is gArr: r:readUVarintOr(default: 0);
			if { gTls } then {
				targetMod:addThreadLocalGlobal(name: gn, ty: gt, arrayLen: gArr, initVal: gi);
			} else {
				targetMod:addGlobal(name: gn, ty: gt, initVal: gi);
			}
		}
		local Int is nVisits: r:readUVarintOr(default: 0);
		times nVisits { (Int is _vi)
			local String is dfn: r:readStringOr(default: '');
			local String is vfn: r:readStringOr(default: '');
			targetMod:addVisitEntry(destroyFn: dfn, visitFn: vfn);
		}
		local Int is nFns: r:readUVarintOr(default: 0);
		times nFns { (Int is _fi)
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
			local Int is nParams: r:readUVarintOr(default: 0);
			times nParams { (Int is _pi)
				local String is pnm: r:readStringOr(default: '');
				local IrType is pty: byteToType(b: r:readByteOr(default: 5));
				fn:addParam(name: pnm, ty: pty);
			}
			fnNamesOut:push(item: fnm);
			if { !seenFns:has(key: fnm) } then {
				seenFns:set(key: fnm, value: true);
				targetMod:addFunction(fn: fn);
			}
		}
		local [String] is nes: readStringList(r: r);
		each nes { (String is ne)
			if { !isNonEscOverridden(neKey: ne, overriddenMethods: overriddenMethods) } then {
				nonEscOut:set(key: ne, value: true);
			}
		}
		local [String] is llibs: readStringList(r: r);
		each llibs { (String is ll) targetMod:addLinkLib(lib: ll); }
		local [String] is lfws: readStringList(r: r);
		each lfws { (String is lf) targetMod:addLinkFramework(fw: lf); }
		if { r:hasError() } then { return -1; }
		return savedAnon;
	}
}
