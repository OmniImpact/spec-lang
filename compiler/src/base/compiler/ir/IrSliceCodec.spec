#! Package base:compiler:ir
#! Binary serializer and deserializer for cached Spec IR function slices (`.specir`).

Class is IrSliceCodec{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrModule, IrParam, IrType]],
		['base', 'data', [BinaryReader, BinaryWriter]],
		['base', 'struct', Map],
		['base', 'iterator']
	];

	String is sliceMagic: 'SPIS';
	Int is sliceVersion: 1;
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
		streamTruncated: true;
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

	local Function is writeTypeList(BinaryWriter is w, [IrType] is items){
		w:writeUVarint(v: items:length());
		each items { (IrType is ty)
			w:writeByte(v: typeToByte(ty: ty));
		}
	}

	local Function of [IrType] is readTypeList(BinaryReader is r){
		local Int is n: readCount(r: r);
		local [IrType] is out: [];
		times n { (Int is _i)
			if { !streamTruncated } then {
				out:push(item: byteToType(b: r:readByteOr(default: 0)));
				if { r:hasError() } then { streamTruncated: true; }
			}
		}
		return out;
	}

	local Function of Int is parseStrGlobalId(String is globalName){
		if { !globalName:startsWith(prefix: '.str.') } then { return -1; }
		local String is suffix: globalName:substring(start: 5, end: globalName:length());
		if { suffix == '' } then { return -1; }
		local Int is val: 0;
		range 0 suffix:length() { (Int is i)
			local Int is ch: suffix:byteAt(index: i);
			if { ch < 48 || ch > 57 } then { return -1; }
			val: val * 10 + (ch - 48);
		}
		return val;
	}

	local Function is internSliceString(Int is strId, [String] is modStrings, [String] is localStrings, Map of Int is strIdMap){
		local String is key: "{{strId}}";
		if { !strIdMap:has(key: key) } then {
			local Int is localId: localStrings:length();
			local String is val: if({ strId >= 0 && strId < modStrings:length() }, { modStrings:get(index: strId) }, { '' });
			localStrings:push(item: val);
			strIdMap:set(key: key, value: localId);
		}
	}

	local Function is collectStrings([IrFunction] is fns, [String] is modStrings, [String] is localStrings, Map of Int is strIdMap){
		each fns { (IrFunction is fn)
			each fn:blocks { (IrBlock is blk)
				each blk:insts { (IrInst is inst)
					match inst when [
						IrInst:ConstString: local Function(String is _dst, Int is strId){
							internSliceString(strId: strId, modStrings: modStrings, localStrings: localStrings, strIdMap: strIdMap);
						},
						IrInst:GlobalAddr: local Function(String is _dst, String is globalName){
							local Int is sid: parseStrGlobalId(globalName: globalName);
							if { sid >= 0 } then {
								internSliceString(strId: sid, modStrings: modStrings, localStrings: localStrings, strIdMap: strIdMap);
							}
						},
						else: {}
					]
				}
			}
		}
	}

	local Function is writeInst(BinaryWriter is w, IrInst is inst, Map of Int is strIdMap){
		match inst when [
			IrInst:ConstInt: local Function(String is dst, Int is value){
				w:writeByte(v: 0);
				w:writeString(s: dst);
				w:writeVarint(v: value);
			},
			IrInst:ConstIntTy: local Function(String is dst, Int is value, IrType is ty){
				w:writeByte(v: 1);
				w:writeString(s: dst);
				w:writeVarint(v: value);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:ConstFloat: local Function(String is dst, String is text){
				w:writeByte(v: 2);
				w:writeString(s: dst);
				w:writeString(s: text);
			},
			IrInst:ConstFloat32: local Function(String is dst, String is text){
				w:writeByte(v: 3);
				w:writeString(s: dst);
				w:writeString(s: text);
			},
			IrInst:ConstBool: local Function(String is dst, Boolean is value){
				w:writeByte(v: 4);
				w:writeString(s: dst);
				w:writeBool(v: value);
			},
			IrInst:ConstString: local Function(String is dst, Int is strId){
				w:writeByte(v: 5);
				w:writeString(s: dst);
				w:writeUVarint(v: strIdMap:get(key: "{{strId}}", default: 0));
			},
			IrInst:Alloca: local Function(String is slot, IrType is ty){
				w:writeByte(v: 6);
				w:writeString(s: slot);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
				w:writeByte(v: 7);
				w:writeString(s: dst);
				w:writeString(s: slot);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is ty){
				w:writeByte(v: 8);
				w:writeString(s: slot);
				w:writeString(s: val);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				w:writeByte(v: 9);
				w:writeString(s: dst);
				w:writeString(s: op);
				w:writeString(s: lhs);
				w:writeString(s: rhs);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:UnaryOp: local Function(String is dst, String is op, String is operand, IrType is ty){
				w:writeByte(v: 10);
				w:writeString(s: dst);
				w:writeString(s: op);
				w:writeString(s: operand);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				w:writeByte(v: 11);
				w:writeString(s: dst);
				w:writeString(s: op);
				w:writeString(s: lhs);
				w:writeString(s: rhs);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				w:writeByte(v: 12);
				w:writeString(s: dst);
				w:writeBool(v: hasDst);
				w:writeByte(v: typeToByte(ty: retType));
				w:writeString(s: callee);
				writeTypeList(w: w, items: argTypes);
				writeStringList(w: w, items: args);
			},
			IrInst:IrCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				w:writeByte(v: 13);
				w:writeString(s: dst);
				w:writeBool(v: hasDst);
				w:writeByte(v: typeToByte(ty: retType));
				w:writeString(s: callee);
				writeTypeList(w: w, items: fixedTypes);
				writeTypeList(w: w, items: argTypes);
				writeStringList(w: w, items: args);
			},
			IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				w:writeByte(v: 14);
				w:writeString(s: dst);
				w:writeBool(v: hasDst);
				w:writeByte(v: typeToByte(ty: retType));
				w:writeString(s: fnPtr);
				writeTypeList(w: w, items: argTypes);
				writeStringList(w: w, items: args);
			},
			IrInst:IndirectCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				w:writeByte(v: 15);
				w:writeString(s: dst);
				w:writeBool(v: hasDst);
				w:writeByte(v: typeToByte(ty: retType));
				w:writeString(s: fnPtr);
				writeTypeList(w: w, items: fixedTypes);
				writeTypeList(w: w, items: argTypes);
				writeStringList(w: w, items: args);
			},
			IrInst:IndirectCallAbi: local Function(
				String is dst, Boolean is hasDst, String is retAbi, String is retOutPtr,
				String is fnPtr, [String] is argAbis, [String] is args
			){
				w:writeByte(v: 16);
				w:writeString(s: dst);
				w:writeBool(v: hasDst);
				w:writeString(s: retAbi);
				w:writeString(s: retOutPtr);
				w:writeString(s: fnPtr);
				writeStringList(w: w, items: argAbis);
				writeStringList(w: w, items: args);
			},
			IrInst:GlobalAddr: local Function(String is dst, String is globalName){
				w:writeByte(v: 17);
				w:writeString(s: dst);
				local Int is sid: parseStrGlobalId(globalName: globalName);
				if { sid >= 0 } then {
					local Int is localId: strIdMap:get(key: "{{sid}}", default: 0);
					w:writeString(s: ".str.{{localId}}");
				} else {
					w:writeString(s: globalName);
				}
			},
			IrInst:AllocObj: local Function(String is dst, String is structName, String is destroyFn){
				w:writeByte(v: 18);
				w:writeString(s: dst);
				w:writeString(s: structName);
				w:writeString(s: destroyFn);
			},
			IrInst:AllocaStruct: local Function(String is slot, String is structName){
				w:writeByte(v: 19);
				w:writeString(s: slot);
				w:writeString(s: structName);
			},
			IrInst:InitStackObj: local Function(String is dst, String is structName){
				w:writeByte(v: 20);
				w:writeString(s: dst);
				w:writeString(s: structName);
			},
			IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){
				w:writeByte(v: 21);
				w:writeString(s: dst);
				w:writeString(s: objPtr);
				w:writeString(s: structName);
				w:writeVarint(v: fieldIndex);
			},
			IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
				w:writeByte(v: 22);
				w:writeString(s: dst);
				w:writeString(s: basePtr);
				w:writeVarint(v: index);
			},
			IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				w:writeByte(v: 23);
				w:writeString(s: dst);
				w:writeString(s: val);
				w:writeByte(v: typeToByte(ty: fromType));
				w:writeByte(v: typeToByte(ty: toType));
			},
			IrInst:IrCastU: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				w:writeByte(v: 24);
				w:writeString(s: dst);
				w:writeString(s: val);
				w:writeByte(v: typeToByte(ty: fromType));
				w:writeByte(v: typeToByte(ty: toType));
			},
			IrInst:Retain: local Function(String is val){
				w:writeByte(v: 25);
				w:writeString(s: val);
			},
			IrInst:Release: local Function(String is val){
				w:writeByte(v: 26);
				w:writeString(s: val);
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
				w:writeByte(v: 27);
				w:writeBool(v: hasVal);
				w:writeString(s: val);
				w:writeByte(v: typeToByte(ty: ty));
			},
			IrInst:Br: local Function(String is target){
				w:writeByte(v: 28);
				w:writeString(s: target);
			},
			IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){
				w:writeByte(v: 29);
				w:writeString(s: cond);
				w:writeString(s: thenLabel);
				w:writeString(s: elseLabel);
			}
		]
	}

	local Function of IrInst is readInst(BinaryReader is r){
		local Int is tag: r:readByteOr(default: -1);
		if { r:hasError() || tag < 0 || tag > 29 } then {
			streamTruncated: true;
			return IrInst:Br(target: '');
		}
		if { tag <= 11 } then {
			return readInstLow(r: r, tag: tag);
		}
		if { tag <= 20 } then {
			return readInstMid(r: r, tag: tag);
		}
		return readInstHigh(r: r, tag: tag);
	}

	local Function of IrInst is readInstLow(BinaryReader is r, Int is tag){
		if { tag == 0 } then {
			local String is dst: r:readStringOr(default: '');
			local Int is val: r:readVarintOr(default: 0);
			return IrInst:ConstInt(dst: dst, value: val);
		}
		if { tag == 1 } then {
			local String is dst: r:readStringOr(default: '');
			local Int is val: r:readVarintOr(default: 0);
			local IrType is ty: byteToType(b: r:readByteOr(default: 5));
			return IrInst:ConstIntTy(dst: dst, value: val, ty: ty);
		}
		if { tag == 2 } then {
			local String is dst: r:readStringOr(default: '');
			local String is txt: r:readStringOr(default: '');
			return IrInst:ConstFloat(dst: dst, text: txt);
		}
		if { tag == 3 } then {
			local String is dst: r:readStringOr(default: '');
			local String is txt: r:readStringOr(default: '');
			return IrInst:ConstFloat32(dst: dst, text: txt);
		}
		if { tag == 4 } then {
			local String is dst: r:readStringOr(default: '');
			local Boolean is val: r:readBoolOr(default: false);
			return IrInst:ConstBool(dst: dst, value: val);
		}
		if { tag == 5 } then {
			local String is dst: r:readStringOr(default: '');
			local Int is sid: r:readUVarintOr(default: 0);
			return IrInst:ConstString(dst: dst, strId: sid);
		}
		if { tag == 6 } then {
			local String is slot: r:readStringOr(default: '');
			local IrType is ty: byteToType(b: r:readByteOr(default: 5));
			return IrInst:Alloca(slot: slot, ty: ty);
		}
		if { tag == 7 } then {
			local String is dst: r:readStringOr(default: '');
			local String is slot: r:readStringOr(default: '');
			local IrType is ty: byteToType(b: r:readByteOr(default: 5));
			return IrInst:Load(dst: dst, slot: slot, ty: ty);
		}
		if { tag == 8 } then {
			local String is slot: r:readStringOr(default: '');
			local String is val: r:readStringOr(default: '');
			local IrType is ty: byteToType(b: r:readByteOr(default: 5));
			return IrInst:Store(slot: slot, val: val, ty: ty);
		}
		if { tag == 9 } then {
			local String is dst: r:readStringOr(default: '');
			local String is op: r:readStringOr(default: '');
			local String is lhs: r:readStringOr(default: '');
			local String is rhs: r:readStringOr(default: '');
			local IrType is ty: byteToType(b: r:readByteOr(default: 5));
			return IrInst:BinOp(dst: dst, op: op, lhs: lhs, rhs: rhs, ty: ty);
		}
		if { tag == 10 } then {
			local String is dst: r:readStringOr(default: '');
			local String is op: r:readStringOr(default: '');
			local String is operand: r:readStringOr(default: '');
			local IrType is ty: byteToType(b: r:readByteOr(default: 5));
			return IrInst:UnaryOp(dst: dst, op: op, operand: operand, ty: ty);
		}
		local String is dst: r:readStringOr(default: '');
		local String is op: r:readStringOr(default: '');
		local String is lhs: r:readStringOr(default: '');
		local String is rhs: r:readStringOr(default: '');
		local IrType is ty: byteToType(b: r:readByteOr(default: 5));
		return IrInst:Cmp(dst: dst, op: op, lhs: lhs, rhs: rhs, ty: ty);
	}

	local Function of IrInst is readInstMid(BinaryReader is r, Int is tag){
		if { tag == 12 } then {
			local String is dst: r:readStringOr(default: '');
			local Boolean is hasDst: r:readBoolOr(default: false);
			local IrType is retType: byteToType(b: r:readByteOr(default: 0));
			local String is callee: r:readStringOr(default: '');
			local [IrType] is argTypes: readTypeList(r: r);
			local [String] is args: readStringList(r: r);
			return IrInst:IrCall(dst: dst, hasDst: hasDst, retType: retType, callee: callee, argTypes: argTypes, args: args);
		}
		if { tag == 13 } then {
			local String is dst: r:readStringOr(default: '');
			local Boolean is hasDst: r:readBoolOr(default: false);
			local IrType is retType: byteToType(b: r:readByteOr(default: 0));
			local String is callee: r:readStringOr(default: '');
			local [IrType] is fixedTypes: readTypeList(r: r);
			local [IrType] is argTypes: readTypeList(r: r);
			local [String] is args: readStringList(r: r);
			return IrInst:IrCallVariadic(dst: dst, hasDst: hasDst, retType: retType, callee: callee, fixedTypes: fixedTypes, argTypes: argTypes, args: args);
		}
		if { tag == 14 } then {
			local String is dst: r:readStringOr(default: '');
			local Boolean is hasDst: r:readBoolOr(default: false);
			local IrType is retType: byteToType(b: r:readByteOr(default: 0));
			local String is fnPtr: r:readStringOr(default: '');
			local [IrType] is argTypes: readTypeList(r: r);
			local [String] is args: readStringList(r: r);
			return IrInst:IndirectCall(dst: dst, hasDst: hasDst, retType: retType, fnPtr: fnPtr, argTypes: argTypes, args: args);
		}
		if { tag == 15 } then {
			local String is dst: r:readStringOr(default: '');
			local Boolean is hasDst: r:readBoolOr(default: false);
			local IrType is retType: byteToType(b: r:readByteOr(default: 0));
			local String is fnPtr: r:readStringOr(default: '');
			local [IrType] is fixedTypes: readTypeList(r: r);
			local [IrType] is argTypes: readTypeList(r: r);
			local [String] is args: readStringList(r: r);
			return IrInst:IndirectCallVariadic(dst: dst, hasDst: hasDst, retType: retType, fnPtr: fnPtr, fixedTypes: fixedTypes, argTypes: argTypes, args: args);
		}
		if { tag == 16 } then {
			local String is dst: r:readStringOr(default: '');
			local Boolean is hasDst: r:readBoolOr(default: false);
			local String is retAbi: r:readStringOr(default: '');
			local String is retOutPtr: r:readStringOr(default: '');
			local String is fnPtr: r:readStringOr(default: '');
			local [String] is argAbis: readStringList(r: r);
			local [String] is args: readStringList(r: r);
			return IrInst:IndirectCallAbi(dst: dst, hasDst: hasDst, retAbi: retAbi, retOutPtr: retOutPtr, fnPtr: fnPtr, argAbis: argAbis, args: args);
		}
		if { tag == 17 } then {
			local String is dst: r:readStringOr(default: '');
			local String is globalName: r:readStringOr(default: '');
			return IrInst:GlobalAddr(dst: dst, globalName: globalName);
		}
		if { tag == 18 } then {
			local String is dst: r:readStringOr(default: '');
			local String is structName: r:readStringOr(default: '');
			local String is destroyFn: r:readStringOr(default: '');
			return IrInst:AllocObj(dst: dst, structName: structName, destroyFn: destroyFn);
		}
		if { tag == 19 } then {
			local String is slot: r:readStringOr(default: '');
			local String is structName: r:readStringOr(default: '');
			return IrInst:AllocaStruct(slot: slot, structName: structName);
		}
		local String is dst: r:readStringOr(default: '');
		local String is structName: r:readStringOr(default: '');
		return IrInst:InitStackObj(dst: dst, structName: structName);
	}

	local Function of IrInst is readInstHigh(BinaryReader is r, Int is tag){
		if { tag == 21 } then {
			local String is dst: r:readStringOr(default: '');
			local String is objPtr: r:readStringOr(default: '');
			local String is structName: r:readStringOr(default: '');
			local Int is fieldIndex: r:readVarintOr(default: 0);
			return IrInst:FieldPtr(dst: dst, objPtr: objPtr, structName: structName, fieldIndex: fieldIndex);
		}
		if { tag == 22 } then {
			local String is dst: r:readStringOr(default: '');
			local String is basePtr: r:readStringOr(default: '');
			local Int is idx: r:readVarintOr(default: 0);
			return IrInst:PtrElem(dst: dst, basePtr: basePtr, index: idx);
		}
		if { tag == 23 } then {
			local String is dst: r:readStringOr(default: '');
			local String is val: r:readStringOr(default: '');
			local IrType is fromType: byteToType(b: r:readByteOr(default: 5));
			local IrType is toType: byteToType(b: r:readByteOr(default: 5));
			return IrInst:IrCast(dst: dst, val: val, fromType: fromType, toType: toType);
		}
		if { tag == 24 } then {
			local String is dst: r:readStringOr(default: '');
			local String is val: r:readStringOr(default: '');
			local IrType is fromType: byteToType(b: r:readByteOr(default: 5));
			local IrType is toType: byteToType(b: r:readByteOr(default: 5));
			return IrInst:IrCastU(dst: dst, val: val, fromType: fromType, toType: toType);
		}
		if { tag == 25 } then {
			return IrInst:Retain(val: r:readStringOr(default: ''));
		}
		if { tag == 26 } then {
			return IrInst:Release(val: r:readStringOr(default: ''));
		}
		if { tag == 27 } then {
			local Boolean is hasVal: r:readBoolOr(default: false);
			local String is val: r:readStringOr(default: '');
			local IrType is ty: byteToType(b: r:readByteOr(default: 0));
			return IrInst:Ret(hasVal: hasVal, val: val, ty: ty);
		}
		if { tag == 28 } then {
			return IrInst:Br(target: r:readStringOr(default: ''));
		}
		local String is cond: r:readStringOr(default: '');
		local String is thenLabel: r:readStringOr(default: '');
		local String is elseLabel: r:readStringOr(default: '');
		return IrInst:CondBr(cond: cond, thenLabel: thenLabel, elseLabel: elseLabel);
	}

	local Function is writeFunction(BinaryWriter is w, IrFunction is fn, Map of Int is strIdMap){
		w:writeString(s: fn:name);
		w:writeByte(v: typeToByte(ty: fn:retType));
		w:writeBool(v: fn:isExternal);
		w:writeBool(v: fn:isVariadic);
		w:writeBool(v: fn:isCAbi);
		w:writeBool(v: fn:isSpecializedGeneric);
		w:writeString(s: fn:sysAbiOs);
		w:writeBool(v: fn:alwaysInline);
		w:writeBool(v: fn:isLeaf);
		w:writeString(s: fn:sourceFile);
		w:writeVarint(v: fn:line);
		w:writeUVarint(v: fn:params:length());
		each fn:params { (IrParam is p)
			w:writeString(s: p:name);
			w:writeByte(v: typeToByte(ty: p:ty));
		}
		w:writeUVarint(v: fn:blocks:length());
		each fn:blocks { (IrBlock is blk)
			w:writeString(s: blk:label);
			w:writeVarint(v: blk:loopDepth);
			w:writeBool(v: blk:isCold);
			w:writeUVarint(v: blk:insts:length());
			range 0 blk:insts:length() { (Int is ii)
				writeInst(w: w, inst: blk:insts:get(index: ii), strIdMap: strIdMap);
				local Int is ln: if({ ii < blk:instLines:length() }, { blk:instLines:get(index: ii) }, { 0 });
				local Int is col: if({ ii < blk:instCols:length() }, { blk:instCols:get(index: ii) }, { 1 });
				w:writeVarint(v: ln);
				w:writeVarint(v: col);
			}
		}
	}

	local Function of IrFunction is readFunction(BinaryReader is r){
		local String is nm: r:readStringOr(default: '');
		local IrType is rt: byteToType(b: r:readByteOr(default: 0));
		local IrFunction is fn: (name: nm, retType: rt);
		fn:isExternal: r:readBoolOr(default: false);
		fn:isVariadic: r:readBoolOr(default: false);
		fn:isCAbi: r:readBoolOr(default: false);
		fn:isSpecializedGeneric: r:readBoolOr(default: false);
		fn:sysAbiOs: r:readStringOr(default: '');
		fn:alwaysInline: r:readBoolOr(default: false);
		fn:isLeaf: r:readBoolOr(default: false);
		fn:isPreOptimized: true;
		fn:sourceFile: r:readStringOr(default: '');
		fn:line: r:readVarintOr(default: 0);
		local Int is np: readCount(r: r);
		times np { (Int is _pi)
			if { !streamTruncated } then {
				local String is pn: r:readStringOr(default: '');
				local IrType is pt: byteToType(b: r:readByteOr(default: 5));
				if { r:hasError() } then { streamTruncated: true; } else { fn:addParam(name: pn, ty: pt); }
			}
		}
		local Int is nb: readCount(r: r);
		times nb { (Int is _bi)
			if { !streamTruncated } then {
				local IrBlock is blk: fn:addBlock(label: r:readStringOr(default: ''));
				blk:loopDepth: r:readVarintOr(default: 0);
				blk:isCold: r:readBoolOr(default: false);
				local Int is ni: readCount(r: r);
				times ni { (Int is _ii)
					if { !streamTruncated } then {
						local IrInst is inst: readInst(r: r);
						local Int is ln: r:readVarintOr(default: 0);
						local Int is col: r:readVarintOr(default: 1);
						if { r:hasError() } then { streamTruncated: true; } else { blk:appendAt(inst: inst, line: ln, col: col); }
					}
				}
			}
		}
		if { r:hasError() } then { streamTruncated: true; }
		return fn;
	}

	local Function is remapConstStrings([IrFunction] is fns, [Int] is strRemap){
		local Int is nRemap: strRemap:length();
		each fns { (IrFunction is fn)
			each fn:blocks { (IrBlock is blk)
				range 0 blk:insts:length() { (Int is ii)
					local IrInst is inst: blk:insts:get(index: ii);
					match inst when [
						IrInst:ConstString: local Function(String is dst, Int is strId){
							local Int is mapped: if({ strId >= 0 && strId < nRemap }, { strRemap:get(index: strId) }, { 0 });
							blk:insts:set(index: ii, item: IrInst:ConstString(dst: dst, strId: mapped));
						},
						IrInst:GlobalAddr: local Function(String is dst, String is globalName){
							local Int is sid: parseStrGlobalId(globalName: globalName);
							if { sid >= 0 } then {
								local Int is mapped: if({ sid < nRemap }, { strRemap:get(index: sid) }, { 0 });
								blk:insts:set(index: ii, item: IrInst:GlobalAddr(dst: dst, globalName: ".str.{{mapped}}"));
							}
						},
						else: {}
					]
				}
			}
		}
	}

	## Encodes [fns] together with their referenced literals from [strings] into a compact binary `.specir` payload.
	Function of String is encodeIrSlice([IrFunction] is fns, [String] is strings){
		local [String] is localStrings: [];
		local Map of Int is strIdMap: Map();
		collectStrings(fns: fns, modStrings: strings, localStrings: localStrings, strIdMap: strIdMap);

		local BinaryWriter is w: (initialCapacity: 8192);
		w:writeHeader(magic: sliceMagic, version: sliceVersion);
		writeStringList(w: w, items: localStrings);
		w:writeUVarint(v: fns:length());
		each fns { (IrFunction is fn)
			writeFunction(w: w, fn: fn, strIdMap: strIdMap);
		}
		return w:toString();
	}

	## Pure, thread-safe parser for a `.specir` payload. Populates [fnsOut] and [stringsOut]
	## with slice-local string IDs; returns `false` on any format or truncation error.
	Function of Boolean is parseIrSlice(String is data, [IrFunction] is fnsOut, [String] is stringsOut){
		streamTruncated: false;
		if { data:length() < 5 } then { return false; }
		local BinaryReader is r: BinaryReader:fromString(data: data);
		if { r:readHeaderOr(expectedMagic: sliceMagic, default: 0) != sliceVersion } then { return false; }
		local [String] is localStrings: readStringList(r: r);
		local Int is nFns: readCount(r: r);
		local [IrFunction] is fns: [];
		times nFns { (Int is _fi)
			if { !streamTruncated } then {
				fns:push(item: readFunction(r: r));
			}
		}
		if { streamTruncated || r:hasError() || r:remaining() != 0 } then {
			return false;
		}
		each localStrings { (String is s) stringsOut:push(item: s); }
		each fns { (IrFunction is fn) fnsOut:push(item: fn); }
		return true;
	}

	## Interns [localStrings] into [targetMod] and remaps all `ConstString` and `.str.<id>`
	## `GlobalAddr` references inside [fns] to [targetMod]'s string IDs.
	Function is applyDecodedIrSlice([IrFunction] is fns, [String] is localStrings, IrModule is targetMod){
		local [Int] is strRemap: [];
		each localStrings { (String is s)
			strRemap:push(item: targetMod:internStringLiteral(value: s));
		}
		if { strRemap:length() > 0 } then {
			remapConstStrings(fns: fns, strRemap: strRemap);
		}
	}

	## Decodes a `.specir` payload produced by [encodeIrSlice], remapping all `ConstString` and
	## `.str.<id>` references into [targetMod] and marking each decoded function `isPreOptimized`.
	## Returns an empty list without mutating [targetMod] if [data] is invalid or truncated.
	Function of [IrFunction] is decodeIrSlice(String is data, IrModule is targetMod){
		local [IrFunction] is fns: [];
		local [String] is localStrings: [];
		if { !parseIrSlice(data: data, fnsOut: fns, stringsOut: localStrings) } then {
			return [];
		}
		applyDecodedIrSlice(fns: fns, localStrings: localStrings, targetMod: targetMod);
		return fns;
	}
}
