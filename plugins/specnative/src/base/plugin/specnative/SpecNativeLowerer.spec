#! Package base:plugin:specnative
#! Stack-slot lowering pass converting a Spec IR [IrModule] into a runnable
#! static Linux x86-64 ELF64 executable via [X64Encoder], [LinuxRuntimeStubs],
#! and [Elf64Writer].

Class is SpecNativeLowerer{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrDebugVar, IrFunction, IrInst, IrModule, IrParam, IrStruct, IrType]],
		['base', 'plugin', 'specnative', [AcyclicStructAnalysis, AddrReloc, ByteBuf, Elf64DebugEmitter, Elf64Writer, LinuxRegistryEmitter, LinuxRuntimeStubs, StaticStringSlot, SymReloc, X64Encoder, X64Features, X64RegAlloc]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Mem()]
	];

	String is errorMessage: '';
	Boolean is isDynamicOutput: false;

	local Elf64Writer is elf: ();
	local Elf64DebugEmitter is dbg: ();
	local X64RegAlloc is regAlloc: ();
	local Boolean is emitDebug: false;
	local Map of Int is fnConstInts: Map();
	local Map of Int is fnConstFloatBits: Map();
	local Map of Int is fnConstStrings: Map();
	local Map of String is fnGlobalAddrs: Map();
	local Map of Int is fnRegAliases: Map();
	local Map of Int is blkScratchRegs: Map();
	local Map of Int is fnAllocaBufs: Map();
	local Map of String is fnFieldBases: Map();
	local Map of Int is fnFieldDisps: Map();
	local String is curNextBlock: '';
	local X64Encoder is enc: ();
	local LinuxRuntimeStubs is rt: ();
	local LinuxRegistryEmitter is regs: ();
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
	local Map of Boolean is acyclicStructs: Map();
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
		dataRelocs:add(item: AddrReloc(patchPos: enc:leaRipRel32Placeholder(dst: dstReg), kind: kind, offset: off));
	}

	local Function is emitFnAddrLoad(String is fnName, Int is dstReg){
		fnAddrRelocs:add(item: SymReloc(patchPos: enc:leaRipRel32Placeholder(dst: dstReg), name: fnName));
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

	local Function is prepareDataSections(IrModule is mod, Boolean is needsDynamic, Boolean is needsLibm, Array of String is extSyms){
		stringCstrOffsets:set(key: '__nl__', value: elf:addRodataCstr(text: "\n"));
		stringCstrOffsets:set(key: '__os__', value: elf:addRodataCstr(text: 'linux'));
		registerBuiltinString(keyPrefix: '__empty', text: '');
		registerBuiltinString(keyPrefix: '__type', text: 'String');
		registerBuiltinString(keyPrefix: '__true', text: 'true');
		registerBuiltinString(keyPrefix: '__false', text: 'false');
		registerBuiltinString(keyPrefix: '__nan', text: 'NaN');
		registerBuiltinString(keyPrefix: '__inf', text: 'Infinity');
		registerBuiltinString(keyPrefix: '__neginf', text: '-Infinity');

		globalDataOffsets:set(key: '__argc__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__argv__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__main_tls__', value: elf:reserveDataBytes(bytes: 320));
		globalDataOffsets:set(key: '__arc_prune_state__', value: elf:reserveDataBytes(bytes: 64));
		globalDataOffsets:set(key: '__intern_state__', value: elf:reserveDataBytes(bytes: 16));
		globalDataOffsets:set(key: '__active_threads__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__thread_seq__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__in_flight_tasks__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__tls_key__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__os_last_errno__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__os_last_error_cstr__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__cpu_features__', value: elf:reserveDataWord());
		if { needsDynamic } then {
			local [String] is neededLibs: ['libc.so.6'];
			if { needsLibm } then { neededLibs:push(item: 'libm.so.6'); }
			local [String] is dynSyms: [
				'__libc_start_main',
				'dlopen', 'dlsym', 'dlclose', 'dlerror',
				'pthread_key_create', 'pthread_getspecific', 'pthread_setspecific',
				'__errno_location'
			];
			local Map of Boolean is seenDyn: Map();
			times dynSyms:length() { (Int is di)
				seenDyn:set(key: dynSyms:get(index: di), value: true);
			}
			times extSyms:length() { (Int is ei)
				local String is es: extSyms:get(index: ei, default: '');
				if { es != '' && !seenDyn:has(key: es) } then {
					seenDyn:set(key: es, value: true);
					dynSyms:push(item: es);
				}
			}
			elf:prepareDynamicImports(neededLibs: neededLibs, symNames: dynSyms);
		}
		globalDataOffsets:set(key: '__heap_ptr__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__heap_end__', value: elf:reserveDataWord());
		regs:prepare(mod: mod, elf: elf);
		globalDataOffsets:set(key: '__class_reg__', value: regs:classRegOff);
		globalDataOffsets:set(key: '__class_reg_count__', value: regs:classRegCountOff);
		globalDataOffsets:set(key: '__held_reg__', value: regs:heldRegOff);
		globalDataOffsets:set(key: '__visit_reg__', value: regs:visitRegOff);
		globalDataOffsets:set(key: '__visit_reg_count__', value: regs:visitRegCountOff);
		globalDataOffsets:set(key: '__atomic_levels__', value: elf:reserveDataBytes(bytes: 54 * 8));
		globalDataOffsets:set(key: '__atomic_lock__', value: elf:reserveDataWord());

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
			return Elf64Writer:BASE_VADDR + elf:codeOffset() + codeOff;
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

	local Function of Int is regOf(String is val){
		if { regAlloc:paramRegs:has(key: val) } then {
			return regAlloc:paramRegs:get(key: val, default: -1);
		}
		if { regAlloc:ssaRegs:has(key: val) } then {
			return regAlloc:ssaRegs:get(key: val, default: -1);
		}
		if { blkScratchRegs:has(key: val) } then {
			return blkScratchRegs:get(key: val, default: -1);
		}
		if { fnRegAliases:has(key: val) } then {
			return fnRegAliases:get(key: val, default: -1);
		}
		return -1;
	}

	local Function of Boolean is hasRegTarget(String is dst){
		return regAlloc:ssaRegs:has(key: dst) || blkScratchRegs:has(key: dst);
	}

	local Function of Int is targetRegFor(String is dst){
		if { regAlloc:ssaRegs:has(key: dst) } then {
			return regAlloc:ssaRegs:get(key: dst, default: X64Encoder:RAX);
		}
		if { blkScratchRegs:has(key: dst) } then {
			return blkScratchRegs:get(key: dst, default: X64Encoder:RAX);
		}
		return X64Encoder:RAX;
	}

	local Function is emitStoreResult(Map of Int is slots, Array of Int is nextOff, String is dst, Int is srcReg){
		if { hasRegTarget(dst: dst) } then {
			enc:movRR(dst: targetRegFor(dst: dst), src: srcReg);
			return;
		}
		local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
		enc:storeRbp(disp: d, src: srcReg);
	}

	local Function of Int is resolveRegOrLoad(Map of Int is slots, String is val, Int is scratchReg){
		local Int is r: regOf(val: val);
		if { r >= 0 } then { return r; }
		emitLoadVal(slots: slots, val: val, dstReg: scratchReg);
		return scratchReg;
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
		local Int is liveReg: regOf(val: val);
		if { liveReg >= 0 } then {
			enc:movRR(dst: dstReg, src: liveReg);
			return;
		}
		if { fnConstInts:has(key: val) } then {
			enc:movRI64(dst: dstReg, imm: fnConstInts:get(key: val, default: 0));
			return;
		}
		if { fnConstFloatBits:has(key: val) } then {
			enc:movRI64(dst: dstReg, imm: fnConstFloatBits:get(key: val, default: 0));
			return;
		}
		if { fnConstStrings:has(key: val) } then {
			emitAddrReloc(dstReg: dstReg, kind: AddrReloc:RODATA, off: stringHdrOffsets:get(key: "{{fnConstStrings:get(key: val, default: 0)}}", default: 0));
			return;
		}
		if { fnGlobalAddrs:has(key: val) } then {
			emitGlobalLoad(globalName: fnGlobalAddrs:get(key: val, default: ''), dstReg: dstReg);
			return;
		}
		if { fnAllocaBufs:has(key: val) } then {
			enc:leaRbp(dst: dstReg, disp: fnAllocaBufs:get(key: val, default: -8));
			return;
		}
		if { fnFieldBases:has(key: val) } then {
			local String is baseVal: fnFieldBases:get(key: val, default: '');
			local Int is fDisp: fnFieldDisps:get(key: val, default: 0);
			emitLoadVal(slots: slots, val: baseVal, dstReg: dstReg);
			enc:leaMem(dst: dstReg, base: dstReg, disp: fDisp);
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

	local Function of Boolean is isFloatType(IrType is ty){
		return ty == IrType:F64 || ty == IrType:F32;
	}

	local Function of Float is parseFloatExact(String is text){
		local String is t: text:trim();
		if { t == '' } then { return 0.0; }
		local Int is n: t:length();
		local Int is i: 0;
		local Boolean is neg: false;
		if { t:byteAt(index: 0) == 45 } then { neg: true; i: 1; }
		else if { t:byteAt(index: 0) == 43 } then { i: 1; }
		local Int is mant: 0;
		local Int is digits: 0;
		local Int is fracDigits: 0;
		local Boolean is seenDot: false;
		local Boolean is simple: true;
		while { i < n && simple } {
			local Int is ch: t:byteAt(index: i);
			if { ch >= 48 && ch <= 57 } then {
				if { digits < 18 } then {
					mant: mant * 10 + (ch - 48);
					digits++;
					if { seenDot } then { fracDigits++; }
				} else {
					simple: false;
				}
			} else if { ch == 46 && !seenDot } then {
				seenDot: true;
			} else if { ch == 95 } then {
				# skip underscore separator
			} else {
				simple: false;
			}
			i++;
		}
		if { !simple || digits == 0 || fracDigits > 18 } then {
			return t:toFloat(default: 0.0);
		}
		local Float is v: mant as Float;
		if { fracDigits > 0 } then {
			local Int is p10: 1;
			times fracDigits { p10: p10 * 10; }
			v: v / (p10 as Float);
		}
		return if({ neg }, { -v }, { v });
	}

	local Function is emitLoadFloatVal(Map of Int is slots, String is val, IrType is ty, Int is dstXmm){
		if { fnConstFloatBits:has(key: val) } then {
			enc:movRI64(dst: X64Encoder:RAX, imm: fnConstFloatBits:get(key: val, default: 0));
			enc:movqXmmR(xmm: dstXmm, gp: X64Encoder:RAX);
			if { ty == IrType:F32 } then {
				enc:cvtsd2ss(dstXmm: dstXmm, srcXmm: dstXmm);
			}
			return;
		}
		if { slots:has(key: val) } then {
			enc:movsdLoadRbp(xmm: dstXmm, disp: slots:get(key: val, default: -8));
			return;
		}
		local Int is bits: Mem:floatToBits(val: parseFloatExact(text: val));
		enc:movRI64(dst: X64Encoder:RAX, imm: bits);
		enc:movqXmmR(xmm: dstXmm, gp: X64Encoder:RAX);
		if { ty == IrType:F32 } then {
			enc:cvtsd2ss(dstXmm: dstXmm, srcXmm: dstXmm);
		}
	}

	local Function of Int is pushStackArgsTyped(Map of Int is slots, [IrType] is argTypes, [String] is args){
		local Int is n: args:length();
		local Array of Int is stackIndices: Array();
		local Int is gpCount: 0;
		local Int is fpCount: 0;
		times n { (Int is ai)
			local IrType is aty: if({ ai < argTypes:length() }, { argTypes:get(index: ai) }, { IrType:I64 });
			if { isFloatType(ty: aty) } then {
				if { fpCount >= 8 } then { stackIndices:add(item: ai); }
				fpCount++;
			} else {
				if { gpCount >= 6 } then { stackIndices:add(item: ai); }
				gpCount++;
			}
		}
		local Int is extra: stackIndices:length();
		if { extra == 0 } then { return 0; }
		local Int is pad: if({ (extra % 2) == 1 }, { 1 }, { 0 });
		if { pad == 1 } then {
			enc:push(reg: X64Encoder:RAX);
		}
		local Int is si: extra - 1;
		while { si >= 0 } {
			local Int is ai: stackIndices:get(index: si, default: 0);
			local IrType is aty: if({ ai < argTypes:length() }, { argTypes:get(index: ai) }, { IrType:I64 });
			if { isFloatType(ty: aty) } then {
				emitLoadFloatVal(slots: slots, val: args:get(index: ai, default: '0.0'), ty: aty, dstXmm: X64Encoder:XMM0);
				enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
			} else {
				emitLoadVal(slots: slots, val: args:get(index: ai, default: ''), dstReg: X64Encoder:RAX);
			}
			enc:push(reg: X64Encoder:RAX);
			si: si - 1;
		}
		return (extra + pad) * 8;
	}

	local Function is popStackArgs(Int is cleanupBytes){
		if { cleanupBytes <= 0 } then { return; }
		enc:movRI64(dst: X64Encoder:R10, imm: cleanupBytes);
		enc:addRR(dst: X64Encoder:RSP, src: X64Encoder:R10);
	}

	local Function of Int is emitArgRegsTyped(Map of Int is slots, [IrType] is argTypes, [String] is args){
		local [Int] is regOrder: [X64Encoder:RDI, X64Encoder:RSI, X64Encoder:RDX, X64Encoder:RCX, X64Encoder:R8, X64Encoder:R9];
		local Int is gpCount: 0;
		local Int is fpCount: 0;
		times args:length() { (Int is ai)
			local IrType is aty: if({ ai < argTypes:length() }, { argTypes:get(index: ai) }, { IrType:I64 });
			if { isFloatType(ty: aty) } then {
				if { fpCount < 8 } then {
					emitLoadFloatVal(slots: slots, val: args:get(index: ai, default: '0.0'), ty: aty, dstXmm: fpCount);
					fpCount++;
				}
			} else {
				if { gpCount < 6 } then {
					emitLoadVal(slots: slots, val: args:get(index: ai, default: ''), dstReg: regOrder:get(index: gpCount));
					gpCount++;
				}
			}
		}
		return fpCount;
	}

	local Function is emitIndirectCall(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		IrType is retType,
		String is fnPtr,
		[IrType] is argTypes,
		[String] is args,
		Boolean is setAlFpCount
	){
		local Int is clean: pushStackArgsTyped(slots: slots, argTypes: argTypes, args: args);
		emitLoadVal(slots: slots, val: fnPtr, dstReg: X64Encoder:R11);
		local Int is fpUsed: emitArgRegsTyped(slots: slots, argTypes: argTypes, args: args);
		if { setAlFpCount } then {
			enc:movRI64(dst: X64Encoder:RAX, imm: fpUsed);
		}
		enc:callR(reg: X64Encoder:R11);
		popStackArgs(cleanupBytes: clean);
		if { hasDst && dst != '' } then {
			if { isFloatType(ty: retType) } then {
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
			} else {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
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

	local Function is enqueueReflectionRoots(
		IrModule is mod,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs,
		Boolean is classReg,
		Boolean is heldReg,
		Boolean is visitReg
	){
		if { classReg } then {
			times mod:structs:length() { (Int is si)
				local IrStruct is st: mod:structs:get(index: si);
				if { !st:isAnonymous } then {
					enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: st:constructFn);
					enqueueStructMethods(
						mod: mod, structName: st:name, fnByName: fnByName,
						visited: visited, queue: queue, visitedStructs: visitedStructs
					);
					if { mod:emitMethodMeta } then {
						times st:metaMethodFns:length() { (Int is mi)
							enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: st:metaMethodFns:get(index: mi));
						}
					}
				}
			}
		}
		if { heldReg } then {
			times mod:structs:length() { (Int is si)
				local IrStruct is st: mod:structs:get(index: si);
				if { !st:isAnonymous } then {
					times st:heldGetters:length() { (Int is hi)
						enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: st:heldGetters:get(index: hi));
					}
				}
			}
		}
		if { visitReg } then {
			enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Arc_visitByDestroy');
			enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Arc_onVisitEdge');
			enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Arc_addPossibleRoot');
			times mod:visitFns:length() { (Int is vi)
				enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: mod:visitDestroyFns:get(index: vi));
				enqueueReachable(fnByName: fnByName, visited: visited, queue: queue, fnName: mod:visitFns:get(index: vi));
			}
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
		local Map of Boolean is visitedStructs: Map();
		local Array of String is queue: Array();
		local Boolean is addedClassReg: false;
		local Boolean is addedHeldReg: false;
		local Boolean is addedVisitReg: false;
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
					local IrInst is inst: blk:insts:get(index: ii);
					scanInstReachable(
						mod: mod, inst: inst,
						fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs
					);
					match inst when [
						IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
							local String is bare: stripAt(sym: callee);
							if { !addedClassReg && (bare == '__spec_mem_class_reg_addr' || bare == '__spec_mem_class_reg_count') } then {
								addedClassReg: true;
								enqueueReflectionRoots(
									mod: mod, fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs,
									classReg: true, heldReg: false, visitReg: false
								);
							} else if { !addedHeldReg && bare == '__spec_mem_held_reg_addr' } then {
								addedHeldReg: true;
								enqueueReflectionRoots(
									mod: mod, fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs,
									classReg: false, heldReg: true, visitReg: false
								);
							} else if { !addedVisitReg && (bare == '__spec_mem_visit_reg_addr' || bare == '__spec_mem_visit_reg_count') } then {
								addedVisitReg: true;
								enqueueReflectionRoots(
									mod: mod, fnByName: fnByName, visited: visited, queue: queue, visitedStructs: visitedStructs,
									classReg: false, heldReg: false, visitReg: true
								);
							}
						},
						else: {}
					]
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
		emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
		local Int is fromBits: intBitWidth(ty: fromType);
		local Int is toBits: intBitWidth(ty: toType);
		if { fromBits > 0 && toBits > 0 } then {
			if { toBits == 1 } then {
				enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
				enc:setccRax(cc: 0x95);
			} else if { toBits < fromBits } then {
				if { isUnsigned } then {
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
		emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
	}

	local Function is lowerFloatCast(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		String is val,
		IrType is fromType,
		IrType is toType,
		Boolean is isUnsigned
	){
		local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
		local Boolean is fromF: isFloatType(ty: fromType);
		local Boolean is toF: isFloatType(ty: toType);
		if { fromType == IrType:Ptr || toType == IrType:Ptr } then {
			if { fromF } then {
				emitLoadFloatVal(slots: slots, val: val, ty: fromType, dstXmm: X64Encoder:XMM0);
				if { fromType == IrType:F32 } then {
					enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				} else {
					enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				}
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			} else {
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				if { toType == IrType:F32 } then {
					emitMaskBits(bits: 32);
				}
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			}
			return;
		}
		if { fromF && toF } then {
			emitLoadFloatVal(slots: slots, val: val, ty: fromType, dstXmm: X64Encoder:XMM0);
			if { fromType == IrType:F32 && toType == IrType:F64 } then {
				enc:cvtss2sd(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
			} else if { fromType == IrType:F64 && toType == IrType:F32 } then {
				enc:cvtsd2ss(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			} else {
				enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
			}
			return;
		}
		if { !fromF && toF } then {
			emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
			local Int is fromBits: intBitWidth(ty: fromType);
			if { fromBits > 0 && fromBits < 64 } then {
				if { fromBits == 1 || isUnsigned } then {
					emitMaskBits(bits: fromBits);
				} else {
					emitSignExtendBits(bits: fromBits);
				}
			}
			if { toType == IrType:F32 } then {
				enc:cvtsi2ss(dstXmm: X64Encoder:XMM0, srcGp: X64Encoder:RAX);
				enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			} else {
				enc:cvtsi2sd(dstXmm: X64Encoder:XMM0, srcGp: X64Encoder:RAX);
				enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
			}
			return;
		}
		emitLoadFloatVal(slots: slots, val: val, ty: fromType, dstXmm: X64Encoder:XMM0);
		if { toType == IrType:I1 } then {
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
			enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
			if { fromType == IrType:F32 } then {
				enc:ucomiss(lhsXmm: X64Encoder:XMM0, rhsXmm: X64Encoder:XMM1);
			} else {
				enc:ucomisd(lhsXmm: X64Encoder:XMM0, rhsXmm: X64Encoder:XMM1);
			}
			enc:setccRax(cc: 0x95);
			local Int is f2bNan: enc:jpRel32Placeholder();
			local Int is f2bEnd: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: f2bNan, targetPos: enc:pos());
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
			enc:patchRel32(patchPos: f2bEnd, targetPos: enc:pos());
			emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			return;
		}
		if { fromType == IrType:F32 } then {
			enc:cvttss2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM0);
		} else {
			enc:cvttsd2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM0);
		}
		local Int is toBits: intBitWidth(ty: toType);
		if { toBits > 0 && toBits < 64 } then {
			if { toBits == 1 || isUnsigned } then {
				emitMaskBits(bits: toBits);
			} else {
				emitSignExtendBits(bits: toBits);
			}
		}
		emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
	}

	local Function is lowerCast(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		String is val,
		IrType is fromType,
		IrType is toType,
		Boolean is isUnsigned
	){
		if { isFloatType(ty: fromType) || isFloatType(ty: toType) } then {
			lowerFloatCast(slots: slots, nextOff: nextOff, dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: isUnsigned);
			return;
		}
		lowerIntCast(slots: slots, nextOff: nextOff, dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: isUnsigned);
	}

	local Function is computeFloatBinOpToXmm0(
		Map of Int is slots,
		String is op,
		String is lhs,
		String is rhs,
		IrType is ty
	){
		local Int is pfx: if({ ty == IrType:F32 }, { 0xF3 }, { 0xF2 });
		emitLoadFloatVal(slots: slots, val: lhs, ty: ty, dstXmm: X64Encoder:XMM0);
		emitLoadFloatVal(slots: slots, val: rhs, ty: ty, dstXmm: X64Encoder:XMM1);
		if { op == '+' } then { enc:sseScalarOp(prefix: pfx, op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1); }
		else if { op == '-' } then { enc:sseScalarOp(prefix: pfx, op: 0x5C, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1); }
		else if { op == '*' } then { enc:sseScalarOp(prefix: pfx, op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1); }
		else if { op == '/' } then { enc:sseScalarOp(prefix: pfx, op: 0x5E, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1); }
		else if { op == '%' } then {
			if { ty == IrType:F32 } then {
				enc:cvtss2sd(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:cvtss2sd(dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM1);
			}
			callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'fmod'));
			if { ty == IrType:F32 } then {
				enc:cvtsd2ss(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
			}
		} else {
			recordUnsupported(label: "FloatBinOp:{{op}}");
		}
	}

	local Function is lowerFloatBinOp(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		String is op,
		String is lhs,
		String is rhs,
		IrType is ty
	){
		local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
		computeFloatBinOpToXmm0(slots: slots, op: op, lhs: lhs, rhs: rhs, ty: ty);
		if { ty == IrType:F32 } then {
			enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
			enc:storeRbp(disp: d, src: X64Encoder:RAX);
		} else {
			enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
		}
	}

	local Function is lowerFloatCmp(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		String is op,
		String is lhs,
		String is rhs,
		IrType is ty
	){
		emitLoadFloatVal(slots: slots, val: lhs, ty: ty, dstXmm: X64Encoder:XMM0);
		emitLoadFloatVal(slots: slots, val: rhs, ty: ty, dstXmm: X64Encoder:XMM1);
		local Boolean is swap: op == '<' || op == 'olt' || op == '<=' || op == 'ole';
		local Int is aX: if({ swap }, { X64Encoder:XMM1 }, { X64Encoder:XMM0 });
		local Int is bX: if({ swap }, { X64Encoder:XMM0 }, { X64Encoder:XMM1 });
		if { ty == IrType:F32 } then {
			enc:ucomiss(lhsXmm: aX, rhsXmm: bX);
		} else {
			enc:ucomisd(lhsXmm: aX, rhsXmm: bX);
		}
		if { op == '>' || op == 'ogt' || op == '<' || op == 'olt' } then {
			enc:setccRax(cc: 0x97);
		} else if { op == '>=' || op == 'oge' || op == '<=' || op == 'ole' } then {
			enc:setccRax(cc: 0x93);
		} else if { op == '!=' || op == 'ne' || op == 'une' } then {
			enc:setccRax(cc: 0x95);
			local Int is fneNan: enc:jpRel32Placeholder();
			local Int is fneEnd: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: fneNan, targetPos: enc:pos());
			enc:movRI64(dst: X64Encoder:RAX, imm: 1);
			enc:patchRel32(patchPos: fneEnd, targetPos: enc:pos());
		} else {
			enc:setccRax(cc: 0x94);
			local Int is feqNan: enc:jpRel32Placeholder();
			local Int is feqEnd: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: feqNan, targetPos: enc:pos());
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
			enc:patchRel32(patchPos: feqEnd, targetPos: enc:pos());
		}
		emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
	}

	local Function is lowerBinOp(String is op){
		if { op == '+' } then { enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '-' } then { enc:subRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '*' } then { enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX); return; }
		if { op == '/' } then { enc:idivR(src: X64Encoder:RCX); return; }
		if { op == '%' } then { enc:idivR(src: X64Encoder:RCX); enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX); return; }
		if { op == 'u/' } then { enc:udivR(src: X64Encoder:RCX); return; }
		if { op == 'u%' } then { enc:udivR(src: X64Encoder:RCX); enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX); return; }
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
		local Int is sz: structSize(mod: mod, structName: structName);
		enc:movRI64(dst: X64Encoder:RDI, imm: sz);
		local String is bareDfn: stripAt(sym: destroyFn);
		if { bareDfn != '' && bareDfn != 'null' && knownFnNames:has(key: bareDfn) } then {
			emitFnAddrLoad(fnName: bareDfn, dstReg: X64Encoder:RSI);
		} else {
			enc:xorRR(dst: X64Encoder:RSI, src: X64Encoder:RSI);
		}
		local String is allocSym: if({ acyclicStructs:get(key: structName, default: false) }, { 'spec_rt_alloc_acyclic' }, { 'spec_alloc_obj' });
		callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: allocSym));
		emitInitObjHeader(structName: structName, objReg: X64Encoder:RAX);
		emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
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

	local Function is lowerUnaryOp(Map of Int is slots, Array of Int is nextOff, String is dst, String is op, String is operand, IrType is ty){
		if { isFloatType(ty: ty) && op == '-' } then {
			local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
			emitLoadFloatVal(slots: slots, val: operand, ty: ty, dstXmm: X64Encoder:XMM0);
			enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
			local Int is signBit: if({ ty == IrType:F32 }, { 1 << 31 }, { 1 << 63 });
			enc:movRI64(dst: X64Encoder:RCX, imm: signBit);
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
			enc:storeRbp(disp: d, src: X64Encoder:RAX);
			return;
		}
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
		emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
	}

	local Function is emitMemAddrToR10(Map of Int is slots, String is ptrVal, String is offVal){
		emitLoadVal(slots: slots, val: ptrVal, dstReg: X64Encoder:R10);
		if { fnConstInts:has(key: offVal) } then {
			local Int is imm: fnConstInts:get(key: offVal, default: 0);
			if { imm == 0 } then { return; }
			if { imm >= -2147483648 && imm <= 2147483647 } then {
				enc:aluRI32(dst: X64Encoder:R10, subOp: 0, imm: imm);
				return;
			}
		}
		local Int is offReg: resolveRegOrLoad(slots: slots, val: offVal, scratchReg: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:R10, src: offReg);
	}

	local Function of Boolean is tryInlineStaticTlsIntrinsic(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		String is bareCallee,
		[String] is args
	){
		local Int is tlsBase: if({ elf:isDynamic }, { -256 }, { 0 });
		local Int is poolTopDisp: tlsBase + 32;
		local Int is argc: args:length();
		if { argc == 0 && bareCallee == 'spec_pool_frame' } then {
			enc:fsLoadMem(dst: X64Encoder:RAX, disp: poolTopDisp);
			if { hasDst && dst != '' } then {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return true;
		}
		if { argc == 1 && bareCallee == 'spec_pool_release_to' } then {
			local Int is markReg: resolveRegOrLoad(slots: slots, val: args:get(index: 0, default: '0'), scratchReg: X64Encoder:RDI);
			enc:fsLoadMem(dst: X64Encoder:RAX, disp: poolTopDisp);
			enc:cmpRR(lhs: X64Encoder:RAX, rhs: markReg);
			local Int is skipRel: enc:jleRel32Placeholder();
			enc:movRR(dst: X64Encoder:RDI, src: markReg);
			callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_pool_release_to'));
			enc:patchRel32(patchPos: skipRel, targetPos: enc:pos());
			return true;
		}
		if { argc == 2 && bareCallee == 'spec_pool_release_to_transfer' } then {
			local Int is markReg: resolveRegOrLoad(slots: slots, val: args:get(index: 0, default: '0'), scratchReg: X64Encoder:RDI);
			enc:fsLoadMem(dst: X64Encoder:RAX, disp: poolTopDisp);
			enc:cmpRR(lhs: X64Encoder:RAX, rhs: markReg);
			local Int is skipTr: enc:jleRel32Placeholder();
			enc:movRR(dst: X64Encoder:RDI, src: markReg);
			emitLoadVal(slots: slots, val: args:get(index: 1, default: '0'), dstReg: X64Encoder:RSI);
			callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_pool_release_to_transfer'));
			enc:patchRel32(patchPos: skipTr, targetPos: enc:pos());
			return true;
		}
		if { argc == 1 && bareCallee == '__spec_mem_tls_get_i64' } then {
			local String is slotArg: args:get(index: 0, default: '0');
			if { fnConstInts:has(key: slotArg) } then {
				local Int is disp: tlsBase + ((fnConstInts:get(key: slotArg, default: 0) & 31) * 8);
				enc:fsLoadMem(dst: X64Encoder:RAX, disp: disp);
				if { hasDst && dst != '' } then {
					emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
				}
				return true;
			}
		}
		if { argc == 2 && bareCallee == '__spec_mem_tls_set_i64' } then {
			local String is slotArg: args:get(index: 0, default: '0');
			if { fnConstInts:has(key: slotArg) } then {
				local Int is disp: tlsBase + ((fnConstInts:get(key: slotArg, default: 0) & 31) * 8);
				local Int is valReg: resolveRegOrLoad(slots: slots, val: args:get(index: 1, default: '0'), scratchReg: X64Encoder:RAX);
				enc:fsStoreMem(disp: disp, src: valReg);
				return true;
			}
		}
		return false;
	}

	local Function of Boolean is tryInlineMemIntrinsic(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		String is bareCallee,
		[String] is args
	){
		if { tryInlineStaticTlsIntrinsic(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, bareCallee: bareCallee, args: args) } then {
			return true;
		}
		local Int is argc: args:length();
		if { argc == 1 && (bareCallee == '__spec_mem_obj_to_addr' || bareCallee == '__spec_mem_addr_to_obj' || bareCallee == '__spec_mem_check_ptr' || bareCallee == '__spec_mem_check_ptr_nz') } then {
			if { hasDst && dst != '' } then {
				local Int is vReg: resolveRegOrLoad(slots: slots, val: args:get(index: 0, default: '0'), scratchReg: X64Encoder:RAX);
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: vReg);
			}
			return true;
		}
		if { argc == 2 && (bareCallee == '__spec_mem_load_i64' || bareCallee == '__spec_mem_load_ptr') } then {
			local String is ptrArg: args:get(index: 0, default: '0');
			local String is offArg: args:get(index: 1, default: '0');
			if { fnConstInts:has(key: offArg) } then {
				local Int is imm: fnConstInts:get(key: offArg, default: 0);
				if { imm >= -2147483648 && imm <= 2147483647 } then {
					local Int is baseReg: resolveRegOrLoad(slots: slots, val: ptrArg, scratchReg: X64Encoder:R10);
					enc:loadMem(dst: X64Encoder:RAX, base: baseReg, disp: imm);
					if { hasDst && dst != '' } then {
						emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
					}
					return true;
				}
			}
			emitMemAddrToR10(slots: slots, ptrVal: ptrArg, offVal: offArg);
			enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
			if { hasDst && dst != '' } then {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return true;
		}
		if { argc == 3 && (bareCallee == '__spec_mem_store_i64' || bareCallee == '__spec_mem_store_ptr') } then {
			local String is ptrArg: args:get(index: 0, default: '0');
			local String is offArg: args:get(index: 1, default: '0');
			local String is valArg: args:get(index: 2, default: '0');
			if { fnConstInts:has(key: offArg) } then {
				local Int is imm: fnConstInts:get(key: offArg, default: 0);
				if { imm >= -2147483648 && imm <= 2147483647 } then {
					local Int is baseReg: resolveRegOrLoad(slots: slots, val: ptrArg, scratchReg: X64Encoder:R10);
					local Int is valReg: resolveRegOrLoad(slots: slots, val: valArg, scratchReg: X64Encoder:RAX);
					enc:storeMem(base: baseReg, disp: imm, src: valReg);
					return true;
				}
			}
			emitMemAddrToR10(slots: slots, ptrVal: ptrArg, offVal: offArg);
			local Int is valReg: resolveRegOrLoad(slots: slots, val: valArg, scratchReg: X64Encoder:RAX);
			enc:storeMem(base: X64Encoder:R10, disp: 0, src: valReg);
			return true;
		}
		if { argc == 2 && (bareCallee == '__spec_mem_load_byte' || bareCallee == '__spec_mem_load_u32' || bareCallee == '__spec_mem_load_i32' || bareCallee == '__spec_mem_load_s32') } then {
			emitMemAddrToR10(slots: slots, ptrVal: args:get(index: 0, default: '0'), offVal: args:get(index: 1, default: '0'));
			if { bareCallee == '__spec_mem_load_byte' } then {
				enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:R10);
			} else if { bareCallee == '__spec_mem_load_s32' } then {
				enc:loadS32(dst: X64Encoder:RAX, base: X64Encoder:R10);
			} else {
				enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R10);
			}
			if { hasDst && dst != '' } then {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return true;
		}
		if { argc == 3 && (bareCallee == '__spec_mem_store_byte' || bareCallee == '__spec_mem_store_i32') } then {
			emitMemAddrToR10(slots: slots, ptrVal: args:get(index: 0, default: '0'), offVal: args:get(index: 1, default: '0'));
			local Int is valReg: resolveRegOrLoad(slots: slots, val: args:get(index: 2, default: '0'), scratchReg: X64Encoder:RAX);
			if { bareCallee == '__spec_mem_store_byte' } then {
				enc:storeU8(base: X64Encoder:R10, src: valReg);
			} else {
				enc:storeU32(base: X64Encoder:R10, src: valReg);
			}
			return true;
		}
		if { argc == 0 && bareCallee == '__spec_mem_is_multithreaded' } then {
			emitGlobalLoad(globalName: '__active_threads__', dstReg: X64Encoder:R10);
			enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
			enc:aluRI32(dst: X64Encoder:RAX, subOp: 7, imm: 0);
			enc:setccRax(cc: 0x9F);
			if { hasDst && dst != '' } then {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return true;
		}
		return false;
	}

	local Function is lowerDirectCall(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		IrType is retType,
		String is callee,
		[IrType] is argTypes,
		[String] is args,
		Boolean is setAlFpCount: false
	){
		local String is bareCallee: stripAt(sym: callee);
		if { tryInlineMemIntrinsic(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, bareCallee: bareCallee, args: args) } then {
			return;
		}
		if { bareCallee:startsWith(prefix: '__spec_dynlib_call_') && args:length() >= 1 } then {
			local [IrType] is subTypes: [];
			local [String] is subArgs: [];
			local Int is ai: 1;
			while { ai < args:length() } {
				subTypes:push(item: if({ ai < argTypes:length() }, { argTypes:get(index: ai) }, { IrType:I64 }));
				subArgs:push(item: args:get(index: ai, default: '0'));
				ai++;
			}
			emitIndirectCall(
				slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, retType: retType,
				fnPtr: args:get(index: 0, default: '0'), argTypes: subTypes, args: subArgs, setAlFpCount: false
			);
			if { hasDst && dst != '' && (bareCallee:startsWith(prefix: '__spec_dynlib_call_i32_') || bareCallee:startsWith(prefix: '__spec_dynlib_call_u32_')) } then {
				emitLoadVal(slots: slots, val: dst, dstReg: X64Encoder:RAX);
				if { bareCallee:startsWith(prefix: '__spec_dynlib_call_i32_') } then {
					emitSignExtendBits(bits: 32);
				} else {
					emitMaskBits(bits: 32);
				}
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return;
		}
		local Int is clean: pushStackArgsTyped(slots: slots, argTypes: argTypes, args: args);
		local Int is fpUsed: emitArgRegsTyped(slots: slots, argTypes: argTypes, args: args);
		if { setAlFpCount } then {
			enc:movRI64(dst: X64Encoder:RAX, imm: fpUsed);
		}
		callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: callee));
		popStackArgs(cleanupBytes: clean);
		if { hasDst && dst != '' } then {
			if { isFloatType(ty: retType) } then {
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
			} else {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
		}
	}

	local Function of IrType is abiStrToIrType(String is ab){
		local String is t: ab:trim();
		if { t == 'double' || t == 'f64' || t == '<2 x float>' } then { return IrType:F64; }
		if { t == 'float' || t == 'f32' } then { return IrType:F32; }
		return IrType:I64;
	}

	local Function of [IrType] is parseRegEightbytes(String is rty){
		local String is t: rty:trim();
		if { t:startsWith(prefix: '{') && t:endsWith(suffix: '}') } then {
			local String is inner: t:substring(start: 1, end: t:length() - 1);
			local Array of String is parts: inner:split(delimiter: ',');
			local [IrType] is res: [];
			times parts:length() { (Int is pi)
				res:push(item: abiStrToIrType(ab: parts:get(index: pi, default: 'i64')));
			}
			if { res:length() > 0 } then { return res; }
		}
		if { t == 'i128' } then { return [IrType:I64, IrType:I64]; }
		return [abiStrToIrType(ab: t)];
	}

	local Function is storeRegAbiReturn(Map of Int is slots, String is retOutPtr, String is rrt){
		local [IrType] is eb: parseRegEightbytes(rty: rrt);
		enc:push(reg: X64Encoder:RDX);
		enc:push(reg: X64Encoder:RAX);
		enc:subRsp(imm: 16);
		enc:movsdStoreMem(base: X64Encoder:RSP, disp: 0, xmm: X64Encoder:XMM0);
		enc:movsdStoreMem(base: X64Encoder:RSP, disp: 8, xmm: X64Encoder:XMM1);
		emitLoadVal(slots: slots, val: retOutPtr, dstReg: X64Encoder:R10);
		local Int is gpIdx: 0;
		local Int is fpIdx: 0;
		times eb:length() { (Int is ei)
			if { isFloatType(ty: eb:get(index: ei)) } then {
				enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:RSP, disp: fpIdx * 8);
				enc:storeMem(base: X64Encoder:R10, disp: ei * 8, src: X64Encoder:RCX);
				fpIdx++;
			} else {
				enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:RSP, disp: 16 + gpIdx * 8);
				enc:storeMem(base: X64Encoder:R10, disp: ei * 8, src: X64Encoder:RCX);
				gpIdx++;
			}
		}
		enc:movRI64(dst: X64Encoder:RCX, imm: 32);
		enc:addRR(dst: X64Encoder:RSP, src: X64Encoder:RCX);
	}

	local Function of Int is emitAbiStackArgs(Map of Int is slots, [Int] is stackKinds, [String] is stackVals){
		local Int is totalStack: 0;
		times stackKinds:length() { (Int is si)
			local Int is sk: stackKinds:get(index: si, default: 0);
			totalStack: totalStack + if({ sk >= 2 }, { sk - 2 }, { 8 });
		}
		local Int is alignedStack: (totalStack + 15) & -16;
		if { alignedStack <= 0 } then { return 0; }
		enc:subRsp(imm: alignedStack);
		local Int is curOff: 0;
		times stackKinds:length() { (Int is si)
			local Int is sk: stackKinds:get(index: si, default: 0);
			local String is sv: stackVals:get(index: si, default: '0');
			if { sk >= 2 } then {
				local Int is bsz: sk - 2;
				enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSP);
				if { curOff > 0 } then {
					enc:movRI64(dst: X64Encoder:RCX, imm: curOff);
					enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
				}
				emitLoadVal(slots: slots, val: sv, dstReg: X64Encoder:RSI);
				enc:movRI64(dst: X64Encoder:RCX, imm: bsz);
				enc:repMovsb();
				curOff: curOff + bsz;
			} else {
				if { sk == 1 } then {
					emitLoadFloatVal(slots: slots, val: sv, ty: IrType:F64, dstXmm: X64Encoder:XMM0);
					enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				} else {
					emitLoadVal(slots: slots, val: sv, dstReg: X64Encoder:RAX);
				}
				enc:storeMem(base: X64Encoder:RSP, disp: curOff, src: X64Encoder:RAX);
				curOff: curOff + 8;
			}
		}
		return alignedStack;
	}

	local Function is lowerIndirectCallAbi(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		String is retAbi,
		String is retOutPtr,
		String is fnPtr,
		[String] is argAbis,
		[String] is args
	){
		local Boolean is isSret: retAbi:startsWith(prefix: 'sret:');
		local Boolean is isRegRet: retAbi:startsWith(prefix: 'reg:');
		local [IrType] is regTypes: [];
		local [String] is regVals: [];
		local [Int] is stackKinds: []; # 0=scalar GP, 1=scalar FP, >0 = byval byte size (stored as 2+sz)
		local [String] is stackVals: [];
		local Int is gpCount: 0;
		local Int is fpCount: 0;
		if { isSret } then {
			regTypes:push(item: IrType:Ptr);
			regVals:push(item: retOutPtr);
			gpCount++;
		}
		times argAbis:length() { (Int is ai)
			local String is ab: argAbis:get(index: ai, default: 'i64');
			local String is av: args:get(index: ai, default: '0');
			if { ab:startsWith(prefix: 'byval:') } then {
				local Int is bsz: parseIntOrZero(s: ab:substring(start: 6, end: ab:length()));
				if { bsz < 8 } then { bsz: 8; }
				stackKinds:push(item: 2 + ((bsz + 7) & -8));
				stackVals:push(item: av);
			} else if { ab:startsWith(prefix: 'reg:') } then {
				local [IrType] is eb: parseRegEightbytes(rty: ab:substring(start: 4, end: ab:length()));
				local Int is needGp: 0;
				local Int is needFp: 0;
				times eb:length() { (Int is ei)
					if { isFloatType(ty: eb:get(index: ei)) } then { needFp++; } else { needGp++; }
				}
				local Boolean is fitsRegs: (gpCount + needGp <= 6) && (fpCount + needFp <= 8);
				emitLoadVal(slots: slots, val: av, dstReg: X64Encoder:R10);
				times eb:length() { (Int is ei)
					local IrType is ety: eb:get(index: ei);
					local Int is ldDisp: assignSlot(slots: slots, nextOff: nextOff, name: "__abi_r_{{ai}}_{{ei}}_{{enc:pos()}}", bytes: 8);
					enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: ei * 8);
					enc:storeRbp(disp: ldDisp, src: X64Encoder:RAX);
					local String is rk: "__abi_rk_{{ai}}_{{ei}}_{{enc:pos()}}";
					slots:set(key: rk, value: ldDisp);
					if { fitsRegs } then {
						regTypes:push(item: ety);
						regVals:push(item: rk);
						if { isFloatType(ty: ety) } then { fpCount++; } else { gpCount++; }
					} else {
						stackKinds:push(item: if({ isFloatType(ty: ety) }, { 1 }, { 0 }));
						stackVals:push(item: rk);
					}
				}
			} else if { ab:startsWith(prefix: 'copyptr:') } then {
				local Int is sz: parseIntOrZero(s: ab:substring(start: 8, end: ab:length()));
				if { sz < 8 } then { sz: 8; }
				local Int is bufDisp: assignSlot(slots: slots, nextOff: nextOff, name: "__abi_cp_{{ai}}_{{enc:pos()}}", bytes: sz);
				enc:leaRbp(dst: X64Encoder:RDI, disp: bufDisp);
				emitLoadVal(slots: slots, val: av, dstReg: X64Encoder:RSI);
				enc:movRI64(dst: X64Encoder:RCX, imm: sz);
				enc:repMovsb();
				local Int is ptrDisp: assignSlot(slots: slots, nextOff: nextOff, name: "__abi_cp_p_{{ai}}_{{enc:pos()}}", bytes: 8);
				enc:leaRbp(dst: X64Encoder:RAX, disp: bufDisp);
				enc:storeRbp(disp: ptrDisp, src: X64Encoder:RAX);
				local String is kp: "__abi_cpk_{{ai}}_{{enc:pos()}}";
				slots:set(key: kp, value: ptrDisp);
				if { gpCount < 6 } then {
					regTypes:push(item: IrType:Ptr);
					regVals:push(item: kp);
					gpCount++;
				} else {
					stackKinds:push(item: 0);
					stackVals:push(item: kp);
				}
			} else {
				local IrType is sty: abiStrToIrType(ab: ab);
				if { isFloatType(ty: sty) } then {
					if { fpCount < 8 } then { regTypes:push(item: sty); regVals:push(item: av); fpCount++; }
					else { stackKinds:push(item: 1); stackVals:push(item: av); }
				} else {
					if { gpCount < 6 } then { regTypes:push(item: sty); regVals:push(item: av); gpCount++; }
					else { stackKinds:push(item: 0); stackVals:push(item: av); }
				}
			}
		}
		local Int is alignedStack: emitAbiStackArgs(slots: slots, stackKinds: stackKinds, stackVals: stackVals);
		emitLoadVal(slots: slots, val: fnPtr, dstReg: X64Encoder:R11);
		emitArgRegsTyped(slots: slots, argTypes: regTypes, args: regVals);
		enc:callR(reg: X64Encoder:R11);
		popStackArgs(cleanupBytes: alignedStack);
		if { isRegRet } then {
			storeRegAbiReturn(slots: slots, retOutPtr: retOutPtr, rrt: retAbi:substring(start: 4, end: retAbi:length()));
		} else if { hasDst && dst != '' && !isSret } then {
			local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
			if { isFloatType(ty: abiStrToIrType(ab: retAbi)) } then {
				enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
			} else {
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			}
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
				fnConstInts:set(key: dst, value: value);
			},
			IrInst:ConstIntTy: local Function(String is dst, Int is value, IrType is _ty){
				fnConstInts:set(key: dst, value: value);
			},
			IrInst:ConstBool: local Function(String is dst, Boolean is value){
				fnConstInts:set(key: dst, value: if({ value }, { 1 }, { 0 }));
			},
			IrInst:ConstString: local Function(String is dst, Int is strId){
				if { !emitDebug && !hasRegTarget(dst: dst) && regAlloc:useCounts:get(key: dst, default: 0) <= 1 } then {
					fnConstStrings:set(key: dst, value: strId);
					return;
				}
				local Int is dstReg: targetRegFor(dst: dst);
				emitAddrReloc(dstReg: dstReg, kind: AddrReloc:RODATA, off: stringHdrOffsets:get(key: "{{strId}}", default: 0));
				if { !hasRegTarget(dst: dst) } then {
					enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
				}
			},
			IrInst:Alloca: local Function(String is slot, IrType is _ty){
				if { regAlloc:allocaRegs:has(key: slot) } then {
					if { !regAlloc:skipZeroInit:has(key: slot) } then {
						local Int is reg: regAlloc:allocaRegs:get(key: slot, default: X64Encoder:RBX);
						enc:xorRR(dst: reg, src: reg);
					}
				} else {
					local Int is storageDisp: assignSlot(slots: slots, nextOff: nextOff, name: "{{slot}}__buf", bytes: 8);
					fnAllocaBufs:set(key: slot, value: storageDisp);
					if { !regAlloc:skipZeroInit:has(key: slot) } then {
						enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
						enc:storeRbp(disp: storageDisp, src: X64Encoder:RAX);
					}
				}
			},
			IrInst:AllocaStruct: local Function(String is slot, String is structName){
				local Int is sz: structSize(mod: mod, structName: structName);
				local Int is storageDisp: assignSlot(slots: slots, nextOff: nextOff, name: "{{slot}}__buf", bytes: sz);
				fnAllocaBufs:set(key: slot, value: storageDisp);
			},
			IrInst:InitStackObj: local Function(String is dst, String is structName){
				lowerInitStackObj(mod: mod, slots: slots, nextOff: nextOff, dst: dst, structName: structName);
			},
			IrInst:Load: local Function(String is dst, String is slot, IrType is _ty){
				if { regAlloc:allocaRegs:has(key: slot) } then {
					emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: regAlloc:allocaRegs:get(key: slot, default: X64Encoder:RBX));
				} else if { fnAllocaBufs:has(key: slot) } then {
					local Int is targetReg: targetRegFor(dst: dst);
					enc:loadRbp(dst: targetReg, disp: fnAllocaBufs:get(key: slot, default: -8));
					if { !hasRegTarget(dst: dst) } then {
						enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
					}
				} else if { fnFieldBases:has(key: slot) } then {
					local Int is baseReg: resolveRegOrLoad(slots: slots, val: fnFieldBases:get(key: slot, default: ''), scratchReg: X64Encoder:R10);
					local Int is targetReg: targetRegFor(dst: dst);
					enc:loadMem(dst: targetReg, base: baseReg, disp: fnFieldDisps:get(key: slot, default: 0));
					if { !hasRegTarget(dst: dst) } then {
						enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
					}
				} else {
					local Int is ptrReg: resolveRegOrLoad(slots: slots, val: slot, scratchReg: X64Encoder:R10);
					local Int is targetReg: targetRegFor(dst: dst);
					enc:loadMem(dst: targetReg, base: ptrReg, disp: 0);
					if { !hasRegTarget(dst: dst) } then {
						enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
					}
				}
			},
			IrInst:Store: local Function(String is slot, String is val, IrType is ty){
				if { regAlloc:allocaRegs:has(key: slot) } then {
					emitLoadVal(slots: slots, val: val, dstReg: regAlloc:allocaRegs:get(key: slot, default: X64Encoder:RBX));
					return;
				}
				if { isFloatType(ty: ty) } then {
					emitLoadFloatVal(slots: slots, val: val, ty: ty, dstXmm: X64Encoder:XMM0);
					if { ty == IrType:F64 } then {
						if { fnAllocaBufs:has(key: slot) } then {
							enc:movsdStoreRbp(disp: fnAllocaBufs:get(key: slot, default: -8), xmm: X64Encoder:XMM0);
							return;
						}
						if { fnFieldBases:has(key: slot) } then {
							local Int is fBase: resolveRegOrLoad(slots: slots, val: fnFieldBases:get(key: slot, default: ''), scratchReg: X64Encoder:R10);
							enc:movsdStoreMem(base: fBase, disp: fnFieldDisps:get(key: slot, default: 0), xmm: X64Encoder:XMM0);
							return;
						}
					}
					enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				} else {
					emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				}
				if { fnAllocaBufs:has(key: slot) } then {
					enc:storeRbp(disp: fnAllocaBufs:get(key: slot, default: -8), src: X64Encoder:RAX);
				} else if { fnFieldBases:has(key: slot) } then {
					local Int is baseReg: resolveRegOrLoad(slots: slots, val: fnFieldBases:get(key: slot, default: ''), scratchReg: X64Encoder:R10);
					enc:storeMem(base: baseReg, disp: fnFieldDisps:get(key: slot, default: 0), src: X64Encoder:RAX);
				} else {
					local Int is ptrReg: resolveRegOrLoad(slots: slots, val: slot, scratchReg: X64Encoder:R10);
					enc:storeMem(base: ptrReg, disp: 0, src: X64Encoder:RAX);
				}
			},
			IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is _structName, Int is fieldIndex){
				fnFieldBases:set(key: dst, value: objPtr);
				fnFieldDisps:set(key: dst, value: fieldIndex * 8);
			},
			IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
				fnFieldBases:set(key: dst, value: basePtr);
				fnFieldDisps:set(key: dst, value: index * 8);
			},
			IrInst:GlobalAddr: local Function(String is dst, String is globalName){
				if { !emitDebug && !hasRegTarget(dst: dst) && regAlloc:useCounts:get(key: dst, default: 0) <= 1 } then {
					fnGlobalAddrs:set(key: dst, value: globalName);
					return;
				}
				local Int is dstReg: targetRegFor(dst: dst);
				emitGlobalLoad(globalName: globalName, dstReg: dstReg);
				if { !hasRegTarget(dst: dst) } then {
					enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
				}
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
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { isFloatType(ty: ty) } then {
					lowerFloatBinOp(slots: slots, nextOff: nextOff, dst: dst, op: op, lhs: lhs, rhs: rhs, ty: ty);
					return;
				}
				emitLoadVal(slots: slots, val: lhs, dstReg: X64Encoder:RAX);
				if { !tryLowerBinOpImm(op: op, rhs: rhs) } then {
					emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
					lowerBinOp(op: op);
				}
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			},
			IrInst:UnaryOp: local Function(String is dst, String is op, String is operand, IrType is ty){
				lowerUnaryOp(slots: slots, nextOff: nextOff, dst: dst, op: op, operand: operand, ty: ty);
			},
			IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { isFloatType(ty: ty) } then {
					lowerFloatCmp(slots: slots, nextOff: nextOff, dst: dst, op: op, lhs: lhs, rhs: rhs, ty: ty);
					return;
				}
				emitIntCmpFlags(slots: slots, lhs: lhs, rhs: rhs);
				enc:setccRax(cc: cmpCcForOp(op: op));
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			},
			IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				lowerCast(slots: slots, nextOff: nextOff, dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: false);
			},
			IrInst:IrCastU: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
				lowerCast(slots: slots, nextOff: nextOff, dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: true);
			},
			IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				lowerDirectCall(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, retType: retType, callee: callee, argTypes: argTypes, args: args);
			},
			IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				emitIndirectCall(
					slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, retType: retType,
					fnPtr: fnPtr, argTypes: argTypes, args: args, setAlFpCount: false
				);
			},
			IrInst:IndirectCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is _ft, [IrType] is argTypes, [String] is args
			){
				emitIndirectCall(
					slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, retType: retType,
					fnPtr: fnPtr, argTypes: argTypes, args: args, setAlFpCount: true
				);
			},
			IrInst:Retain: local Function(String is val){
				if { val == '' || val == 'null' || (fnConstInts:has(key: val) && fnConstInts:get(key: val, default: 0) == 0) } then {
					return;
				}
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RDI);
				callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_rt_retain'));
			},
			IrInst:Release: local Function(String is val){
				if { val == '' || val == 'null' || (fnConstInts:has(key: val) && fnConstInts:get(key: val, default: 0) == 0) } then {
					return;
				}
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RDI);
				callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_rt_release'));
			},
			IrInst:Br: local Function(String is target){
				if { target != curNextBlock } then {
					brRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: target));
				}
			},
			IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){
				local Int is cReg: resolveRegOrLoad(slots: slots, val: cond, scratchReg: X64Encoder:RAX);
				enc:testRR(lhs: cReg, rhs: cReg);
				if { thenLabel == curNextBlock && elseLabel != curNextBlock } then {
					brRelocs:add(item: SymReloc(patchPos: enc:jeRel32Placeholder(), name: elseLabel));
				} else {
					brRelocs:add(item: SymReloc(patchPos: enc:jneRel32Placeholder(), name: thenLabel));
					if { elseLabel != curNextBlock } then {
						brRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: elseLabel));
					}
				}
			},
			IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
				if { hasVal } then {
					if { isFloatType(ty: ty) } then {
						emitLoadFloatVal(slots: slots, val: val, ty: ty, dstXmm: X64Encoder:XMM0);
					} else {
						emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
					}
				} else {
					enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
				}
				emitFnEpilogue();
			},
			IrInst:ConstFloat: local Function(String is dst, String is text){
				fnConstFloatBits:set(key: dst, value: Mem:floatToBits(val: parseFloatExact(text: text)));
			},
			IrInst:ConstFloat32: local Function(String is dst, String is text){
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				local Int is bits: Mem:floatToBits(val: parseFloatExact(text: text));
				enc:movRI64(dst: X64Encoder:RAX, imm: bits);
				enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RAX);
				enc:cvtsd2ss(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			},
			IrInst:IrCallVariadic: local Function(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is _ft, [IrType] is argTypes, [String] is args
			){
				lowerDirectCall(
					slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, retType: retType,
					callee: callee, argTypes: argTypes, args: args, setAlFpCount: true
				);
			},
			IrInst:IndirectCallAbi: local Function(
				String is dst, Boolean is hasDst, String is retAbi, String is retOutPtr,
				String is fnPtr, [String] is argAbis, [String] is args
			){
				lowerIndirectCallAbi(
					slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, retAbi: retAbi,
					retOutPtr: retOutPtr, fnPtr: fnPtr, argAbis: argAbis, args: args
				);
			},
			else: {}
		]
	}

	local Function of Boolean is tryLowerBinOpImmReg(Int is reg, String is op, String is rhs){
		if { !fnConstInts:has(key: rhs) } then { return false; }
		local Int is imm: fnConstInts:get(key: rhs, default: 0);
		if { imm < -2147483648 || imm > 2147483647 } then { return false; }
		if { op == '+' } then { enc:aluRI32(dst: reg, subOp: 0, imm: imm); return true; }
		if { op == '-' } then { enc:aluRI32(dst: reg, subOp: 5, imm: imm); return true; }
		if { op == '&' } then { enc:aluRI32(dst: reg, subOp: 4, imm: imm); return true; }
		if { op == '|' } then { enc:aluRI32(dst: reg, subOp: 1, imm: imm); return true; }
		if { op == '^' } then { enc:aluRI32(dst: reg, subOp: 6, imm: imm); return true; }
		if { op == '*' } then { enc:imulRRI32(dst: reg, src: reg, imm: imm); return true; }
		if { op == '<<' } then { enc:shiftImm8(dst: reg, subOp: 4, count: imm); return true; }
		if { op == '>>' } then { enc:shiftImm8(dst: reg, subOp: 7, count: imm); return true; }
		if { op == '>>>' } then { enc:shiftImm8(dst: reg, subOp: 5, count: imm); return true; }
		return false;
	}

	local Function of Boolean is tryLowerBinOpImm(String is op, String is rhs){
		return tryLowerBinOpImmReg(reg: X64Encoder:RAX, op: op, rhs: rhs);
	}

	local Function of Boolean is tryLowerInPlaceRegOp(Int is dstReg, String is op, Int is rhsReg){
		if { op == '+' } then { enc:addRR(dst: dstReg, src: rhsReg); return true; }
		if { op == '-' } then { enc:subRR(dst: dstReg, src: rhsReg); return true; }
		if { op == '*' } then { enc:imulRR(dst: dstReg, src: rhsReg); return true; }
		if { op == '&' } then { enc:andRR(dst: dstReg, src: rhsReg); return true; }
		if { op == '|' } then { enc:orRR(dst: dstReg, src: rhsReg); return true; }
		if { op == '^' } then { enc:xorRR(dst: dstReg, src: rhsReg); return true; }
		return false;
	}

	local Function of Boolean is tryAliasLoad(Map of Int is slots, IrBlock is blk, Int is ii){
		if { emitDebug } then { return false; }
		return match blk:insts:get(index: ii) when [
			IrInst:Load: local Function of Boolean(String is dst, String is slot, IrType is _ty){
				if { hasRegTarget(dst: dst) } then { return false; }
				if { regAlloc:allocaRegs:has(key: slot) } then {
					if { regAlloc:isLoadLocalBeforeStore(blk: blk, loadIdx: ii, dst: dst, slot: slot) } then {
						fnRegAliases:set(key: dst, value: regAlloc:allocaRegs:get(key: slot, default: X64Encoder:RBX));
						return true;
					}
					return false;
				}
				if { fnAllocaBufs:has(key: slot) && regAlloc:scalarAllocas:has(key: slot) && !regAlloc:addrTaken:has(key: slot) } then {
					if { regAlloc:isLoadLocalBeforeStore(blk: blk, loadIdx: ii, dst: dst, slot: slot) } then {
						slots:set(key: dst, value: fnAllocaBufs:get(key: slot, default: -8));
						return true;
					}
				}
				return false;
			},
			else: { false }
		];
	}

	local Function of Boolean is tryFuseBinOpStore(Map of Int is slots, IrBlock is blk, Int is ii){
		if { emitDebug || ii + 1 >= blk:insts:length() } then { return false; }
		return match blk:insts:get(index: ii) when [
			IrInst:BinOp: local Function of Boolean(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { regAlloc:useCounts:get(key: dst, default: 0) != 1 } then { return false; }
				return match blk:insts:get(index: ii + 1) when [
					IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is storeTy){
						if { val != dst || ty != storeTy } then { return false; }
						if { isFloatType(ty: ty) } then {
							if { !fnAllocaBufs:has(key: slot) } then { return false; }
							computeFloatBinOpToXmm0(slots: slots, op: op, lhs: lhs, rhs: rhs, ty: ty);
							local Int is fDisp: fnAllocaBufs:get(key: slot, default: -8);
							if { ty == IrType:F32 } then {
								enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
								enc:storeRbp(disp: fDisp, src: X64Encoder:RAX);
							} else {
								enc:movsdStoreRbp(disp: fDisp, xmm: X64Encoder:XMM0);
							}
							return true;
						}
						if { !regAlloc:allocaRegs:has(key: slot) } then { return false; }
						local Int is dstReg: regAlloc:allocaRegs:get(key: slot, default: X64Encoder:RBX);
						if { regOf(val: lhs) == dstReg } then {
							if { tryLowerBinOpImmReg(reg: dstReg, op: op, rhs: rhs) } then { return true; }
							if { op == '+' || op == '-' || op == '*' || op == '&' || op == '|' || op == '^' } then {
								local Int is rReg: resolveRegOrLoad(slots: slots, val: rhs, scratchReg: X64Encoder:RCX);
								return tryLowerInPlaceRegOp(dstReg: dstReg, op: op, rhsReg: rReg);
							}
						}
						emitLoadVal(slots: slots, val: lhs, dstReg: X64Encoder:RAX);
						if { !tryLowerBinOpImm(op: op, rhs: rhs) } then {
							emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
							lowerBinOp(op: op);
						}
						enc:movRR(dst: dstReg, src: X64Encoder:RAX);
						return true;
					},
					else: { false }
				];
			},
			else: { false }
		];
	}

	local Function is emitIntCmpFlags(Map of Int is slots, String is lhs, String is rhs){
		local Int is lReg: resolveRegOrLoad(slots: slots, val: lhs, scratchReg: X64Encoder:RAX);
		if { fnConstInts:has(key: rhs) } then {
			local Int is imm: fnConstInts:get(key: rhs, default: 0);
			if { imm >= -2147483648 && imm <= 2147483647 } then {
				enc:aluRI32(dst: lReg, subOp: 7, imm: imm);
				return;
			}
		}
		local Int is rReg: resolveRegOrLoad(slots: slots, val: rhs, scratchReg: X64Encoder:RCX);
		enc:cmpRR(lhs: lReg, rhs: rReg);
	}

	local Function of Boolean is tryFuseCmpCondBr(
		Map of Int is slots,
		IrBlock is blk,
		Int is ii,
		Array of SymReloc is brRelocs
	){
		if { ii + 1 != blk:insts:length() - 1 } then { return false; }
		return match blk:insts:get(index: ii) when [
			IrInst:Cmp: local Function of Boolean(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { regAlloc:useCounts:get(key: dst, default: 0) != 1 } then { return false; }
				return match blk:insts:get(index: ii + 1) when [
					IrInst:CondBr: local Function of Boolean(String is cond, String is thenLabel, String is elseLabel){
						if { cond != dst } then { return false; }
						local Int is cc: 0;
						if { isFloatType(ty: ty) } then {
							local Boolean is isGt: op == '>' || op == 'ogt' || op == '<' || op == 'olt';
							local Boolean is isGe: op == '>=' || op == 'oge' || op == '<=' || op == 'ole';
							if { !isGt && !isGe } then { return false; }
							emitLoadFloatVal(slots: slots, val: lhs, ty: ty, dstXmm: X64Encoder:XMM0);
							emitLoadFloatVal(slots: slots, val: rhs, ty: ty, dstXmm: X64Encoder:XMM1);
							local Boolean is swap: op == '<' || op == 'olt' || op == '<=' || op == 'ole';
							local Int is aX: if({ swap }, { X64Encoder:XMM1 }, { X64Encoder:XMM0 });
							local Int is bX: if({ swap }, { X64Encoder:XMM0 }, { X64Encoder:XMM1 });
							if { ty == IrType:F32 } then {
								enc:ucomiss(lhsXmm: aX, rhsXmm: bX);
							} else {
								enc:ucomisd(lhsXmm: aX, rhsXmm: bX);
							}
							cc: if({ isGt }, { 0x97 }, { 0x93 });
						} else {
							emitIntCmpFlags(slots: slots, lhs: lhs, rhs: rhs);
							cc: cmpCcForOp(op: op);
						}
						if { thenLabel == curNextBlock && elseLabel != curNextBlock } then {
							brRelocs:add(item: SymReloc(patchPos: enc:jccRel32Placeholder(cc: cc ^ 1), name: elseLabel));
						} else {
							brRelocs:add(item: SymReloc(patchPos: enc:jccRel32Placeholder(cc: cc), name: thenLabel));
							if { elseLabel != curNextBlock } then {
								brRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: elseLabel));
							}
						}
						return true;
					},
					else: { false }
				];
			},
			else: { false }
		];
	}

	local Function is emitFnEpilogue(){
		local Int is nSaved: regAlloc:usedRegs:length();
		if { nSaved == 0 } then {
			enc:epilogue();
			return;
		}
		enc:leaRbp(dst: X64Encoder:RSP, disp: 0 - (nSaved * 8));
		local Int is ri: nSaved - 1;
		while { ri >= 0 } {
			enc:pop(reg: regAlloc:usedRegs:get(index: ri, default: X64Encoder:RBX));
			ri--;
		}
		enc:pop(reg: X64Encoder:RBP);
		enc:ret();
	}

	local Function is emitParamPrologue(IrFunction is fn, Map of Int is slots, Array of Int is nextOff){
		local [Int] is regOrder: [X64Encoder:RDI, X64Encoder:RSI, X64Encoder:RDX, X64Encoder:RCX, X64Encoder:R8, X64Encoder:R9];
		local Int is pn: fn:params:length();
		local Int is gpIdx: 0;
		local Int is fpIdx: 0;
		local Int is stackIdx: 0;
		times pn { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			if { isFloatType(ty: p:ty) } then {
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: p:name, bytes: 8);
				if { fpIdx < 8 } then {
					enc:movsdStoreRbp(disp: d, xmm: fpIdx);
					fpIdx++;
				} else {
					enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RBP, disp: 16 + stackIdx * 8);
					enc:storeRbp(disp: d, src: X64Encoder:RAX);
					stackIdx++;
				}
			} else if { regAlloc:paramRegs:has(key: p:name) } then {
				local Int is pReg: regAlloc:paramRegs:get(key: p:name, default: X64Encoder:RBX);
				if { gpIdx < 6 } then {
					enc:movRR(dst: pReg, src: regOrder:get(index: gpIdx));
					gpIdx++;
				} else {
					enc:loadMem(dst: pReg, base: X64Encoder:RBP, disp: 16 + stackIdx * 8);
					stackIdx++;
				}
			} else {
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: p:name, bytes: 8);
				if { gpIdx < 6 } then {
					enc:storeRbp(disp: d, src: regOrder:get(index: gpIdx));
					gpIdx++;
				} else {
					enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RBP, disp: 16 + stackIdx * 8);
					enc:storeRbp(disp: d, src: X64Encoder:RAX);
					stackIdx++;
				}
			}
		}
	}

	local Function is lowerFunction(IrModule is mod, IrFunction is fn){
		local Int is fnStartOff: enc:pos();
		fnOffsets:set(key: fn:name, value: fnStartOff);
		local Int is fnFileId: if({ emitDebug }, { dbg:internFile(path: fn:sourceFile) }, { 0 });
		local Int is subIdx: if({ emitDebug }, { dbg:beginSubprogram(name: fn:name, fileId: fnFileId, line: fn:line, startOff: fnStartOff) }, { -1 });
		if { emitDebug } then { dbg:beginFunctionLines(); }
		fnConstInts: Map();
		fnConstFloatBits: Map();
		fnConstStrings: Map();
		fnGlobalAddrs: Map();
		fnRegAliases: Map();
		blkScratchRegs: Map();
		fnAllocaBufs: Map();
		fnFieldBases: Map();
		fnFieldDisps: Map();
		regAlloc:analyze(fn: fn, disabled: emitDebug);
		local Int is savedBytes: regAlloc:usedRegs:length() * 8;
		local Map of Int is slots: Map();
		local Array of Int is nextOff: Array([savedBytes]);

		enc:push(reg: X64Encoder:RBP);
		enc:movRR(dst: X64Encoder:RBP, src: X64Encoder:RSP);
		times regAlloc:usedRegs:length() { (Int is ri)
			enc:push(reg: regAlloc:usedRegs:get(index: ri, default: X64Encoder:RBX));
		}
		local Int is framePatchPos: enc:subRspPlaceholder();
		emitParamPrologue(fn: fn, slots: slots, nextOff: nextOff);

		local Map of Int is labelPositions: Map();
		local Array of SymReloc is brRelocs: Array();

		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			blkScratchRegs: regAlloc:allocateBlockScratch(blk: blk, disabled: emitDebug);
			curNextBlock: if({ bi + 1 < fn:blocks:length() }, { fn:blocks:get(index: bi + 1):label }, { '' });
			labelPositions:set(key: blk:label, value: enc:pos());
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				if { emitDebug && ii < blk:instLines:length() } then {
					local Int is ln: blk:instLines:get(index: ii, default: 0);
					local Int is col: if({ ii < blk:instCols:length() }, { blk:instCols:get(index: ii, default: 1) }, { 1 });
					if { ln > 0 } then {
						dbg:addLine(codeOff: enc:pos(), fileId: fnFileId, line: ln, col: col);
					}
				}
				if { tryAliasLoad(slots: slots, blk: blk, ii: ii) } then {
					ii++;
				} else if { tryFuseBinOpStore(slots: slots, blk: blk, ii: ii) } then {
					ii: ii + 2;
				} else if { tryFuseCmpCondBr(slots: slots, blk: blk, ii: ii, brRelocs: brRelocs) } then {
					ii: ii + 2;
				} else {
					lowerInst(mod: mod, slots: slots, nextOff: nextOff, inst: blk:insts:get(index: ii), brRelocs: brRelocs);
					ii++;
				}
			}
		}
		blkScratchRegs: Map();
		curNextBlock: '';

		local Int is totalFrame: (nextOff:get(index: 0, default: 0) + 15) & -16;
		local Int is subAmt: if({ totalFrame > savedBytes }, { totalFrame - savedBytes }, { 0 });
		enc:code:patchI32(offset: framePatchPos, v: subAmt);

		times brRelocs:length() { (Int is pi)
			local SymReloc is br: brRelocs:get(index: pi);
			if { labelPositions:has(key: br:name) } then {
				enc:patchRel32(patchPos: br:patchPos, targetPos: labelPositions:get(key: br:name, default: 0));
			}
		}

		local Int is fnEndOff: enc:pos();
		dbg:addFuncSymbol(name: fn:name, startOff: fnStartOff, size: fnEndOff - fnStartOff);
		if { emitDebug && subIdx >= 0 } then {
			times fn:debugVars:length() { (Int is vi)
				local IrDebugVar is dv: fn:debugVars:get(index: vi);
				local String is bufKey: "{{dv:slot}}__buf";
				local Boolean is hasBuf: slots:has(key: bufKey);
				if { hasBuf || slots:has(key: dv:slot) } then {
					local Int is vDisp: if({ hasBuf }, { slots:get(key: bufKey, default: -8) }, { slots:get(key: dv:slot, default: -8) });
					dbg:addSubprogramVar(
						subIdx: subIdx, name: dv:name, rbpDisp: vDisp,
						irType: dv:irType, line: dv:line, isParam: dv:argIndex > 0
					);
				}
			}
			dbg:endSubprogram(subIdx: subIdx, endOff: fnEndOff);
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

	local Function of Int is emitArcRetainTrampoline(){
		local Int is off: enc:pos();
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is retZero: enc:jeRel32Placeholder();
		enc:leaMem(dst: X64Encoder:R10, base: X64Encoder:RDI, disp: -16);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 8);
		enc:movRI64(dst: X64Encoder:R11, imm: 73083690742142);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		local Int is slowFreed: enc:jeRel32Placeholder();
		emitGlobalLoad(globalName: '__active_threads__', dstReg: X64Encoder:R11);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R11, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is slowMt: enc:jneRel32Placeholder();
		# Single-threaded leaf fast path
		enc:leaMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 4);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 1);
		local Int is retImmortal: enc:jneRel32Placeholder();
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R10);
		enc:aluRI32(dst: X64Encoder:RCX, subOp: 0, imm: 1);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RCX);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 16);
		local Int is retAcyclic: enc:jneRel32Placeholder();
		emitGlobalLoad(globalName: '__arc_prune_state__', dstReg: X64Encoder:R11);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R11, disp: 56);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is slowRescue: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: retImmortal, targetPos: enc:pos());
		enc:patchRel32(patchPos: retAcyclic, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();
		enc:patchRel32(patchPos: retZero, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
		enc:patchRel32(patchPos: slowRescue, targetPos: enc:pos());
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R10);
		enc:aluRI32(dst: X64Encoder:RCX, subOp: 5, imm: 1);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RCX);
		local Int is jpStSlow: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: slowMt, targetPos: enc:pos());
		# Multithreaded leaf fast path (lock xadd)
		enc:leaMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 4);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 1);
		local Int is mtImmortal: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:lockXadd32(base: X64Encoder:R10, reg: X64Encoder:RCX);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 16);
		local Int is mtAcyclic: enc:jneRel32Placeholder();
		emitGlobalLoad(globalName: '__arc_prune_state__', dstReg: X64Encoder:R11);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R11, disp: 56);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is mtRescue: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: mtImmortal, targetPos: enc:pos());
		enc:patchRel32(patchPos: mtAcyclic, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();
		enc:patchRel32(patchPos: mtRescue, targetPos: enc:pos());
		if { fnOffsets:has(key: 'Arc_recordPruneRescue') } then {
			enc:prologue(frameSize: 16);
			enc:storeRbp(disp: -8, src: X64Encoder:RDI);
			enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RDI);
			emitGlobalLoad(globalName: '__arc_prune_state__', dstReg: X64Encoder:RSI);
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			local Int is callRescue: enc:callRel32Placeholder();
			enc:patchRel32(patchPos: callRescue, targetPos: fnOffsets:get(key: 'Arc_recordPruneRescue', default: 0));
			enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
			enc:epilogue();
		} else {
			enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
			enc:ret();
		}
		enc:patchRel32(patchPos: jpStSlow, targetPos: enc:pos());
		enc:patchRel32(patchPos: slowFreed, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jpRet: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jpRet, targetPos: fnOffsets:get(key: 'Arc_retain', default: 0));
		return off;
	}

	local Function of Int is emitArcReleaseTrampoline(){
		local Boolean is hasPrune: fnOffsets:has(key: 'Arc_addPossibleRoot');
		local Int is off: enc:pos();
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is retNull: enc:jeRel32Placeholder();
		enc:leaMem(dst: X64Encoder:R10, base: X64Encoder:RDI, disp: -16);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 8);
		enc:movRI64(dst: X64Encoder:R11, imm: 73083690742142);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		local Int is slowFreed: enc:jeRel32Placeholder();
		emitGlobalLoad(globalName: '__active_threads__', dstReg: X64Encoder:R11);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R11, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is slowMt: enc:jneRel32Placeholder();
		# Single-threaded leaf fast path
		enc:leaMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 4);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 1);
		local Int is retImmortal: enc:jneRel32Placeholder();
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R10);
		enc:aluRI32(dst: X64Encoder:RCX, subOp: 7, imm: 1);
		local Int is slowDestroy: enc:jbeRel32Placeholder();
		enc:aluRI32(dst: X64Encoder:RCX, subOp: 5, imm: 1);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RCX);
		if { hasPrune } then {
			enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
			enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 28);
			local Int is retNoPrune: enc:jneRel32Placeholder();
			enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 8);
			enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
			local Int is retNoDtor: enc:jeRel32Placeholder();
			enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			local Int is jpPr: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: jpPr, targetPos: fnOffsets:get(key: 'Arc_addPossibleRoot', default: 0));
			enc:patchRel32(patchPos: retNoPrune, targetPos: enc:pos());
			enc:patchRel32(patchPos: retNoDtor, targetPos: enc:pos());
		}
		enc:patchRel32(patchPos: retNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: retImmortal, targetPos: enc:pos());
		enc:ret();
		# Multithreaded leaf fast path (lock xadd)
		enc:patchRel32(patchPos: slowMt, targetPos: enc:pos());
		if { fnOffsets:has(key: 'Arc_destroyObj') } then {
			enc:leaMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 4);
			enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
			enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 1);
			local Int is mtImmortal: enc:jneRel32Placeholder();
			enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R10);
			enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
			local Int is mtZero: enc:jeRel32Placeholder();
			enc:movRI64(dst: X64Encoder:RCX, imm: -1);
			enc:lockXadd32(base: X64Encoder:R10, reg: X64Encoder:RCX);
			enc:aluRI32(dst: X64Encoder:RCX, subOp: 7, imm: 1);
			local Int is mtDestroy: enc:jeRel32Placeholder();
			local Int is mtUnderflow: enc:jbRel32Placeholder();
			if { hasPrune } then {
				enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
				enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 28);
				local Int is mtNoPrune: enc:jneRel32Placeholder();
				enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 8);
				enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
				local Int is mtNoDtor: enc:jeRel32Placeholder();
				enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
				enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
				local Int is jpMtPr: enc:jmpRel32Placeholder();
				enc:patchRel32(patchPos: jpMtPr, targetPos: fnOffsets:get(key: 'Arc_addPossibleRoot', default: 0));
				enc:patchRel32(patchPos: mtNoPrune, targetPos: enc:pos());
				enc:patchRel32(patchPos: mtNoDtor, targetPos: enc:pos());
			}
			enc:patchRel32(patchPos: mtUnderflow, targetPos: enc:pos());
			enc:patchRel32(patchPos: mtImmortal, targetPos: enc:pos());
			enc:ret();
			enc:patchRel32(patchPos: mtDestroy, targetPos: enc:pos());
			enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			local Int is jpDtor: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: jpDtor, targetPos: fnOffsets:get(key: 'Arc_destroyObj', default: 0));
			enc:patchRel32(patchPos: mtZero, targetPos: enc:pos());
		}
		enc:patchRel32(patchPos: slowFreed, targetPos: enc:pos());
		enc:patchRel32(patchPos: slowDestroy, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jpRel: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jpRel, targetPos: fnOffsets:get(key: 'Arc_release', default: 0));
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
			local Int is retOff: emitArcRetainTrampoline();
			fnOffsets:set(key: 'spec_rt_retain', value: retOff);
			fnOffsets:set(key: 'spec_arc_retain', value: retOff);
			fnOffsets:set(key: '__spec_mem_retain_addr', value: retOff);
			local Int is relOff: emitArcReleaseTrampoline();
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
		isDynamicOutput: false;
		elf: Elf64Writer();
		dbg: Elf64DebugEmitter();
		regAlloc: X64RegAlloc();
		emitDebug: false;
		fnConstInts: Map();
		fnConstFloatBits: Map();
		fnConstStrings: Map();
		fnGlobalAddrs: Map();
		fnRegAliases: Map();
		blkScratchRegs: Map();
		fnAllocaBufs: Map();
		fnFieldBases: Map();
		fnFieldDisps: Map();
		curNextBlock: '';
		enc: X64Encoder();
		rt: LinuxRuntimeStubs();
		regs: LinuxRegistryEmitter();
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
		acyclicStructs: Map();
		structSizes: Map();
		seenUnsupported: Map();
		unsupportedList: '';
		seenUnresolvedGlobals: Map();
		unresolvedGlobals: '';
	}

	local Function of Boolean is isLibmSymbol(String is name){
		return match(on: name, when: [
			['sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2']: { true },
			['exp', 'exp2', 'expm1', 'log', 'log2', 'log10', 'log1p']: { true },
			['pow', 'cbrt', 'fma', 'hypot', 'trunc', 'ldexp', 'frexp', 'modf']: { true },
			['sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh']: { true },
			else: { false }
		]);
	}

	local Function of Boolean is isNativeBuiltinSymbol(String is name){
		if { name:startsWith(prefix: 'spec_') || name:startsWith(prefix: '__spec_') || name:startsWith(prefix: '_spec_') } then {
			return true;
		}
		return match(on: name, when: [
			['malloc', 'free', 'realloc', 'memcpy', 'memmove', 'memset']: { true },
			['strlen', 'strcmp', 'strncmp', 'strstr', 'exit', 'abort']: { true },
			['clock_gettime', 'nanosleep', 'gmtime_r', 'localtime_r']: { true },
			['fabs', 'sqrt', 'fmin', 'fmax', 'floor', 'ceil', 'round', 'fmod']: { true },
			else: { false }
		]);
	}

	local Function is recordExtImport(
		String is sym,
		Boolean is libm,
		Map of Boolean is seenExt,
		Array of String is extSyms,
		Array of Boolean is dynFlags
	){
		dynFlags:set(index: 0, item: true);
		if { libm } then { dynFlags:set(index: 1, item: true); }
		if { !seenExt:has(key: sym) } then {
			seenExt:set(key: sym, value: true);
			extSyms:add(item: sym);
		}
	}

	local Function is collectDynamicNeeds(
		IrModule is mod,
		Array of IrFunction is reachable,
		Array of String is extSyms,
		Array of Boolean is dynFlags
	){
		local Map of Boolean is extDecls: Map();
		local Map of Boolean is definedFns: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { fn:isExternal } then {
				extDecls:set(key: fn:name, value: true);
			} else {
				definedFns:set(key: fn:name, value: true);
			}
		}
		local Map of Boolean is seenExt: Map();
		times reachable:length() { (Int is fi)
			local IrFunction is fn: reachable:get(index: fi);
			local Boolean is checkDynLib: !fn:name:startsWith(prefix: 'LinuxThreadAbi_') && !fn:name:startsWith(prefix: 'DynLib_');
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					local String is rawCallee: match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function of String(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
							return callee;
						},
						IrInst:IrCallVariadic: local Function of String(
							String is _d, Boolean is _h, IrType is _r, String is callee,
							[IrType] is _ft, [IrType] is _at, [String] is _args
						){
							return callee;
						},
						else: { '' }
					];
					if { rawCallee != '' } then {
						local String is b: stripAt(sym: rawCallee);
						local Boolean is isDlCall: b == 'spec_rt_dynlib_open' || b == 'spec_rt_dynlib_sym' || b == 'spec_rt_dynlib_close'
							|| b == 'DynLib_open' || b == 'DynLib_sym' || b == 'DynLib_close';
						if { checkDynLib && isDlCall } then {
							dynFlags:set(index: 0, item: true);
						} else if { b == 'spec_math_log' } then {
							recordExtImport(sym: 'log', libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
						} else if { b == 'spec_math_log2' } then {
							recordExtImport(sym: 'log2', libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
						} else if { b == 'spec_math_log10' } then {
							recordExtImport(sym: 'log10', libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
						} else if { isLibmSymbol(name: b) } then {
							recordExtImport(sym: b, libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
						} else if { extDecls:has(key: b) && !definedFns:has(key: b) && !isNativeBuiltinSymbol(name: b) } then {
							recordExtImport(sym: b, libm: false, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
						}
					}
				}
			}
		}
	}

	local Function is emitExternalGotTrampolines(Array of String is extSyms){
		times extSyms:length() { (Int is ei)
			local String is sym: extSyms:get(index: ei, default: '');
			if { sym != '' && !fnOffsets:has(key: sym) && elf:gotSymOffsets:has(key: sym) } then {
				fnOffsets:set(key: sym, value: enc:pos());
				emitAddrReloc(dstReg: X64Encoder:R10, kind: AddrReloc:DATA, off: elf:gotSymOffsets:get(key: sym, default: 0));
				enc:loadMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 0);
				enc:jmpR(reg: X64Encoder:R11);
			}
		}
	}

	local Function of Map of Boolean is collectUsedRuntimeSyms(Array of IrFunction is reachable){
		local Map of Boolean is used: Map();
		times reachable:length() { (Int is fi)
			local IrFunction is fn: reachable:get(index: fi);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
							used:set(key: stripAt(sym: callee), value: true);
						},
						IrInst:IrCallVariadic: local Function(
							String is _d, Boolean is _h, IrType is _r, String is callee,
							[IrType] is _ft, [IrType] is _at, [String] is _args
						){
							used:set(key: stripAt(sym: callee), value: true);
						},
						IrInst:GlobalAddr: local Function(String is _d, String is globalName){
							used:set(key: stripAt(sym: globalName), value: true);
						},
						IrInst:BinOp: local Function(String is _d, String is op, String is _l, String is _r, IrType is ty){
							if { op == '%' && isFloatType(ty: ty) } then {
								used:set(key: 'fmod', value: true);
							}
						},
						else: {}
					]
				}
			}
		}
		return used;
	}

	local Function is attachSymbolAndDebugSections(Int is textVaddr, Int is textLen, String is inputPath){
		if { !emitDebug } then { return; }
		dbg:addFuncSymbol(name: '_start', startOff: rt:startOffset, size: 16);
		if { rt:runtimeOffsets:has(key: 'spec_panic') } then {
			dbg:addFuncSymbol(name: 'spec_panic', startOff: rt:runtimeOffsets:get(key: 'spec_panic', default: 0), size: 32);
		}
		if { rt:runtimeOffsets:has(key: '__spec_mem_panic') } then {
			dbg:addFuncSymbol(name: '__spec_mem_panic', startOff: rt:runtimeOffsets:get(key: '__spec_mem_panic', default: 0), size: 32);
		}

		local ByteBuf is symtabBuf: ();
		local ByteBuf is strtabBuf: ();
		dbg:buildSymtab(textVaddr: textVaddr, textSectionIdx: 1, symtabOut: symtabBuf, strtabOut: strtabBuf);
		# Section [4] = .symtab (sh_link = 5 -> .strtab, sh_info = 1 -> first global), Section [5] = .strtab
		elf:addExtraSection(name: '.symtab', shType: 2, shLink: 5, shInfo: 1, shAlign: 8, shEntSize: 24, payload: symtabBuf);
		elf:addExtraSection(name: '.strtab', shType: 3, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: strtabBuf);
		if { emitDebug } then {
			local ByteBuf is dbgAbbrev: ();
			local ByteBuf is dbgInfo: ();
			local ByteBuf is dbgStr: ();
			dbg:buildDebugInfo(
				textVaddr: textVaddr, textLen: textLen,
				compDir: '.', mainFile: inputPath,
				abbrevOut: dbgAbbrev, infoOut: dbgInfo, strOut: dbgStr
			);
			local ByteBuf is dbgLine: dbg:buildDebugLine(textVaddr: textVaddr, textLen: textLen);
			elf:addExtraSection(name: '.debug_abbrev', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: dbgAbbrev);
			elf:addExtraSection(name: '.debug_info', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: dbgInfo);
			elf:addExtraSection(name: '.debug_line', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: dbgLine);
			elf:addExtraSection(name: '.debug_str', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: dbgStr);
		}
	}

	## Lowers [mod] into a runnable Linux x86-64 ELF64 executable buffer (static by default, dynamic when using `DynLib`, `libm`, or C externs).
	## When [debugMode] is true, emits DWARF v4 `.debug_abbrev`, `.debug_info`, `.debug_line`, and `.debug_str` in addition to `.symtab`/`.strtab`.
	## Returns an empty [ByteBuf] with [errorMessage] set on failure.
	Function of ByteBuf is buildExecutable(IrModule is mod, X64Features is features: (), Boolean is debugMode: false, String is inputPath: ''){
		resetState();
		emitDebug: debugMode;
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
		local Array of String is extSyms: Array();
		local Array of Boolean is dynFlags: Array([false, false]);
		collectDynamicNeeds(mod: mod, reachable: reachable, extSyms: extSyms, dynFlags: dynFlags);
		prepareDataSections(
			mod: mod,
			needsDynamic: dynFlags:get(index: 0, default: false),
			needsLibm: dynFlags:get(index: 1, default: false),
			extSyms: extSyms
		);
		local Map of Boolean is usedRtSyms: collectUsedRuntimeSyms(reachable: reachable);
		rt:emitAll(
			enc: enc, dataOffs: globalDataOffsets, rodataOffs: stringCstrOffsets,
			features: features, gotOffsets: elf:gotSymOffsets, isDynamic: elf:isDynamic, usedSyms: usedRtSyms
		);
		times reachable:length() { (Int is ri)
			knownFnNames:set(key: reachable:get(index: ri):name, value: true);
		}
		collectFieldPtrStructSizes(fns: reachable);
		local AcyclicStructAnalysis is acyc: ();
		acyclicStructs: acyc:compute(structs: mod:structs);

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
		emitExternalGotTrampolines(extSyms: extSyms);

		local Int is textLen: enc:pos();
		local Int is textVaddr: Elf64Writer:BASE_VADDR + elf:codeOffset();
		local Int is rodataVaddr: Elf64Writer:BASE_VADDR + elf:rodataOffset(textLen: textLen);
		local Int is dataVaddr: Elf64Writer:BASE_VADDR + elf:dataOffset(textLen: textLen);

		elf:patchDynamicTables(rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
		patchStaticStrings(rodataVaddr: rodataVaddr);
		patchRttiPairs(mod: mod, rodataVaddr: rodataVaddr);
		patchStructTables(mod: mod, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
		regs:patchAll(
			mod: mod, elf: elf, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr,
			resolveSym: local Function of Int(String is sym){
				return resolveSymVaddr(sym: sym, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
			}
		);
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
				enc:code:patchI32(offset: r:patchPos, v: (textVaddr + fOff) - (textVaddr + r:patchPos + 4));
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
			enc:code:patchI32(offset: r:patchPos, v: (base + r:offset) - (textVaddr + r:patchPos + 4));
		}

		isDynamicOutput: elf:isDynamic;
		attachSymbolAndDebugSections(textVaddr: textVaddr, textLen: textLen, inputPath: inputPath);
		return elf:buildExecutable(textBuf: enc:code, entryCodeOffset: rt:startOffset);
	}
}
