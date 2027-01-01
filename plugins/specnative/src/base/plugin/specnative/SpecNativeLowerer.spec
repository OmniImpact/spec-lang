#! Package base:plugin:specnative
#! Stack-slot lowering pass converting a Spec IR [IrModule] into a runnable
#! static Linux x86-64 ELF64 executable via [X64Encoder], [LinuxRuntimeStubs],
#! and [Elf64Writer].

Class is SpecNativeLowerer{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrModule, IrParam, IrStruct, IrType]],
		['base', 'plugin', 'specnative', [AddrReloc, ByteBuf, Elf64Writer, LinuxRuntimeStubs, StaticStringSlot, SymReloc, X64Encoder]],
		['base', 'struct', [Array, Map]]
	];

	String is errorMessage: '';

	local Elf64Writer is elf: ();
	local X64Encoder is enc: ();
	local LinuxRuntimeStubs is rt: ();
	local Map of Int is fnOffsets: Map();
	local Map of Int is stringHdrOffsets: Map();
	local Map of Int is stringCstrOffsets: Map();
	local Map of Int is globalDataOffsets: Map();
	local Map of Int is rodataSymOffsets: Map();
	local Array of SymReloc is callRelocs: Array();
	local Array of AddrReloc is dataRelocs: Array();
	local Array of SymReloc is fnAddrRelocs: Array();
	local Array of StaticStringSlot is staticStrings: Array();
	local Map of Boolean is knownFnNames: Map();
	local Map of Int is structSizes: Map();
	local Map of Boolean is seenUnsupported: Map();
	local String is unsupportedList: '';
	local Map of Boolean is seenUnresolvedGlobals: Map();
	local String is unresolvedGlobals: '';

	local Function of String is stripAt(String is sym){
		if { sym:startsWith(prefix: '@') } then {
			return sym:substring(start: 1, end: sym:length());
		}
		return sym;
	}

	local Function of Int is resolveCodeOffset(String is sym){
		local String is bare: stripAt(sym: sym);
		if { fnOffsets:has(key: bare) } then {
			return fnOffsets:get(key: bare, default: -1);
		}
		if { rt:runtimeOffsets:has(key: bare) } then {
			return rt:runtimeOffsets:get(key: bare, default: -1);
		}
		return -1;
	}

	local Function is emitAddrReloc(Int is dstReg, Int is kind, Int is off){
		dataRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: dstReg), kind: kind, offset: off));
	}

	local Function is emitFnAddrLoad(String is fnName, Int is dstReg){
		fnAddrRelocs:add(item: SymReloc(patchPos: enc:movRI64Placeholder(dst: dstReg), name: fnName));
	}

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
					match blk:insts:get(index: ii) when [
						IrInst:FieldPtr: local Function(String is _dst, String is _objPtr, String is structName, Int is fieldIndex){
							local Int is need: (fieldIndex + 1) * 8;
							if { need < 16 } then { need: 16; }
							if { need > structSizes:get(key: structName, default: 0) } then {
								structSizes:set(key: structName, value: need);
							}
						},
						else: {}
					]
				}
			}
		}
	}

	local Function of StaticStringSlot is addStaticString(String is text){
		local Int is cOff: elf:addRodataCstr(text: text);
		elf:rodata:alignTo(alignment: 8);
		elf:rodata:writeU64(v: 0x100000001); # rc=1, flags=1 (IMMORTAL)
		elf:rodata:writeU64(v: 0x53545242);  # "STRB" tag
		local Int is hOff: elf:reserveRodataBytes(bytes: 64);
		local StaticStringSlot is slot: (hdrOff: hOff, cstrOff: cOff, byteLen: text:byteLength());
		staticStrings:add(item: slot);
		return slot;
	}

	local Function is registerBuiltinString(String is keyPrefix, String is text){
		local StaticStringSlot is slot: addStaticString(text: text);
		stringCstrOffsets:set(key: "{{keyPrefix}}_c__", value: slot:cstrOff);
		stringCstrOffsets:set(key: "{{keyPrefix}}_hdr__", value: slot:hdrOff);
	}

	local Function is patchStaticStrings(Int is rodataVaddr){
		times staticStrings:length() { (Int is si)
			local StaticStringSlot is slot: staticStrings:get(index: si);
			elf:rodata:patchU64(offset: slot:hdrOff, v: rodataVaddr + slot:cstrOff);
			elf:rodata:patchU64(offset: slot:hdrOff + 8, v: slot:byteLen);
			elf:rodata:patchU64(offset: slot:hdrOff + 16, v: slot:byteLen);
			elf:rodata:patchU64(offset: slot:hdrOff + 24, v: 1);
		}
	}

	local Function is prepareDataSections(IrModule is mod){
		stringCstrOffsets:set(key: '__nl__', value: elf:addRodataCstr(text: "\n"));
		stringCstrOffsets:set(key: '__os__', value: elf:addRodataCstr(text: 'linux'));
		registerBuiltinString(keyPrefix: '__empty', text: '');
		registerBuiltinString(keyPrefix: '__type', text: 'String');
		registerBuiltinString(keyPrefix: '__true', text: 'true');
		registerBuiltinString(keyPrefix: '__false', text: 'false');

		globalDataOffsets:set(key: '__argc__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__argv__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__main_tls__', value: elf:reserveDataBytes(bytes: 320));
		globalDataOffsets:set(key: '__arc_prune_state__', value: elf:reserveDataBytes(bytes: 64));
		globalDataOffsets:set(key: '__intern_state__', value: elf:reserveDataBytes(bytes: 16));
		globalDataOffsets:set(key: '__active_threads__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__thread_seq__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__heap_ptr__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__heap_end__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__empty_reg__', value: elf:reserveDataBytes(bytes: 32));

		times mod:stringLiterals:length() { (Int is si)
			local String is lit: mod:stringLiterals:get(index: si, default: '');
			local StaticStringSlot is slot: addStaticString(text: lit);
			stringCstrOffsets:set(key: "{{si}}", value: slot:cstrOff);
			stringHdrOffsets:set(key: "{{si}}", value: slot:hdrOff);
			rodataSymOffsets:set(key: "@.str.{{si}}", value: slot:cstrOff);
		}

		local Int is rttiCount: mod:rttiPairStrIds:length();
		local Int is rttiBytes: if({ rttiCount > 0 }, { rttiCount * 8 }, { 16 });
		globalDataOffsets:set(key: '__spec_rtti_pairs', value: elf:reserveDataBytes(bytes: rttiBytes));

		times mod:globalNames:length() { (Int is gi)
			local String is gName: mod:globalNames:get(index: gi, default: '');
			if { gName != '' } then {
				local Int is gArr: mod:globalArrayLen:get(index: gi, default: 0);
				local Int is gBytes: if({ gArr > 0 }, { gArr * 8 }, { 8 });
				local Int is gOff: elf:reserveDataBytes(bytes: gBytes);
				local String is gInit: mod:globalInits:get(index: gi, default: '');
				if { gArr == 0 && gInit != '' && gInit != '0' && gInit != 'null' && gInit != 'zeroinitializer' && gInit != 'false' } then {
					local Int is iv: if({ gInit == 'true' }, { 1 }, { parseIntOrZero(s: gInit) });
					elf:data:patchU64(offset: gOff, v: iv);
				}
				globalDataOffsets:set(key: gName, value: gOff);
			}
		}

		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local String is qn: if({ st:qualifiedName != '' }, { st:qualifiedName }, { st:name });
			local String is fnStr: if({ st:fullName != '' }, { st:fullName }, { qn });
			rodataSymOffsets:set(key: "@.typename.{{st:name}}", value: elf:addRodataCstr(text: qn));
			rodataSymOffsets:set(key: "@.fullname.{{st:name}}", value: elf:addRodataCstr(text: fnStr));

			local Int is vtLen: if({ st:vtableFns:length() > 0 }, { st:vtableFns:length() }, { 1 });
			globalDataOffsets:set(key: "@.vtable.{{st:name}}", value: elf:reserveDataBytes(bytes: vtLen * 8));

			local Int is nIt: st:itableKeys:length();
			if { nIt > 0 } then {
				times nIt { (Int is ii)
					local String is ifName: st:itableKeys:get(index: ii);
					local [String] is fns: st:itableFns:get(index: ii);
					globalDataOffsets:set(key: "@.itbl.{{st:name}}.{{ifName}}", value: elf:reserveDataBytes(bytes: fns:length() * 8));
				}
				globalDataOffsets:set(key: "@.itable.{{st:name}}", value: elf:reserveDataBytes(bytes: (nIt + 1) * 16));
			}
		}
	}

	local Function is patchRttiPairs(IrModule is mod, Int is rodataVaddr){
		local Int is rttiOff: globalDataOffsets:get(key: '__spec_rtti_pairs', default: 0);
		times mod:rttiPairStrIds:length() { (Int is ri)
			local Int is strId: mod:rttiPairStrIds:get(index: ri, default: -1);
			if { strId >= 0 && stringCstrOffsets:has(key: "{{strId}}") } then {
				local Int is cOff: stringCstrOffsets:get(key: "{{strId}}", default: 0);
				elf:data:patchU64(offset: rttiOff + ri * 8, v: rodataVaddr + cOff);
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
		local Int is codeOff: resolveCodeOffset(sym: sym);
		if { codeOff >= 0 } then {
			return Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET + codeOff;
		}
		return 0;
	}

	local Function is patchItablesForStruct(IrStruct is st, Int is rodataVaddr, Int is dataVaddr){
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

	local Function is patchStructTables(IrModule is mod, Int is rodataVaddr, Int is dataVaddr){
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local Int is vtLen: st:vtableFns:length();
			if { vtLen > 0 } then {
				local Boolean is hasItable: st:itableKeys:length() > 0;
				if { hasItable } then {
					patchItablesForStruct(st: st, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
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

	local Function is recordUnresolvedGlobal(String is name){
		if { !seenUnresolvedGlobals:has(key: name) } then {
			seenUnresolvedGlobals:set(key: name, value: true);
			if { unresolvedGlobals != '' } then { unresolvedGlobals: unresolvedGlobals . ', '; }
			unresolvedGlobals: unresolvedGlobals . name;
		}
	}

	local Function is emitGlobalLoad(String is globalName, Int is dstReg){
		local String is normName: if({ globalName:startsWith(prefix: '@') }, { globalName }, { "@{{globalName}}" });
		if { rodataSymOffsets:has(key: normName) } then {
			emitAddrReloc(dstReg: dstReg, kind: AddrReloc:RODATA, off: rodataSymOffsets:get(key: normName, default: 0));
			return;
		}
		local String is bare: stripAt(sym: globalName);
		if { globalDataOffsets:has(key: globalName) } then {
			emitAddrReloc(dstReg: dstReg, kind: AddrReloc:DATA, off: globalDataOffsets:get(key: globalName, default: 0));
			return;
		}
		if { globalDataOffsets:has(key: normName) } then {
			emitAddrReloc(dstReg: dstReg, kind: AddrReloc:DATA, off: globalDataOffsets:get(key: normName, default: 0));
			return;
		}
		if { globalDataOffsets:has(key: bare) } then {
			emitAddrReloc(dstReg: dstReg, kind: AddrReloc:DATA, off: globalDataOffsets:get(key: bare, default: 0));
			return;
		}
		if { knownFnNames:has(key: bare) || rt:runtimeOffsets:has(key: bare) } then {
			emitFnAddrLoad(fnName: bare, dstReg: dstReg);
			return;
		}
		recordUnresolvedGlobal(name: globalName);
		enc:xorRR(dst: dstReg, src: dstReg);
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
		enc:movRI64(dst: dstReg, imm: parseIntOrZero(s: val));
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

	local Function is emitIndirectCall(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		String is fnPtr,
		[String] is args,
		Boolean is clearAl
	){
		local Int is clean: pushStackArgs(slots: slots, args: args);
		emitLoadVal(slots: slots, val: fnPtr, dstReg: X64Encoder:R11);
		emitArgRegs(slots: slots, args: args);
		if { clearAl } then {
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		}
		enc:callR(reg: X64Encoder:R11);
		popStackArgs(cleanupBytes: clean);
		if { hasDst && dst != '' } then {
			local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
			enc:storeRbp(disp: d, src: X64Encoder:RAX);
		}
	}

	local Function is enqueueReachable(
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		String is fnName
	){
		local String is bare: stripAt(sym: fnName);
		if { bare != '' && bare != 'null' && fnByName:has(key: bare) && !visited:has(key: bare) } then {
			visited:set(key: bare, value: true);
			queue:add(item: bare);
		}
	}

	local Function is enqueueStructMethods(
		IrModule is mod,
		String is structName,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs
	){
		if { structName == '' || visitedStructs:has(key: structName) || !mod:structMap:has(key: structName) } then {
			return;
		}
		visitedStructs:set(key: structName, value: true);
		local IrStruct is st: mod:structMap:get(key: structName, default: IrStruct(name: ''));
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

	local Function is scanInstReachable(
		IrModule is mod,
		IrInst is inst,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs
	){
		match inst when [
			IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
				enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: callee);
			},
			IrInst:GlobalAddr: local Function(String is _d, String is globalName){
				enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: globalName);
				local String is bare: stripAt(sym: globalName);
				if { bare:startsWith(prefix: '.vtable.') } then {
					local String is sn: bare:substring(start: 8, end: bare:length());
					enqueueStructMethods(mod: mod, structName: sn, fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs);
				}
			},
			IrInst:AllocObj: local Function(String is _d, String is structName, String is destroyFn){
				enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: destroyFn);
				enqueueStructMethods(mod: mod, structName: structName, fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs);
			},
			IrInst:InitStackObj: local Function(String is _d, String is structName){
				enqueueStructMethods(mod: mod, structName: structName, fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs);
			},
			IrInst:AllocaStruct: local Function(String is _s, String is structName){
				enqueueStructMethods(mod: mod, structName: structName, fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs);
			},
			else: {}
		]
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
		local Map of Boolean is visitedStructs: Map();
		local Array of String is queue: Array();
		local [String] is seeds: [
			entryName, 'Heap_allocMem', 'Heap_freeMem', 'Heap_reallocMem',
			'Arc_allocObj', 'Arc_allocObjAcyclic', 'Arc_retain', 'Arc_release',
			'Pool_poolFrame', 'Pool_poolReleaseTo', 'Pool_releaseToTransferring', 'Pool_claimPool',
			'Pool_threadCleanup', 'Intern_internCstr'
		];
		times seeds:length() { (Int is si)
			enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: seeds:get(index: si));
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
					scanInstReachable(
						mod: mod, inst: blk:insts:get(index: ii),
						fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs
					);
				}
			}
		}
		return result;
	}

	local Function is recordUnsupported(String is label){
		if { !seenUnsupported:has(key: label) } then {
			seenUnsupported:set(key: label, value: true);
			if { unsupportedList != '' } then { unsupportedList: unsupportedList . ', '; }
			unsupportedList: unsupportedList . label;
		}
	}

	local Function of Int is intBitWidth(IrType is ty){
		return match ty when [
			IrType:I1: { 1 },
			IrType:I8: { 8 },
			IrType:I16: { 16 },
			IrType:I32: { 32 },
			IrType:I64: { 64 },
			else: { 0 }
		];
	}

	local Function is emitMaskBits(Int is bits){
		local Int is mask: (1 << bits) - 1;
		enc:movRI64(dst: X64Encoder:RCX, imm: mask);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
	}

	local Function is emitSignExtendBits(Int is bits){
		local Int is shift: 64 - bits;
		enc:movRI64(dst: X64Encoder:RCX, imm: shift);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 4);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 7);
	}

	local Function is lowerIntCast(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		String is val,
		IrType is fromType,
		IrType is toType,
		Boolean is isUnsigned
	){
		local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
		emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
		local Int is fromBits: intBitWidth(ty: fromType);
		local Int is toBits: intBitWidth(ty: toType);
		if { fromBits > 0 && toBits > 0 } then {
			if { toBits < fromBits } then {
				if { toBits == 1 || isUnsigned } then {
					emitMaskBits(bits: toBits);
				} else {
					emitSignExtendBits(bits: toBits);
				}
			} else if { toBits > fromBits && fromBits < 64 } then {
				if { fromBits == 1 || isUnsigned } then {
					emitMaskBits(bits: fromBits);
				} else {
					emitSignExtendBits(bits: fromBits);
				}
			}
		}
		enc:storeRbp(disp: d, src: X64Encoder:RAX);
	}

	local Function is lowerBinOp(String is op){
		if { op == '+' } then { enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '-' } then { enc:subRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '*' } then { enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '/' } then { enc:idivR(src: X64Encoder:RCX); return; }
		if { op == '%' } then { enc:idivR(src: X64Encoder:RCX); enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX); return; }
		if { op == '&' } then { enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '|' } then { enc:orRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '^' } then { enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '<<' } then { enc:shiftCl(dst: X64Encoder:RAX, subOp: 4); return; }
		if { op == '>>' } then { enc:shiftCl(dst: X64Encoder:RAX, subOp: 7); return; }
		if { op == '>>>' } then { enc:shiftCl(dst: X64Encoder:RAX, subOp: 5); return; }
		if { op == '||' } then {
			enc:orRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
			enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
			enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
			enc:setccRax(cc: 0x95);
			return;
		}
		if { op == '&&' } then {
			enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
			enc:setccRax(cc: 0x95);
			enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
			local Int is andDone: enc:jeRel32Placeholder();
			local Int is andEnd: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: andDone, targetPos: enc:pos());
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
			enc:patchRel32(patchPos: andEnd, targetPos: enc:pos());
			return;
		}
		recordUnsupported(label: "BinOp:{{op}}");
	}

	local Function of Int is cmpCcForOp(String is op){
		if { op == '==' || op == 'eq' } then { return 0x94; }
		if { op == '!=' || op == 'ne' } then { return 0x95; }
		if { op == '<' || op == 'slt' } then { return 0x9C; }
		if { op == '<=' || op == 'sle' } then { return 0x9E; }
		if { op == '>' || op == 'sgt' } then { return 0x9F; }
		if { op == '>=' || op == 'sge' } then { return 0x9D; }
		if { op == 'ult' || op == 'u<' } then { return 0x92; }
		if { op == 'ule' || op == 'u<=' } then { return 0x96; }
		if { op == 'ugt' || op == 'u>' } then { return 0x97; }
		if { op == 'uge' || op == 'u>=' } then { return 0x93; }
		return 0x94;
	}

	local Function is lowerAllocObj(IrModule is mod, Map of Int is slots, Array of Int is nextOff, String is dst, String is structName, String is destroyFn){
		local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
		local Int is sz: structSize(mod: mod, structName: structName);
		enc:movRI64(dst: X64Encoder:RDI, imm: sz);
		local String is bareDfn: stripAt(sym: destroyFn);
		if { bareDfn != '' && bareDfn != 'null' && knownFnNames:has(key: bareDfn) } then {
			emitFnAddrLoad(fnName: bareDfn, dstReg: X64Encoder:RSI);
		} else {
			enc:xorRR(dst: X64Encoder:RSI, src: X64Encoder:RSI);
		}
		callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_alloc_obj'));
		emitInitObjHeader(structName: structName, objReg: X64Encoder:RAX);
		enc:storeRbp(disp: d, src: X64Encoder:RAX);
	}

	local Function is lowerInitStackObj(IrModule is mod, Map of Int is slots, Array of Int is nextOff, String is dst, String is structName){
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
	}

	local Function is lowerUnaryOp(Map of Int is slots, Array of Int is nextOff, String is dst, String is op, String is operand){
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
	}

	local Function is lowerDirectCall(Map of Int is slots, Array of Int is nextOff, String is dst, Boolean is hasDst, String is callee, [String] is args){
		local Int is clean: pushStackArgs(slots: slots, args: args);
		emitArgRegs(slots: slots, args: args);
		callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: callee));
		popStackArgs(cleanupBytes: clean);
		if { hasDst && dst != '' } then {
			local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
			enc:storeRbp(disp: d, src: X64Encoder:RAX);
		}
	}

	local Function is lowerInst(
		IrModule is mod,
		Map of Int is slots,
		Array of Int is nextOff,
		IrInst is inst,
		Array of SymReloc is brRelocs
	){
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
				emitAddrReloc(dstReg: X64Encoder:RAX, kind: AddrReloc:RODATA, off: stringHdrOffsets:get(key: "{{strId}}", default: 0));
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
				lowerInitStackObj(mod: mod, slots: slots, nextOff: nextOff, dst: dst, structName: structName);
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
			IrInst:AllocObj: local Function(String is dst, String is structName, String is destroyFn){
				lowerAllocObj(mod: mod, slots: slots, nextOff: nextOff, dst: dst, structName: structName, destroyFn: destroyFn);
			},
			else: {
				lowerExprAndControlInst(slots: slots, nextOff: nextOff, inst: inst, brRelocs: brRelocs);
			}
		]
	}

	local Function is lowerExprAndControlInst(
		Map of Int is slots,
		Array of Int is nextOff,
		IrInst is inst,
		Array of SymReloc is brRelocs
	){
		match inst when [
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is _ty){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: lhs, dstReg: X64Encoder:RAX);
				emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
				lowerBinOp(op: op);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:UnaryOp: local Function(String is dst, String is op, String is operand, IrType is _ty){
				lowerUnaryOp(slots: slots, nextOff: nextOff, dst: dst, op: op, operand: operand);
			},
			IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is _ty){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				emitLoadVal(slots: slots, val: lhs, dstReg: X64Encoder:RAX);
				emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
				enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
				enc:setccRax(cc: cmpCcForOp(op: op));
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				lowerIntCast(slots: slots, nextOff: nextOff, dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: false);
			},
			IrInst:IrCastU: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				lowerIntCast(slots: slots, nextOff: nextOff, dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: true);
			},
			IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is _r, String is callee, [IrType] is _at, [String] is args){
				lowerDirectCall(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, callee: callee, args: args);
			},
			IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is _r, String is fnPtr, [IrType] is _at, [String] is args){
				emitIndirectCall(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, fnPtr: fnPtr, args: args, clearAl: false);
			},
			IrInst:IndirectCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is _r, String is fnPtr,
				[IrType] is _ft, [IrType] is _at, [String] is args
			){
				emitIndirectCall(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, fnPtr: fnPtr, args: args, clearAl: true);
			},
			IrInst:Retain: local Function(String is val){
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RDI);
				callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_rt_retain'));
			},
			IrInst:Release: local Function(String is val){
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RDI);
				callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_rt_release'));
			},
			IrInst:Br: local Function(String is target){
				brRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: target));
			},
			IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){
				emitLoadVal(slots: slots, val: cond, dstReg: X64Encoder:RAX);
				enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
				brRelocs:add(item: SymReloc(patchPos: enc:jneRel32Placeholder(), name: thenLabel));
				brRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: elseLabel));
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is _ty){
				if { hasVal } then {
					emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				} else {
					enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
				}
				enc:epilogue();
			},
			IrInst:ConstFloat: local Function(String is _d, String is _t){ recordUnsupported(label: 'ConstFloat'); },
			IrInst:ConstFloat32: local Function(String is _d, String is _t){ recordUnsupported(label: 'ConstFloat32'); },
			IrInst:IrCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _ft, [IrType] is _at, [String] is _a){
				recordUnsupported(label: 'IrCallVariadic');
			},
			IrInst:IndirectCallAbi: local Function(String is _d, Boolean is _h, String is _ra, String is _ro, String is _fp, [String] is _aa, [String] is _a){
				recordUnsupported(label: 'IndirectCallAbi');
			},
			else: {}
		]
	}

	local Function is lowerFunction(IrModule is mod, IrFunction is fn){
		fnOffsets:set(key: fn:name, value: enc:pos());
		local Map of Int is slots: Map();
		local Array of Int is nextOff: Array([0]);
		local [Int] is regOrder: [X64Encoder:RDI, X64Encoder:RSI, X64Encoder:RDX, X64Encoder:RCX, X64Encoder:R8, X64Encoder:R9];

		enc:push(reg: X64Encoder:RBP);
		enc:movRR(dst: X64Encoder:RBP, src: X64Encoder:RSP);
		local Int is framePatchPos: enc:subRspPlaceholder();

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
		local Array of SymReloc is brRelocs: Array();

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			labelPositions:set(key: blk:label, value: enc:pos());
			times blk:insts:length() { (Int is ii)
				lowerInst(mod: mod, slots: slots, nextOff: nextOff, inst: blk:insts:get(index: ii), brRelocs: brRelocs);
			}
		}

		local Int is frameSize: (nextOff:get(index: 0, default: 0) + 15) & -16;
		enc:code:patchI32(offset: framePatchPos, v: frameSize);

		times brRelocs:length() { (Int is pi)
			local SymReloc is br: brRelocs:get(index: pi);
			if { labelPositions:has(key: br:name) } then {
				enc:patchRel32(patchPos: br:patchPos, targetPos: labelPositions:get(key: br:name, default: 0));
			}
		}
	}

	local Function of Int is emitSelfNullTrampoline0(String is targetFn){
		local Int is off: enc:pos();
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jp: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jp, targetPos: fnOffsets:get(key: targetFn, default: 0));
		return off;
	}

	local Function of Int is emitSelfNullTrampoline1(String is targetFn){
		local Int is off: enc:pos();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jp: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jp, targetPos: fnOffsets:get(key: targetFn, default: 0));
		return off;
	}

	local Function of Int is emitSelfNullTrampoline2(String is targetFn){
		local Int is off: enc:pos();
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jp: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jp, targetPos: fnOffsets:get(key: targetFn, default: 0));
		return off;
	}

	## Routes heap, ARC, pool, and interning symbols to the pure-Spec `sysinternal` floor when present.
	local Function is emitAllocatorTrampolines(){
		if { fnOffsets:has(key: 'Heap_allocMem') && fnOffsets:has(key: 'Heap_freeMem') && fnOffsets:has(key: 'Heap_reallocMem') } then {
			local Int is malOff: emitSelfNullTrampoline1(targetFn: 'Heap_allocMem');
			fnOffsets:set(key: 'malloc', value: malOff);
			fnOffsets:set(key: '__spec_mem_alloc', value: malOff);
			local Int is freeOff: emitSelfNullTrampoline1(targetFn: 'Heap_freeMem');
			fnOffsets:set(key: 'free', value: freeOff);
			fnOffsets:set(key: '__spec_mem_free', value: freeOff);
			fnOffsets:set(key: '__spec_mem_realloc', value: emitSelfNullTrampoline2(targetFn: 'Heap_reallocMem'));
		}
		if { fnOffsets:has(key: 'Arc_allocObj') && fnOffsets:has(key: 'Arc_allocObjAcyclic') && fnOffsets:has(key: 'Arc_retain') && fnOffsets:has(key: 'Arc_release') } then {
			local Int is aoOff: emitSelfNullTrampoline2(targetFn: 'Arc_allocObj');
			fnOffsets:set(key: 'spec_alloc_obj', value: aoOff);
			fnOffsets:set(key: 'spec_rt_alloc', value: aoOff);
			fnOffsets:set(key: 'spec_rt_alloc_acyclic', value: emitSelfNullTrampoline2(targetFn: 'Arc_allocObjAcyclic'));
			local Int is retOff: emitSelfNullTrampoline1(targetFn: 'Arc_retain');
			fnOffsets:set(key: 'spec_rt_retain', value: retOff);
			fnOffsets:set(key: 'spec_arc_retain', value: retOff);
			fnOffsets:set(key: '__spec_mem_retain_addr', value: retOff);
			local Int is relOff: emitSelfNullTrampoline1(targetFn: 'Arc_release');
			fnOffsets:set(key: 'spec_rt_release', value: relOff);
			fnOffsets:set(key: 'spec_arc_release', value: relOff);
			fnOffsets:set(key: '__spec_mem_release_addr', value: relOff);
		}
		local Boolean is hasPool: fnOffsets:has(key: 'Pool_poolFrame') && fnOffsets:has(key: 'Pool_poolReleaseTo')
			&& fnOffsets:has(key: 'Pool_releaseToTransferring') && fnOffsets:has(key: 'Pool_claimPool');
		if { hasPool } then {
			fnOffsets:set(key: 'spec_pool_frame', value: emitSelfNullTrampoline0(targetFn: 'Pool_poolFrame'));
			fnOffsets:set(key: 'spec_pool_release_to', value: emitSelfNullTrampoline1(targetFn: 'Pool_poolReleaseTo'));
			fnOffsets:set(key: 'spec_pool_release_to_transfer', value: emitSelfNullTrampoline2(targetFn: 'Pool_releaseToTransferring'));
			local Int is cpOff: emitSelfNullTrampoline1(targetFn: 'Pool_claimPool');
			fnOffsets:set(key: 'spec_claim_pool', value: cpOff);
			fnOffsets:set(key: '__spec_mem_claim_pool_addr', value: cpOff);
		}
		if { fnOffsets:has(key: 'Pool_threadCleanup') } then {
			fnOffsets:set(key: 'spec_pool_thread_cleanup', value: emitSelfNullTrampoline0(targetFn: 'Pool_threadCleanup'));
		}
		if { fnOffsets:has(key: 'Intern_internCstr') } then {
			local Int is intOff: enc:pos();
			enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
			local Int is intNull: enc:jeRel32Placeholder();
			enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RDI, disp: 0);
			enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
			local Int is intNoData: enc:jeRel32Placeholder();
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			emitGlobalLoad(globalName: '__intern_state__', dstReg: X64Encoder:RDX);
			local Int is jpInt: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: jpInt, targetPos: fnOffsets:get(key: 'Intern_internCstr', default: 0));
			enc:patchRel32(patchPos: intNull, targetPos: enc:pos());
			enc:patchRel32(patchPos: intNoData, targetPos: enc:pos());
			emitAddrReloc(dstReg: X64Encoder:RAX, kind: AddrReloc:RODATA, off: stringCstrOffsets:get(key: '__empty_hdr__', default: 0));
			enc:ret();
			fnOffsets:set(key: '__spec_mem_intern_str', value: intOff);
		}
	}

	local Function of String is patchCallList(Array of SymReloc is relocs, Map of Boolean is seen){
		local String is unresolved: '';
		times relocs:length() { (Int is ci)
			local SymReloc is r: relocs:get(index: ci);
			local Int is targetOff: resolveCodeOffset(sym: r:name);
			if { targetOff < 0 } then {
				if { !seen:has(key: r:name) } then {
					seen:set(key: r:name, value: true);
					if { unresolved != '' } then { unresolved: unresolved . ', '; }
					unresolved: unresolved . r:name;
				}
			} else {
				enc:patchRel32(patchPos: r:patchPos, targetPos: targetOff);
			}
		}
		return unresolved;
	}

	local Function is resetState(){
		errorMessage: '';
		elf: Elf64Writer();
		enc: X64Encoder();
		rt: LinuxRuntimeStubs();
		fnOffsets: Map();
		stringHdrOffsets: Map();
		stringCstrOffsets: Map();
		globalDataOffsets: Map();
		rodataSymOffsets: Map();
		callRelocs: Array();
		dataRelocs: Array();
		fnAddrRelocs: Array();
		staticStrings: Array();
		knownFnNames: Map();
		structSizes: Map();
		seenUnsupported: Map();
		unsupportedList: '';
		seenUnresolvedGlobals: Map();
		unresolvedGlobals: '';
	}

	## Lowers [mod] into a runnable static Linux x86-64 ELF64 executable buffer.
	## Returns an empty [ByteBuf] with [errorMessage] set on failure.
	Function of ByteBuf is buildExecutable(IrModule is mod){
		resetState();
		prepareDataSections(mod: mod);
		rt:emitAll(enc: enc, dataOffs: globalDataOffsets, rodataOffs: stringCstrOffsets);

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

		times reachable:length() { (Int is fi)
			lowerFunction(mod: mod, fn: reachable:get(index: fi));
		}
		if { unsupportedList != '' } then {
			errorMessage: "specnative: unsupported IR op(s): {{unsupportedList}}.";
			return ByteBuf();
		}
		if { unresolvedGlobals != '' } then {
			errorMessage: "specnative: unresolved global(s): {{unresolvedGlobals}}.";
			return ByteBuf();
		}
		emitAllocatorTrampolines();

		local Int is textLen: enc:pos();
		local Int is textVaddr: Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET;
		local Int is rodataVaddr: Elf64Writer:BASE_VADDR + elf:rodataOffset(textLen: textLen);
		local Int is dataVaddr: Elf64Writer:BASE_VADDR + elf:dataOffset(textLen: textLen);

		patchStaticStrings(rodataVaddr: rodataVaddr);
		patchRttiPairs(mod: mod, rodataVaddr: rodataVaddr);
		patchStructTables(mod: mod, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
		rt:patchRelocations(enc: enc, textVaddr: textVaddr, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);

		if { !fnOffsets:has(key: entryName) } then {
			errorMessage: "specnative: entry function '{{entryName}}' not found in IR module.";
			return ByteBuf();
		}
		enc:patchRel32(patchPos: rt:mainCallPatch, targetPos: fnOffsets:get(key: entryName, default: 0));

		local Map of Boolean is seenUnresolved: Map();
		local String is u1: patchCallList(relocs: callRelocs, seen: seenUnresolved);
		local String is u2: patchCallList(relocs: rt:extCalls, seen: seenUnresolved);
		local String is unresolvedCalls: u1;
		if { u2 != '' } then {
			if { unresolvedCalls != '' } then { unresolvedCalls: unresolvedCalls . ', '; }
			unresolvedCalls: unresolvedCalls . u2;
		}
		if { unresolvedCalls != '' } then {
			errorMessage: "specnative: unresolved call target(s): {{unresolvedCalls}}.";
			return ByteBuf();
		}

		times fnAddrRelocs:length() { (Int is fi)
			local SymReloc is r: fnAddrRelocs:get(index: fi);
			local Int is fOff: resolveCodeOffset(sym: r:name);
			if { fOff >= 0 } then {
				enc:code:patchU64(offset: r:patchPos, v: textVaddr + fOff);
			}
		}

		times rt:extAddrs:length() { (Int is ei)
			local SymReloc is r: rt:extAddrs:get(index: ei);
			local Int is fOff: resolveCodeOffset(sym: r:name);
			local Int is targetOff: if({ fOff >= 0 }, { fOff }, { rt:noopOff });
			enc:code:patchU64(offset: r:patchPos, v: textVaddr + targetOff);
		}

		times dataRelocs:length() { (Int is di)
			local AddrReloc is r: dataRelocs:get(index: di);
			local Int is base: if({ r:kind == AddrReloc:RODATA }, { rodataVaddr }, { dataVaddr });
			enc:code:patchU64(offset: r:patchPos, v: base + r:offset);
		}

		return elf:buildExecutable(textBuf: enc:code, entryCodeOffset: rt:startOffset);
	}
}
