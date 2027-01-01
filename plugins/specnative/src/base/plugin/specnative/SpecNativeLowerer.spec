#! Package base:plugin:specnative
#! Stack-slot lowering pass converting a Spec IR [IrModule] into a runnable
#! static Linux x86-64 ELF64 executable via [X64Encoder] and [Elf64Writer].

Class is SpecNativeLowerer{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrModule, IrParam, IrStruct, IrType]],
		['base', 'plugin', 'specnative', [ByteBuf, Elf64Writer, X64Encoder]],
		['base', 'struct', [Array, Map]]
	];

	String is errorMessage: '';

	local Elf64Writer is elf: ();
	local X64Encoder is enc: ();
	local Map of Int is fnOffsets: Map();
	local Map of Int is stringHdrOffsets: Map();
	local Map of Int is stringCstrOffsets: Map();
	local Map of Int is stringLengths: Map();
	local Map of Int is globalDataOffsets: Map();
	local Map of Int is rodataSymOffsets: Map();
	local Array of Int is callPatchPos: Array();
	local Array of String is callPatchNames: Array();
	local Array of Int is dataImmPatchPos: Array();
	local Array of Int is dataImmPatchRodataOff: Array();
	local Array of Int is dataImmPatchDataOff: Array();
	local Array of Int is fnImmPatchPos: Array();
	local Array of String is fnImmPatchNames: Array();
	local Map of Boolean is knownFnNames: Map();
	local Array of Int is strHdrCstrOff: Array();
	local Array of Int is strHdrPatchOff: Array();
	local Map of Int is structSizes: Map();

	local Function of Int is structSize(IrModule is mod, String is structName){
		local Int is bytes: 16;
		if { structSizes:has(key: structName) } then {
			bytes: structSizes:get(key: structName, default: 16);
		}
		if { mod:structMap:has(key: structName) } then {
			local IrStruct is st: mod:structMap:get(key: structName, default: IrStruct(name: ''));
			local Int is nf: st:fieldTypes:length();
			if { st:fieldNames:length() > nf } then { nf: st:fieldNames:length(); }
			local Int is mapBytes: nf * 8;
			if { mapBytes > bytes } then { bytes: mapBytes; }
		}
		if { bytes < 16 } then { bytes: 16; }
		structSizes:set(key: structName, value: bytes);
		return bytes;
	}

	## Records minimum struct byte sizes from `FieldPtr` indices so built-in IR structs
	## absent from `mod:structMap` (e.g. `SpecUnion`, `SpecClosure`, `SpecBuf`) are never under-allocated.
	local Function is collectFieldPtrStructSizes(Array of IrFunction is fns){
		times fns:length() { (Int is fi)
			local IrFunction is fn: fns:get(index: fi);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match(on: blk:insts:get(index: ii), when: [
						IrInst:FieldPtr: local Function(String is _dst, String is _objPtr, String is structName, Int is fieldIndex){
							local Int is need: (fieldIndex + 1) * 8;
							if { need < 16 } then { need: 16; }
							if { need > structSizes:get(key: structName, default: 0) } then {
								structSizes:set(key: structName, value: need);
							}
						},
						else: {}
					]);
				}
			}
		}
	}

	local Function is prepareDataSections(IrModule is mod){
		local Int is nlOff: elf:addRodataCstr(text: "\n");
		stringCstrOffsets:set(key: '__nl__', value: nlOff);
		local Int is osOff: elf:addRodataCstr(text: 'linux');
		stringCstrOffsets:set(key: '__os__', value: osOff);
		local Int is emptyStrC: elf:addRodataCstr(text: '');
		local Int is typeStrC: elf:addRodataCstr(text: 'String');
		elf:rodata:alignTo(alignment: 8);
		elf:rodata:writeU64(v: 0x100000001);
		local Int is emptyTagOff: elf:rodata:length();
		elf:rodata:writeU64(v: 0x53545242);
		local Int is emptyHdrOff: elf:reserveStringHeader();
		stringCstrOffsets:set(key: '__empty_hdr__', value: emptyHdrOff);
		stringCstrOffsets:set(key: '__empty_c__', value: emptyStrC);
		stringCstrOffsets:set(key: '__empty_tag__', value: emptyTagOff);
		elf:rodata:alignTo(alignment: 8);
		elf:rodata:writeU64(v: 0x100000001);
		local Int is typeTagOff: elf:rodata:length();
		elf:rodata:writeU64(v: 0x53545242);
		local Int is typeHdrOff: elf:reserveStringHeader();
		stringCstrOffsets:set(key: '__type_hdr__', value: typeHdrOff);
		stringCstrOffsets:set(key: '__type_c__', value: typeStrC);
		stringCstrOffsets:set(key: '__type_tag__', value: typeTagOff);
		local Int is argcOff: elf:reserveDataWord();
		local Int is argvOff: elf:reserveDataWord();
		local Int is tlsOff: elf:reserveDataWord();
		elf:data:writeZeros(count: 248); # 32 * 8-byte TLS slots (slot 12=argc, 13=argv, 9-11=Cleanup, 14=Slab)
		local Int is arcPruneOff: elf:reserveDataWord();
		elf:data:writeZeros(count: 56); # 8 * 8-byte _spec_arc_prune_state
		local Int is errnoOff: elf:reserveDataWord();
		local Int is heapPtrOff: elf:reserveDataWord();
		local Int is heapEndOff: elf:reserveDataWord();
		local Int is emptyRegOff: elf:reserveDataWord();
		elf:data:writeZeros(count: 24);
		globalDataOffsets:set(key: '__argc__', value: argcOff);
		globalDataOffsets:set(key: '__argv__', value: argvOff);
		globalDataOffsets:set(key: '__tls_i64__', value: tlsOff);
		globalDataOffsets:set(key: '__arc_prune_state__', value: arcPruneOff);
		globalDataOffsets:set(key: '__errno__', value: errnoOff);
		globalDataOffsets:set(key: '__heap_ptr__', value: heapPtrOff);
		globalDataOffsets:set(key: '__heap_end__', value: heapEndOff);
		globalDataOffsets:set(key: '__empty_reg__', value: emptyRegOff);

		times mod:stringLiterals:length() { (Int is si)
			local String is lit: mod:stringLiterals:get(index: si, default: '');
			local Int is cOff: elf:addRodataCstr(text: lit);
			elf:rodata:alignTo(alignment: 8);
			elf:rodata:writeU64(v: 0x100000001);
			elf:rodata:writeU64(v: 0x53545242);
			local Int is hOff: elf:reserveStringHeader();
			stringCstrOffsets:set(key: "{{si}}", value: cOff);
			stringHdrOffsets:set(key: "{{si}}", value: hOff);
			stringLengths:set(key: "{{si}}", value: lit:byteLength());
			strHdrCstrOff:add(item: cOff);
			strHdrPatchOff:add(item: hOff);
		}

		times mod:globalNames:length() { (Int is gi)
			local String is gName: mod:globalNames:get(index: gi, default: '');
			if { gName != '' } then {
				local Int is gOff: elf:reserveDataWord();
				globalDataOffsets:set(key: gName, value: gOff);
			}
		}

		# Reserve .rodata type names and .data vtables / itables for all IR structs.
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local String is qn: if({ st:qualifiedName != '' }, { st:qualifiedName }, { st:name });
			local String is fnStr: if({ st:fullName != '' }, { st:fullName }, { qn });
			rodataSymOffsets:set(key: "@.typename.{{st:name}}", value: elf:addRodataCstr(text: qn));
			rodataSymOffsets:set(key: "@.fullname.{{st:name}}", value: elf:addRodataCstr(text: fnStr));

			local Int is vtLen: if({ st:vtableFns:length() > 0 }, { st:vtableFns:length() }, { 1 });
			elf:data:alignTo(alignment: 8);
			local Int is vtOff: elf:data:length();
			elf:data:writeZeros(count: vtLen * 8);
			globalDataOffsets:set(key: "@.vtable.{{st:name}}", value: vtOff);

			local Int is nIt: st:itableKeys:length();
			if { nIt > 0 } then {
				times nIt { (Int is ii)
					local String is ifName: st:itableKeys:get(index: ii);
					local [String] is fns: st:itableFns:get(index: ii);
					elf:data:alignTo(alignment: 8);
					local Int is itblOff: elf:data:length();
					elf:data:writeZeros(count: fns:length() * 8);
					globalDataOffsets:set(key: "@.itbl.{{st:name}}.{{ifName}}", value: itblOff);
				}
				elf:data:alignTo(alignment: 8);
				local Int is itOff: elf:data:length();
				elf:data:writeZeros(count: (nIt + 1) * 16);
				globalDataOffsets:set(key: "@.itable.{{st:name}}", value: itOff);
			}
		}
	}

	local Function of Int is resolveSymVaddr(String is sym, Int is rodataVaddr, Int is dataVaddr){
		if { sym == '' || sym == 'null' } then { return 0; }
		if { rodataSymOffsets:has(key: sym) } then {
			return rodataVaddr + rodataSymOffsets:get(key: sym, default: 0);
		}
		if { globalDataOffsets:has(key: sym) } then {
			return dataVaddr + globalDataOffsets:get(key: sym, default: 0);
		}
		if { fnOffsets:has(key: sym) } then {
			return Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET + fnOffsets:get(key: sym, default: 0);
		}
		if { sym:startsWith(prefix: '@') } then {
			local String is bare: sym:substring(start: 1, end: sym:length());
			if { fnOffsets:has(key: bare) } then {
				return Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET + fnOffsets:get(key: bare, default: 0);
			}
		}
		return 0;
	}

	local Function is patchStructTables(IrModule is mod, Int is rodataVaddr, Int is dataVaddr){
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local Int is vtLen: st:vtableFns:length();
			if { vtLen > 0 } then {
				local Boolean is hasItable: st:itableKeys:length() > 0;
				if { hasItable } then {
					local Int is itOff: globalDataOffsets:get(key: "@.itable.{{st:name}}", default: 0);
					times st:itableKeys:length() { (Int is ii)
						local String is ifName: st:itableKeys:get(index: ii);
						local [String] is fns: st:itableFns:get(index: ii);
						local Int is itblOff: globalDataOffsets:get(key: "@.itbl.{{st:name}}.{{ifName}}", default: 0);
						times fns:length() { (Int is fi)
							local String is fsym: fns:get(index: fi);
							local Int is fval: 0;
							if { fsym:startsWith(prefix: '__field__:') } then {
								local Array of String is parts: fsym:split(delimiter: ':');
								fval: parseIntOrZero(s: parts:get(index: 2, default: '0')) * 8;
							} else {
								fval: resolveSymVaddr(sym: fsym, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
							}
							elf:data:patchU64(offset: itblOff + fi * 8, v: fval);
						}
						local Int is tagAddr: resolveSymVaddr(sym: "@.typename.{{ifName}}", rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
						elf:data:patchU64(offset: itOff + ii * 16, v: tagAddr);
						elf:data:patchU64(offset: itOff + ii * 16 + 8, v: dataVaddr + itblOff);
					}
				}
				local Int is vtOff: globalDataOffsets:get(key: "@.vtable.{{st:name}}", default: 0);
				times vtLen { (Int is vi)
					local Int is slotVal: 0;
					if { vi == 2 && hasItable } then {
						slotVal: dataVaddr + globalDataOffsets:get(key: "@.itable.{{st:name}}", default: 0);
					} else {
						slotVal: resolveSymVaddr(sym: st:vtableFns:get(index: vi), rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
					}
					elf:data:patchU64(offset: vtOff + vi * 8, v: slotVal);
				}
			}
		}
	}

	local Function of Int is assignSlot(Map of Int is slots, Array of Int is nextOff, String is name, Int is bytes){
		if { slots:has(key: name) } then {
			return slots:get(key: name, default: -8);
		}
		local Int is sz: if({ bytes < 8 }, { 8 }, { (bytes + 7) & -8 });
		local Int is cur: nextOff:get(index: 0, default: 0) + sz;
		nextOff:set(index: 0, item: cur);
		local Int is disp: 0 - cur;
		slots:set(key: name, value: disp);
		return disp;
	}

	local Function is emitGlobalLoad(String is globalName, Int is dstReg){
		local String is normName: if({ globalName:startsWith(prefix: '@') }, { globalName }, { "@{{globalName}}" });
		if { rodataSymOffsets:has(key: normName) } then {
			local Int is rOff: rodataSymOffsets:get(key: normName, default: 0);
			enc:rex(w: true, reg: 0, rm: dstReg);
			enc:code:writeU8(v: 0xB8 + (dstReg & 7));
			dataImmPatchPos:add(item: enc:pos());
			dataImmPatchRodataOff:add(item: rOff);
			dataImmPatchDataOff:add(item: -1);
			enc:code:writeU64(v: 0);
			return;
		}
		local String is key: globalName;
		if { !globalDataOffsets:has(key: key) && globalDataOffsets:has(key: normName) } then {
			key: normName;
		}
		local Int is gOff: -1;
		if { globalDataOffsets:has(key: key) } then {
			gOff: globalDataOffsets:get(key: key, default: 0);
		} else if { knownFnNames:has(key: globalName) } then {
			enc:rex(w: true, reg: 0, rm: dstReg);
			enc:code:writeU8(v: 0xB8 + (dstReg & 7));
			fnImmPatchPos:add(item: enc:pos());
			fnImmPatchNames:add(item: globalName);
			enc:code:writeU64(v: 0);
			return;
		} else {
			gOff: elf:reserveDataWord();
			globalDataOffsets:set(key: key, value: gOff);
		}
		enc:rex(w: true, reg: 0, rm: dstReg);
		enc:code:writeU8(v: 0xB8 + (dstReg & 7));
		dataImmPatchPos:add(item: enc:pos());
		dataImmPatchRodataOff:add(item: -1);
		dataImmPatchDataOff:add(item: gOff);
		enc:code:writeU64(v: 0);
	}

	local Function is emitLoadVal(Map of Int is slots, String is val, Int is dstReg){
		if { val == '' || val == 'null' || val == 'zeroinitializer' || val == 'false' } then {
			enc:xorRR(dst: dstReg, src: dstReg);
			return;
		}
		if { val == 'true' } then {
			enc:movRI64(dst: dstReg, imm: 1);
			return;
		}
		if { slots:has(key: val) } then {
			enc:loadRbp(dst: dstReg, disp: slots:get(key: val, default: -8));
			return;
		}
		if { val:startsWith(prefix: '@') } then {
			emitGlobalLoad(globalName: val, dstReg: dstReg);
			return;
		}
		local Int is parsed: parseIntOrZero(s: val);
		enc:movRI64(dst: dstReg, imm: parsed);
	}

	local Function of Int is parseIntOrZero(String is s){
		local String is t: s:trim();
		if { t == '' } then { return 0; }
		local Int is i: 0;
		local Boolean is neg: false;
		if { t:byteAt(index: 0) == 45 } then {
			neg: true;
			i: 1;
		}
		if { i >= t:length() } then { return 0; }
		local Int is acc: 0;
		while { i < t:length() } {
			local Int is b: t:byteAt(index: i);
			if { b < 48 || b > 57 } then { return 0; }
			acc: acc * 10 + (b - 48);
			i++;
		}
		return if({ neg }, { 0 - acc }, { acc });
	}

	local Function is emitInitObjHeader(String is structName, Int is objReg){
		# [obj + 0] = @.typename.<structName>, [obj + 8] = @.vtable.<structName>
		enc:push(reg: objReg);
		emitGlobalLoad(globalName: "@.typename.{{structName}}", dstReg: X64Encoder:RCX);
		enc:pop(reg: objReg);
		enc:storeMem(base: objReg, disp: 0, src: X64Encoder:RCX);
		enc:push(reg: objReg);
		emitGlobalLoad(globalName: "@.vtable.{{structName}}", dstReg: X64Encoder:RCX);
		enc:pop(reg: objReg);
		enc:storeMem(base: objReg, disp: 8, src: X64Encoder:RCX);
	}

	local Function of Int is pushStackArgs(Map of Int is slots, [String] is args){
		local Int is n: args:length();
		if { n <= 6 } then { return 0; }
		local Int is extra: n - 6;
		local Int is pad: if({ (extra % 2) == 1 }, { 1 }, { 0 });
		if { pad == 1 } then {
			enc:push(reg: X64Encoder:RAX);
		}
		local Int is ai: n - 1;
		while { ai >= 6 } {
			emitLoadVal(slots: slots, val: args:get(index: ai, default: ''), dstReg: X64Encoder:RAX);
			enc:push(reg: X64Encoder:RAX);
			ai: ai - 1;
		}
		return (extra + pad) * 8;
	}

	local Function is popStackArgs(Int is cleanupBytes){
		if { cleanupBytes <= 0 } then { return; }
		enc:movRI64(dst: X64Encoder:R10, imm: cleanupBytes);
		enc:addRR(dst: X64Encoder:RSP, src: X64Encoder:R10);
	}

	local Function is emitArgRegs(Map of Int is slots, [String] is args){
		local [Int] is regOrder: [X64Encoder:RDI, X64Encoder:RSI, X64Encoder:RDX, X64Encoder:RCX, X64Encoder:R8, X64Encoder:R9];
		local Int is n: args:length();
		if { n > 6 } then { n: 6; }
		times n { (Int is ai)
			emitLoadVal(slots: slots, val: args:get(index: ai, default: ''), dstReg: regOrder:get(index: ai));
		}
	}

	local Function is enqueueReachable(
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		String is fnName
	){
		if { fnName != '' && fnName != 'null' && fnByName:has(key: fnName) && !visited:has(key: fnName) } then {
			visited:set(key: fnName, value: true);
			queue:add(item: fnName);
		}
	}

	local Function of Array of IrFunction is collectReachable(IrModule is mod, String is entryName){
		local Map of IrFunction is fnByName: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				fnByName:set(key: fn:name, value: fn);
			}
		}
		local Array of IrFunction is result: Array();
		local Map of Boolean is visited: Map();
		local Array of String is queue: Array();
		enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: entryName);
		enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Heap_allocMem');
		enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Heap_freeMem');
		enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Heap_reallocMem');
		# Ensure vtable/itable targets for all structs are emitted in .text.
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			times st:vtableFns:length() { (Int is vi)
				enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: st:vtableFns:get(index: vi));
			}
			times st:itableKeys:length() { (Int is ii)
				local [String] is fns: st:itableFns:get(index: ii);
				times fns:length() { (Int is fi)
					enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: fns:get(index: fi));
				}
			}
		}
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is name: queue:get(index: qi, default: '');
			qi++;
			local IrFunction is fn: fnByName:get(key: name, default: IrFunction(name: '', retType: IrType:Void));
			result:add(item: fn);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					local IrInst is inst: blk:insts:get(index: ii);
					match inst when [
						IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
							enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: callee);
						},
						IrInst:GlobalAddr: local Function(String is _d, String is globalName){
							enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: globalName);
						},
						else: {}
					]
				}
			}
		}
		return result;
	}

	local Map of Boolean is seenUnsupported: Map();
	local String is unsupportedList: '';

	local Function is recordUnsupported(String is label){
		if { !seenUnsupported:has(key: label) } then {
			seenUnsupported:set(key: label, value: true);
			if { unsupportedList != '' } then { unsupportedList: unsupportedList . ', '; }
			unsupportedList: unsupportedList . label;
		}
	}

	local Function of Boolean is lowerInst(
		IrModule is mod,
		String is fnName,
		Map of Int is slots,
		Array of Int is nextOff,
		IrInst is inst,
		Map of Int is labelPositions,
		Array of Int is brPatchPos,
		Array of String is brPatchLabels
	){
		local Boolean is ok: true;
		match inst when [
			IrInst:ConstInt: local Function(String is dst, Int is value){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				enc:movRI64(dst: X64Encoder:RAX, imm: value);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:ConstIntTy: local Function(String is dst, Int is value, IrType is _ty){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				enc:movRI64(dst: X64Encoder:RAX, imm: value);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:ConstBool: local Function(String is dst, Boolean is value){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				enc:movRI64(dst: X64Encoder:RAX, imm: if({ value }, { 1 }, { 0 }));
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:ConstString: local Function(String is dst, Int is strId){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				local Int is hOff: stringHdrOffsets:get(key: "{{strId}}", default: 0);
				enc:rex(w: true, reg: 0, rm: X64Encoder:RAX);
				enc:code:writeU8(v: 0xB8);
				dataImmPatchPos:add(item: enc:pos());
				dataImmPatchRodataOff:add(item: hOff);
				dataImmPatchDataOff:add(item: -1);
				enc:code:writeU64(v: 0);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:Alloca: local Function(String is slot, IrType is _ty){
				local Int is addrDisp: assignSlot(slots: slots, nextOff: nextOff, name: slot, bytes: 8);
				local Int is storageDisp: assignSlot(slots: slots, nextOff: nextOff, name: "{{slot}}__buf", bytes: 8);
				enc:leaRbp(dst: X64Encoder:RAX, disp: storageDisp);
				enc:storeRbp(disp: addrDisp, src: X64Encoder:RAX);
				enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
				enc:storeRbp(disp: storageDisp, src: X64Encoder:RAX);
			},
			IrInst:AllocaStruct: local Function(String is slot, String is structName){
				local Int is sz: structSize(mod: mod, structName: structName);
				local Int is addrDisp: assignSlot(slots: slots, nextOff: nextOff, name: slot, bytes: 8);
				local Int is storageDisp: assignSlot(slots: slots, nextOff: nextOff, name: "{{slot}}__buf", bytes: sz);
				enc:leaRbp(dst: X64Encoder:RAX, disp: storageDisp);
				enc:storeRbp(disp: addrDisp, src: X64Encoder:RAX);
			},
			IrInst:InitStackObj: local Function(String is dst, String is structName){
				local Int is sz: structSize(mod: mod, structName: structName);
				local Int is addrDisp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				local Int is storageDisp: assignSlot(slots: slots, nextOff: nextOff, name: "{{dst}}__buf", bytes: sz);
				enc:leaRbp(dst: X64Encoder:RDI, disp: storageDisp);
				enc:push(reg: X64Encoder:RDI);
				enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
				enc:movRI64(dst: X64Encoder:RCX, imm: sz);
				enc:repStosb();
				enc:pop(reg: X64Encoder:RAX);
				emitInitObjHeader(structName: structName, objReg: X64Encoder:RAX);
				enc:storeRbp(disp: addrDisp, src: X64Encoder:RAX);
			},
			IrInst:Load: local Function(String is dst, String is slot, IrType is _ty){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: slot, dstReg: X64Encoder:R10);
				enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is _ty){
				emitLoadVal(slots: slots, val: slot, dstReg: X64Encoder:R10);
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RAX);
			},
			IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is _structName, Int is fieldIndex){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: objPtr, dstReg: X64Encoder:RAX);
				enc:movRI64(dst: X64Encoder:RCX, imm: fieldIndex * 8);
				enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: basePtr, dstReg: X64Encoder:RAX);
				enc:movRI64(dst: X64Encoder:RCX, imm: index * 8);
				enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:GlobalAddr: local Function(String is dst, String is globalName){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitGlobalLoad(globalName: globalName, dstReg: X64Encoder:RAX);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:AllocObj: local Function(String is dst, String is structName, String is _destroyFn){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				local Int is sz: structSize(mod: mod, structName: structName);
				enc:movRI64(dst: X64Encoder:RDI, imm: sz);
				enc:xorRR(dst: X64Encoder:RSI, src: X64Encoder:RSI);
				callPatchPos:add(item: enc:callRel32Placeholder());
				callPatchNames:add(item: 'spec_alloc_obj');
				emitInitObjHeader(structName: structName, objReg: X64Encoder:RAX);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is _ty){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: lhs, dstReg: X64Encoder:RAX);
				emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
				if { op == '+' } then { enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); }
				else if { op == '-' } then { enc:subRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); }
				else if { op == '*' } then { enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); }
				else if { op == '/' } then { enc:idivR(src: X64Encoder:RCX); }
				else if { op == '%' } then { enc:idivR(src: X64Encoder:RCX); enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX); }
				else if { op == '&' } then { enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); }
				else if { op == '|' } then { enc:orRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); }
				else if { op == '^' } then { enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); }
				else if { op == '<<' } then { enc:shiftCl(dst: X64Encoder:RAX, subOp: 4); }
				else if { op == '>>' } then { enc:shiftCl(dst: X64Encoder:RAX, subOp: 7); }
				else if { op == '>>>' } then { enc:shiftCl(dst: X64Encoder:RAX, subOp: 5); }
				else if { op == '||' } then {
					enc:orRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
					enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
					enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
					enc:setccRax(cc: 0x95);
				}
				else {
					recordUnsupported(label: "BinOp:{{op}}");
				}
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:UnaryOp: local Function(String is dst, String is op, String is operand, IrType is _ty){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: operand, dstReg: X64Encoder:RAX);
				if { op == '-' } then { enc:negR(dst: X64Encoder:RAX); }
				else if { op == '~' } then {
					enc:movRI64(dst: X64Encoder:RCX, imm: -1);
					enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
				}
				else if { op == '!' } then {
					enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
					enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
					enc:setccRax(cc: 0x94);
				} else {
					recordUnsupported(label: "UnaryOp:{{op}}");
				}
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is _ty){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: lhs, dstReg: X64Encoder:RAX);
				emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
				enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
				local Int is cc: 0x94;
				if { op == '==' || op == 'eq' } then { cc: 0x94; }
				else if { op == '!=' || op == 'ne' } then { cc: 0x95; }
				else if { op == '<' || op == 'slt' } then { cc: 0x9C; }
				else if { op == '<=' || op == 'sle' } then { cc: 0x9E; }
				else if { op == '>' || op == 'sgt' } then { cc: 0x9F; }
				else if { op == '>=' || op == 'sge' } then { cc: 0x9D; }
				else if { op == 'ult' || op == 'u<' } then { cc: 0x92; }
				else if { op == 'ule' || op == 'u<=' } then { cc: 0x96; }
				else if { op == 'ugt' || op == 'u>' } then { cc: 0x97; }
				else if { op == 'uge' || op == 'u>=' } then { cc: 0x93; }
				enc:setccRax(cc: cc);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:IrCast: local Function(String is dst, String is val, IrType is _fromType, IrType is _toType){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:IrCastU: local Function(String is dst, String is val, IrType is _fromType, IrType is _toType){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is _retType, String is callee, [IrType] is _argTypes, [String] is args){
				local Int is clean: pushStackArgs(slots: slots, args: args);
				emitArgRegs(slots: slots, args: args);
				callPatchPos:add(item: enc:callRel32Placeholder());
				callPatchNames:add(item: callee);
				popStackArgs(cleanupBytes: clean);
				if { hasDst && dst != '' } then {
					local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
					enc:storeRbp(disp: d, src: X64Encoder:RAX);
				}
			},
			IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is _retType, String is fnPtr, [IrType] is _argTypes, [String] is args){
				local Int is clean: pushStackArgs(slots: slots, args: args);
				emitLoadVal(slots: slots, val: fnPtr, dstReg: X64Encoder:R11);
				emitArgRegs(slots: slots, args: args);
				enc:callR(reg: X64Encoder:R11);
				popStackArgs(cleanupBytes: clean);
				if { hasDst && dst != '' } then {
					local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
					enc:storeRbp(disp: d, src: X64Encoder:RAX);
				}
			},
			IrInst:Retain: local Function(String is val){
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RDI);
				callPatchPos:add(item: enc:callRel32Placeholder());
				callPatchNames:add(item: 'spec_rt_retain');
			},
			IrInst:Release: local Function(String is val){
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RDI);
				callPatchPos:add(item: enc:callRel32Placeholder());
				callPatchNames:add(item: 'spec_rt_release');
			},
			IrInst:Br: local Function(String is target){
				brPatchPos:add(item: enc:jmpRel32Placeholder());
				brPatchLabels:add(item: target);
			},
			IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){
				emitLoadVal(slots: slots, val: cond, dstReg: X64Encoder:RAX);
				enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
				brPatchPos:add(item: enc:jneRel32Placeholder());
				brPatchLabels:add(item: thenLabel);
				brPatchPos:add(item: enc:jmpRel32Placeholder());
				brPatchLabels:add(item: elseLabel);
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
				if { hasVal } then {
					emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				} else {
					enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
				}
				enc:epilogue();
			},
			IrInst:ConstFloat: local Function(String is _d, String is _t){
				recordUnsupported(label: 'ConstFloat');
			},
			IrInst:ConstFloat32: local Function(String is _d, String is _t){
				recordUnsupported(label: 'ConstFloat32');
			},
			IrInst:IrCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _ft, [IrType] is _at, [String] is _args){
				recordUnsupported(label: 'IrCallVariadic');
			},
			IrInst:IndirectCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is _r, String is fnPtr,
				[IrType] is _ft, [IrType] is _at, [String] is args
			){
				local Int is clean: pushStackArgs(slots: slots, args: args);
				emitLoadVal(slots: slots, val: fnPtr, dstReg: X64Encoder:R11);
				emitArgRegs(slots: slots, args: args);
				enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
				enc:callR(reg: X64Encoder:R11);
				popStackArgs(cleanupBytes: clean);
				if { hasDst && dst != '' } then {
					local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
					enc:storeRbp(disp: d, src: X64Encoder:RAX);
				}
			},
			IrInst:IndirectCallAbi: local Function(
				String is _d, Boolean is _h, String is _ra, String is _ro,
				String is _fp, [String] is _aa, [String] is _args
			){
				recordUnsupported(label: 'IndirectCallAbi');
			}
		]
		return ok;
	}

	local Function of Boolean is lowerFunction(IrModule is mod, IrFunction is fn){
		fnOffsets:set(key: fn:name, value: enc:pos());
		local Map of Int is slots: Map();
		local Array of Int is nextOff: Array([0]);
		local [Int] is regOrder: [X64Encoder:RDI, X64Encoder:RSI, X64Encoder:RDX, X64Encoder:RCX, X64Encoder:R8, X64Encoder:R9];

		# Reserve stack frame placeholder; patched after all local slots are allocated.
		enc:push(reg: X64Encoder:RBP);
		enc:movRR(dst: X64Encoder:RBP, src: X64Encoder:RSP);
		enc:code:writeU8(v: 0x48);
		enc:code:writeU8(v: 0x81);
		enc:code:writeU8(v: 0xEC);
		local Int is framePatchPos: enc:pos();
		enc:code:writeI32(v: 0);

		# Spill incoming SysV register arguments (0..5) and stack arguments (6+) into rbp-relative slots.
		local Int is pn: fn:params:length();
		times pn { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: p:name, bytes: 8);
			if { pi < 6 } then {
				enc:storeRbp(disp: d, src: regOrder:get(index: pi));
			} else {
				enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RBP, disp: 16 + (pi - 6) * 8);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			}
		}

		local Map of Int is labelPositions: Map();
		local Array of Int is brPatchPos: Array();
		local Array of String is brPatchLabels: Array();

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			labelPositions:set(key: blk:label, value: enc:pos());
			times blk:insts:length() { (Int is ii)
				local IrInst is inst: blk:insts:get(index: ii);
				if { !lowerInst(
					mod: mod, fnName: fn:name, slots: slots, nextOff: nextOff, inst: inst,
					labelPositions: labelPositions, brPatchPos: brPatchPos, brPatchLabels: brPatchLabels
				) } then {
					return false;
				}
			}
		}

		# Patch frame size (16-byte aligned).
		local Int is frameSize: (nextOff:get(index: 0, default: 0) + 15) & -16;
		enc:code:patchI32(offset: framePatchPos, v: frameSize);

		# Patch intra-function branches.
		times brPatchPos:length() { (Int is pi)
			local String is lbl: brPatchLabels:get(index: pi, default: '');
			if { labelPositions:has(key: lbl) } then {
				enc:patchRel32(patchPos: brPatchPos:get(index: pi), targetPos: labelPositions:get(key: lbl, default: 0));
			}
		}
		return true;
	}

	## When `Heap` is present in the IR module, routes `malloc`/`free`/`__spec_mem_realloc`
	## through the real pure-Spec `Heap_allocMem`/`Heap_freeMem`/`Heap_reallocMem` functions
	## so buffers are reclaimed via `Slab` and `munmap` instead of leaking in the arena.
	local Function is emitAllocatorTrampolines(){
		if { !fnOffsets:has(key: 'Heap_allocMem') || !fnOffsets:has(key: 'Heap_freeMem') || !fnOffsets:has(key: 'Heap_reallocMem') } then {
			return;
		}
		# malloc(rdi=bytes) -> Heap_allocMem(rdi=0, rsi=bytes)
		local Int is mallocOff: enc:pos();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jpMalloc: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jpMalloc, targetPos: fnOffsets:get(key: 'Heap_allocMem', default: 0));
		fnOffsets:set(key: 'malloc', value: mallocOff);
		fnOffsets:set(key: '__spec_mem_alloc', value: mallocOff);

		# free(rdi=ptr) -> Heap_freeMem(rdi=0, rsi=ptr)
		local Int is freeOff: enc:pos();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jpFree: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jpFree, targetPos: fnOffsets:get(key: 'Heap_freeMem', default: 0));
		fnOffsets:set(key: 'free', value: freeOff);
		fnOffsets:set(key: '__spec_mem_free', value: freeOff);

		# __spec_mem_realloc(rdi=ptr, rsi=bytes) -> Heap_reallocMem(rdi=0, rsi=ptr, rdx=bytes)
		local Int is reallocOff: enc:pos();
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jpRealloc: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jpRealloc, targetPos: fnOffsets:get(key: 'Heap_reallocMem', default: 0));
		fnOffsets:set(key: '__spec_mem_realloc', value: reallocOff);

		# NOTE: Arc_allocObj/Arc_destroyObj trampolines stay disabled until the
		# deterministic Class.spec [17:29] ('i' instead of ']') regression is isolated.
	}

	## Lowers [mod] into a runnable static Linux x86-64 ELF64 executable buffer.
	## Returns an empty [ByteBuf] with [errorMessage] set on failure.
	Function of ByteBuf is buildExecutable(IrModule is mod){
		errorMessage: '';
		elf: Elf64Writer();
		enc: X64Encoder();
		fnOffsets: Map();
		stringHdrOffsets: Map();
		stringCstrOffsets: Map();
		stringLengths: Map();
		globalDataOffsets: Map();
		rodataSymOffsets: Map();
		callPatchPos: Array();
		callPatchNames: Array();
		dataImmPatchPos: Array();
		dataImmPatchRodataOff: Array();
		dataImmPatchDataOff: Array();
		fnImmPatchPos: Array();
		fnImmPatchNames: Array();
		knownFnNames: Map();
		seenUnsupported: Map();
		unsupportedList: '';
		strHdrCstrOff: Array();
		strHdrPatchOff: Array();
		structSizes: Map();

		prepareDataSections(mod: mod);

		# Emit placeholders for runtime vaddrs (patched once final section layout is known).
		local Int is mainCallPatch: elf:emitRuntimeStubs(
			enc: enc,
			argcSlotVaddr: 0,
			argvSlotVaddr: 0,
			tlsBaseVaddr: 0,
			arcPruneStateVaddr: 0,
			errnoSlotVaddr: 0,
			heapPtrSlotVaddr: 0,
			heapEndSlotVaddr: 0,
			nlByteVaddr: 0,
			osNameVaddr: 0,
			emptyRegTableVaddr: 0,
			emptyStrHdrVaddr: 0,
			typeStrHdrVaddr: 0
		);

		# Collect reachable defined IR functions starting from 'main' (or entryFunction).
		local String is entryName: 'main';
		local Array of IrFunction is reachable: collectReachable(mod: mod, entryName: entryName);
		if { reachable:length() == 0 && mod:entryFunction != '' } then {
			entryName: mod:entryFunction;
			reachable: collectReachable(mod: mod, entryName: entryName);
		}
		if { reachable:length() == 0 } then {
			errorMessage: "specnative: entry function '{{entryName}}' not found in IR module.";
			return ByteBuf();
		}
		times reachable:length() { (Int is ri)
			knownFnNames:set(key: reachable:get(index: ri):name, value: true);
		}
		collectFieldPtrStructSizes(fns: reachable);

		# Lower all reachable IR functions.
		times reachable:length() { (Int is fi)
			local IrFunction is fn: reachable:get(index: fi);
			lowerFunction(mod: mod, fn: fn);
		}
		if { unsupportedList != '' } then {
			errorMessage: "specnative: unsupported IR op(s): {{unsupportedList}}.";
			return ByteBuf();
		}
		emitAllocatorTrampolines();

		# Compute final section virtual addresses now that code size is fixed.
		local Int is textLen: enc:pos();
		local Int is rodataOff: Elf64Writer:CODE_OFFSET + textLen;
		local Int is padRodata: (8 - (rodataOff % 8)) % 8;
		rodataOff: rodataOff + padRodata;
		local Int is rodataVaddr: Elf64Writer:BASE_VADDR + rodataOff;
		local Int is dataOff: rodataOff + elf:rodata:length();
		local Int is padData: (8 - (dataOff % 8)) % 8;
		dataOff: dataOff + padData;
		local Int is dataVaddr: Elf64Writer:BASE_VADDR + dataOff;

		# Populate Spec String headers and struct vtables/itables.
		local Int is eHdrOff: stringCstrOffsets:get(key: '__empty_hdr__', default: 0);
		elf:rodata:patchU64(offset: eHdrOff, v: rodataVaddr + stringCstrOffsets:get(key: '__empty_c__', default: 0));
		elf:rodata:patchU64(offset: eHdrOff + 24, v: 1);
		local Int is tHdrOff: stringCstrOffsets:get(key: '__type_hdr__', default: 0);
		elf:rodata:patchU64(offset: tHdrOff, v: rodataVaddr + stringCstrOffsets:get(key: '__type_c__', default: 0));
		elf:rodata:patchU64(offset: tHdrOff + 8, v: 6);
		elf:rodata:patchU64(offset: tHdrOff + 16, v: 6);
		elf:rodata:patchU64(offset: tHdrOff + 24, v: 1);
		patchStructTables(mod: mod, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
		times strHdrPatchOff:length() { (Int is si)
			local Int is hOff: strHdrPatchOff:get(index: si);
			local Int is cOff: strHdrCstrOff:get(index: si);
			local Int is sLen: stringLengths:get(key: "{{si}}", default: 0);
			elf:rodata:patchU64(offset: hOff, v: rodataVaddr + cOff);
			elf:rodata:patchU64(offset: hOff + 8, v: sLen);
			elf:rodata:patchU64(offset: hOff + 16, v: sLen);
			elf:rodata:patchU64(offset: hOff + 24, v: 1);
		}

		# Re-emit runtime stubs with exact resolved virtual addresses (same byte length!).
		local X64Encoder is rtEnc: ();
		local Elf64Writer is rtElf: ();
		mainCallPatch: rtElf:emitRuntimeStubs(
			enc: rtEnc,
			argcSlotVaddr: dataVaddr + globalDataOffsets:get(key: '__argc__', default: 0),
			argvSlotVaddr: dataVaddr + globalDataOffsets:get(key: '__argv__', default: 0),
			tlsBaseVaddr: dataVaddr + globalDataOffsets:get(key: '__tls_i64__', default: 0),
			arcPruneStateVaddr: dataVaddr + globalDataOffsets:get(key: '__arc_prune_state__', default: 0),
			errnoSlotVaddr: dataVaddr + globalDataOffsets:get(key: '__errno__', default: 0),
			heapPtrSlotVaddr: dataVaddr + globalDataOffsets:get(key: '__heap_ptr__', default: 0),
			heapEndSlotVaddr: dataVaddr + globalDataOffsets:get(key: '__heap_end__', default: 0),
			nlByteVaddr: rodataVaddr + stringCstrOffsets:get(key: '__nl__', default: 0),
			osNameVaddr: rodataVaddr + stringCstrOffsets:get(key: '__os__', default: 0),
			emptyRegTableVaddr: dataVaddr + globalDataOffsets:get(key: '__empty_reg__', default: 0),
			emptyStrHdrVaddr: rodataVaddr + stringCstrOffsets:get(key: '__empty_hdr__', default: 0),
			typeStrHdrVaddr: rodataVaddr + stringCstrOffsets:get(key: '__type_hdr__', default: 0)
		);
		times rtEnc:code:length() { (Int is ri)
			enc:code:data:set(index: ri, item: rtEnc:code:byteAt(index: ri));
		}

		# Patch call main inside _start.
		if { !fnOffsets:has(key: entryName) } then {
			errorMessage: "specnative: entry function '{{entryName}}' not found in IR module.";
			return ByteBuf();
		}
		enc:patchRel32(patchPos: mainCallPatch, targetPos: fnOffsets:get(key: entryName, default: 0));

		# Patch all direct calls (defined IR functions or built-in runtime stubs).
		local String is unresolvedCalls: '';
		local Map of Boolean is seenUnresolved: Map();
		times callPatchPos:length() { (Int is ci)
			local String is cname: callPatchNames:get(index: ci, default: '');
			local Int is targetOff: -1;
			if { fnOffsets:has(key: cname) } then {
				targetOff: fnOffsets:get(key: cname, default: -1);
			} else if { rtElf:runtimeOffsets:has(key: cname) } then {
				targetOff: rtElf:runtimeOffsets:get(key: cname, default: -1);
			}
			if { targetOff < 0 } then {
				if { !seenUnresolved:has(key: cname) } then {
					seenUnresolved:set(key: cname, value: true);
					if { unresolvedCalls != '' } then { unresolvedCalls: unresolvedCalls . ', '; }
					unresolvedCalls: unresolvedCalls . cname;
				}
			} else {
				enc:patchRel32(patchPos: callPatchPos:get(index: ci), targetPos: targetOff);
			}
		}
		if { unresolvedCalls != '' } then {
			errorMessage: "specnative: unresolved call target(s): {{unresolvedCalls}}.";
			return ByteBuf();
		}

		# Patch all mov rax, imm64 references into .text (function addresses).
		times fnImmPatchPos:length() { (Int is fi)
			local String is fname: fnImmPatchNames:get(index: fi, default: '');
			if { fnOffsets:has(key: fname) } then {
				local Int is fnVaddr: Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET + fnOffsets:get(key: fname, default: 0);
				enc:code:patchU64(offset: fnImmPatchPos:get(index: fi), v: fnVaddr);
			}
		}

		# Patch all mov rax, imm64 references into .rodata / .data.
		times dataImmPatchPos:length() { (Int is di)
			local Int is rOff: dataImmPatchRodataOff:get(index: di, default: -1);
			local Int is dOff: dataImmPatchDataOff:get(index: di, default: -1);
			local Int is absAddr: if({ rOff >= 0 }, { rodataVaddr + rOff }, { dataVaddr + dOff });
			enc:code:patchU64(offset: dataImmPatchPos:get(index: di), v: absAddr);
		}

		return elf:buildExecutable(textBuf: enc:code, entryCodeOffset: rtElf:startOffset);
	}
}
