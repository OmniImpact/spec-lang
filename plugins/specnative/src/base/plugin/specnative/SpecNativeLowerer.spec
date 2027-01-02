#! Package base:plugin:specnative
#! Stack-slot lowering pass converting a Spec IR [IrModule] into a runnable
#! static Linux x86-64 ELF64 executable via [X64Encoder], [LinuxRuntimeStubs],
#! and [Elf64Writer].

Class is SpecNativeLowerer{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrDebugVar, IrFunction, IrInst, IrModule, IrParam, IrType]],
		['base', 'plugin', 'specnative', [AddrReloc, ByteBuf, Elf64DebugEmitter, Elf64Writer, LinuxRuntimeStubs, LinuxTrampolineEmitter, LoweredChunk, NativeBlockLayoutPass, NativeChunkCodec, NativeDataLayout, NativeFnPlan, NativeLeafFramePass, NativeLoopAndColdPass, NativePipeline, StaticStringSlot, SymDataReloc, SymReloc, X64Encoder, X64Features, X64RegAlloc]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as File(), as Mem()]],
		['base', 'sys', 'thread', [Task, ThreadScope]]
	];

	String is errorMessage: '';
	Boolean is isDynamicOutput: false;
	Array of String is savedChunkPaths: Array();
	Array of String is savedChunkBlobs: Array();

	local Elf64Writer is elf: ();
	local Elf64DebugEmitter is dbg: ();
	local NativePipeline is pipeline: ();
	local NativeLoopAndColdPass is loopColdPass: ();
	local NativeFnPlan is curPlan: ();
	local X64RegAlloc is regAlloc: ();
	local NativeDataLayout is layout: ();
	local LinuxTrampolineEmitter is tramps: ();
	local Boolean is emitDebug: false;
	local Int is optLevel: 1;
	local Map of Int is fnConstInts: Map();
	local Map of Int is fnConstFloatBits: Map();
	local Map of Int is fnConstStrings: Map();
	local Map of String is fnGlobalAddrs: Map();
	local Map of Int is fnRegAliases: Map();
	local Map of Int is fnXmmAliases: Map();
	local Map of Int is blkScratchRegs: Map();
	local Map of Int is blkXmmScratchRegs: Map();
	local Map of Int is fnAllocaBufs: Map();
	local Boolean is fnHasEscapingStack: false;
	local Map of String is fnFieldBases: Map();
	local Map of Int is fnFieldDisps: Map();
	local String is curNextBlock: '';
	local X64Encoder is enc: ();
	local LinuxRuntimeStubs is rt: ();
	local Map of Int is fnOffsets: Map();
	local Array of SymReloc is callRelocs: Array();
	local Array of AddrReloc is dataRelocs: Array();
	local Array of SymDataReloc is symDataRelocs: Array();
	local Array of String is chunkStringPool: Array();
	local Map of Int is chunkStringIdx: Map();
	local IrModule is curMod: ();
	local Array of SymReloc is fnAddrRelocs: Array();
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

	local Function of Boolean is disableOpts(){
		return emitDebug || optLevel == 0;
	}

	local Function of Int is spilledSlotDisp(Map of Int is slots, String is val){
		if { disableOpts() || val == '' || !slots:has(key: val) } then { return 0; }
		if { regOf(val: val) >= 0 || fnConstInts:has(key: val) || fnConstStrings:has(key: val) } then { return 0; }
		if { fnGlobalAddrs:has(key: val) || fnAllocaBufs:has(key: val) || fnFieldBases:has(key: val) } then { return 0; }
		return slots:get(key: val, default: 0);
	}

	local Function of Int is binOpRegMemOpcode(String is op){
		if { op == '+' } then { return 0x03; }
		if { op == '-' } then { return 0x2B; }
		if { op == '&' } then { return 0x23; }
		if { op == '|' } then { return 0x0B; }
		if { op == '^' } then { return 0x33; }
		return 0;
	}

	local Function is emitAddrReloc(Int is dstReg, Int is kind, Int is off){
		dataRelocs:add(item: AddrReloc(patchPos: enc:leaRipRel32Placeholder(dst: dstReg), kind: kind, offset: off));
	}

	local Function is emitFnAddrLoad(String is fnName, Int is dstReg){
		fnAddrRelocs:add(item: SymReloc(patchPos: enc:leaRipRel32Placeholder(dst: dstReg), name: fnName));
	}

	local Function of Int is resolveSymVaddr(String is sym, Int is rodataVaddr, Int is dataVaddr){
		if { sym == '' || sym == 'null' } then { return 0; }
		if { layout:rodataSymOffsets:has(key: sym) } then {
			return rodataVaddr + layout:rodataSymOffsets:get(key: sym, default: 0);
		}
		if { layout:globalDataOffsets:has(key: sym) } then {
			return dataVaddr + layout:globalDataOffsets:get(key: sym, default: 0);
		}
		local Int is codeOff: resolveCodeOffset(sym: sym);
		if { codeOff >= 0 } then {
			return Elf64Writer:BASE_VADDR + elf:codeOffset() + codeOff;
		}
		return 0;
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

	local Function of Int is internChunkString(String is text){
		if { chunkStringIdx:has(key: text) } then {
			return chunkStringIdx:get(key: text, default: 0);
		}
		local Int is idx: chunkStringPool:length();
		chunkStringPool:add(item: text);
		chunkStringIdx:set(key: text, value: idx);
		return idx;
	}

	local Function is emitConstStrHdrLoad(Int is strId, Int is dstReg){
		local String is lit: curMod:stringLiterals:get(index: strId, default: '');
		local Int is idx: internChunkString(text: lit);
		symDataRelocs:add(item: SymDataReloc(
			patchPos: enc:leaRipRel32Placeholder(dst: dstReg),
			kind: SymDataReloc:STR_HDR,
			bits: idx
		));
	}

	local Function is emitGlobalLoad(String is globalName, Int is dstReg){
		local String is bare: stripAt(sym: globalName);
		if { bare:startsWith(prefix: '.str.') } then {
			local String is idTxt: bare:substring(start: 5, end: bare:length());
			local Int is sid: parseIntOrZero(s: idTxt);
			if { sid >= 0 && sid < curMod:stringLiterals:length() } then {
				local Int is idx: internChunkString(text: curMod:stringLiterals:get(index: sid, default: ''));
				symDataRelocs:add(item: SymDataReloc(
					patchPos: enc:leaRipRel32Placeholder(dst: dstReg),
					kind: SymDataReloc:STR_CSTR,
					bits: idx
				));
				return;
			}
		}
		local String is normName: if({ globalName:startsWith(prefix: '@') }, { globalName }, { "@{{globalName}}" });
		local Boolean is isDataSym: layout:rodataSymOffsets:has(key: normName)
			|| layout:globalDataOffsets:has(key: globalName)
			|| layout:globalDataOffsets:has(key: normName)
			|| layout:globalDataOffsets:has(key: bare);
		if { isDataSym } then {
			symDataRelocs:add(item: SymDataReloc(
				patchPos: enc:leaRipRel32Placeholder(dst: dstReg),
				kind: SymDataReloc:SYM,
				name: globalName
			));
			return;
		}
		if { layout:knownFnNames:has(key: bare) || rt:runtimeOffsets:has(key: bare) } then {
			emitFnAddrLoad(fnName: bare, dstReg: dstReg);
			return;
		}
		recordUnresolvedGlobal(name: globalName);
		enc:xorRR(dst: dstReg, src: dstReg);
	}

	local Function of Int is regOf(String is val){
		if { curPlan:paramRegs:has(key: val) } then {
			return curPlan:paramRegs:get(key: val, default: -1);
		}
		if { curPlan:ssaRegs:has(key: val) } then {
			return curPlan:ssaRegs:get(key: val, default: -1);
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
		return curPlan:ssaRegs:has(key: dst) || blkScratchRegs:has(key: dst);
	}

	local Function of Int is targetRegFor(String is dst){
		if { curPlan:ssaRegs:has(key: dst) } then {
			return curPlan:ssaRegs:get(key: dst, default: X64Encoder:RAX);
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
		local Int is liveXmm: xmmOf(val: val);
		if { liveXmm >= 0 } then {
			enc:movqRXmm(gp: dstReg, xmm: liveXmm);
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
			emitConstStrHdrLoad(strId: fnConstStrings:get(key: val, default: 0), dstReg: dstReg);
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
		return NativeDataLayout:parseFloatExact(text: text);
	}

	local Function of Boolean is isXmmAlloca(String is slot){
		return curPlan:scalarAllocas:has(key: slot) && curPlan:xmmRegs:has(key: slot);
	}

	local Function of Int is targetXmmFor(String is dst){
		if { curPlan:xmmRegs:has(key: dst) && !curPlan:scalarAllocas:has(key: dst) } then {
			return curPlan:xmmRegs:get(key: dst, default: -1);
		}
		if { blkXmmScratchRegs:has(key: dst) } then {
			return blkXmmScratchRegs:get(key: dst, default: -1);
		}
		return -1;
	}

	local Function of Int is xmmOf(String is val){
		if { curPlan:xmmRegs:has(key: val) && !curPlan:scalarAllocas:has(key: val) } then {
			return curPlan:xmmRegs:get(key: val, default: -1);
		}
		if { blkXmmScratchRegs:has(key: val) } then {
			return blkXmmScratchRegs:get(key: val, default: -1);
		}
		if { fnXmmAliases:has(key: val) } then {
			return fnXmmAliases:get(key: val, default: -1);
		}
		return -1;
	}

	local Function is emitStoreF64Result(Map of Int is slots, Array of Int is nextOff, String is dst, Int is srcXmm){
		local Int is tx: targetXmmFor(dst: dst);
		if { tx >= 0 } then {
			enc:movsdRR(dstXmm: tx, srcXmm: srcXmm);
			return;
		}
		if { hasRegTarget(dst: dst) } then {
			enc:movqRXmm(gp: targetRegFor(dst: dst), xmm: srcXmm);
			return;
		}
		local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
		enc:movsdStoreRbp(disp: d, xmm: srcXmm);
	}

	local Function of Int is resolveXmmOrLoad(Map of Int is slots, String is val, IrType is ty, Int is scratchXmm){
		if { ty == IrType:F64 } then {
			local Int is xr: xmmOf(val: val);
			if { xr >= 0 } then { return xr; }
		}
		emitLoadFloatVal(slots: slots, val: val, ty: ty, dstXmm: scratchXmm);
		return scratchXmm;
	}

	local Function is emitLoadF64Bits(Int is bits, Int is dstXmm){
		if { bits == 0 } then {
			enc:xorpdRR(dstXmm: dstXmm, srcXmm: dstXmm);
			return;
		}
		symDataRelocs:add(item: SymDataReloc(
			patchPos: enc:movsdRipRel32Placeholder(xmm: dstXmm),
			kind: SymDataReloc:F64_CONST,
			bits: bits
		));
	}

	local Function is emitLoadFloatVal(Map of Int is slots, String is val, IrType is ty, Int is dstXmm){
		local Int is xr: xmmOf(val: val);
		if { xr >= 0 } then {
			enc:movsdRR(dstXmm: dstXmm, srcXmm: xr);
			if { ty == IrType:F32 } then {
				enc:cvtsd2ss(dstXmm: dstXmm, srcXmm: dstXmm);
			}
			return;
		}
		local Int is gr: regOf(val: val);
		if { gr >= 0 } then {
			enc:movqXmmR(xmm: dstXmm, gp: gr);
			if { ty == IrType:F32 } then {
				enc:cvtsd2ss(dstXmm: dstXmm, srcXmm: dstXmm);
			}
			return;
		}
		if { fnConstFloatBits:has(key: val) } then {
			emitLoadF64Bits(bits: fnConstFloatBits:get(key: val, default: 0), dstXmm: dstXmm);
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
		emitLoadF64Bits(bits: bits, dstXmm: dstXmm);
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
			if { retType == IrType:F64 } then {
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: X64Encoder:XMM0);
			} else if { isFloatType(ty: retType) } then {
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				enc:movsdStoreRbp(disp: d, xmm: X64Encoder:XMM0);
			} else {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
		}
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
					enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
				} else {
					enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RAX);
					emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: X64Encoder:XMM0);
				}
			}
			return;
		}
		if { fromF && toF } then {
			emitLoadFloatVal(slots: slots, val: val, ty: fromType, dstXmm: X64Encoder:XMM0);
			if { fromType == IrType:F32 && toType == IrType:F64 } then {
				enc:cvtss2sd(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: X64Encoder:XMM0);
			} else if { fromType == IrType:F64 && toType == IrType:F32 } then {
				enc:cvtsd2ss(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
			} else {
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: X64Encoder:XMM0);
			}
			return;
		}
		if { !fromF && toF } then {
			local Int is fromBits: intBitWidth(ty: fromType);
			local Int is srcReg: X64Encoder:RAX;
			if { fromBits == 0 || fromBits == 64 } then {
				srcReg: resolveRegOrLoad(slots: slots, val: val, scratchReg: X64Encoder:RAX);
			} else {
				emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RAX);
				if { fromBits == 1 || isUnsigned } then {
					emitMaskBits(bits: fromBits);
				} else {
					emitSignExtendBits(bits: fromBits);
				}
			}
			if { toType == IrType:F32 } then {
				enc:cvtsi2ss(dstXmm: X64Encoder:XMM0, srcGp: srcReg);
				enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
				enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
			} else {
				local Int is tx: targetXmmFor(dst: dst);
				local Int is dstXmm: if({ tx >= 0 }, { tx }, { X64Encoder:XMM0 });
				enc:cvtsi2sd(dstXmm: dstXmm, srcGp: srcReg);
				if { tx < 0 } then {
					enc:movsdStoreRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), xmm: X64Encoder:XMM0);
				}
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

	local Function of Int is sseBinOpCode(String is op){
		if { op == '+' } then { return 0x58; }
		if { op == '-' } then { return 0x5C; }
		if { op == '*' } then { return 0x59; }
		if { op == '/' } then { return 0x5E; }
		return 0;
	}

	local Function of Boolean is isSpilledFloatSlot(Map of Int is slots, String is val){
		return xmmOf(val: val) < 0 && regOf(val: val) < 0
			&& !fnConstFloatBits:has(key: val) && !fnConstInts:has(key: val)
			&& slots:has(key: val);
	}

	local Function is computeFloatBinOpToXmm(
		Map of Int is slots,
		String is op,
		String is lhs,
		String is rhs,
		IrType is ty,
		Int is dstXmm
	){
		local Int is pfx: if({ ty == IrType:F32 }, { 0xF3 }, { 0xF2 });
		if { op == '%' } then {
			emitLoadFloatVal(slots: slots, val: lhs, ty: ty, dstXmm: X64Encoder:XMM0);
			emitLoadFloatVal(slots: slots, val: rhs, ty: ty, dstXmm: X64Encoder:XMM1);
			if { ty == IrType:F32 } then {
				enc:cvtss2sd(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:cvtss2sd(dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM1);
			}
			callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'fmod'));
			if { ty == IrType:F32 } then {
				enc:cvtsd2ss(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
			}
			enc:movsdRR(dstXmm: dstXmm, srcXmm: X64Encoder:XMM0);
			return;
		}
		local Int is opCode: sseBinOpCode(op: op);
		if { opCode == 0 } then {
			recordUnsupported(label: "FloatBinOp:{{op}}");
			return;
		}
		if { !disableOpts() && isSpilledFloatSlot(slots: slots, val: rhs) } then {
			emitLoadFloatVal(slots: slots, val: lhs, ty: ty, dstXmm: dstXmm);
			enc:sseScalarOpMem(prefix: pfx, op: opCode, dstXmm: dstXmm, base: X64Encoder:RBP, disp: slots:get(key: rhs, default: -8));
			return;
		}
		local Int is rXmm: resolveXmmOrLoad(slots: slots, val: rhs, ty: ty, scratchXmm: X64Encoder:XMM1);
		if { rXmm == dstXmm } then {
			enc:movsdRR(dstXmm: X64Encoder:XMM1, srcXmm: rXmm);
			rXmm: X64Encoder:XMM1;
		}
		emitLoadFloatVal(slots: slots, val: lhs, ty: ty, dstXmm: dstXmm);
		enc:sseScalarOp(prefix: pfx, op: opCode, dstXmm: dstXmm, srcXmm: rXmm);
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
		local Int is tx: if({ ty == IrType:F64 }, { targetXmmFor(dst: dst) }, { -1 });
		if { tx >= 0 } then {
			computeFloatBinOpToXmm(slots: slots, op: op, lhs: lhs, rhs: rhs, ty: ty, dstXmm: tx);
			return;
		}
		if { ty == IrType:F64 && hasRegTarget(dst: dst) } then {
			computeFloatBinOpToXmm(slots: slots, op: op, lhs: lhs, rhs: rhs, ty: ty, dstXmm: X64Encoder:XMM0);
			enc:movqRXmm(gp: targetRegFor(dst: dst), xmm: X64Encoder:XMM0);
			return;
		}
		local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
		computeFloatBinOpToXmm(slots: slots, op: op, lhs: lhs, rhs: rhs, ty: ty, dstXmm: X64Encoder:XMM0);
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
		local Boolean is swap: op == '<' || op == 'olt' || op == '<=' || op == 'ole';
		local String is aVal: if({ swap }, { rhs }, { lhs });
		local String is bVal: if({ swap }, { lhs }, { rhs });
		local Int is aX: resolveXmmOrLoad(slots: slots, val: aVal, ty: ty, scratchXmm: X64Encoder:XMM0);
		if { !disableOpts() && isSpilledFloatSlot(slots: slots, val: bVal) } then {
			local Int is cmpPfx: if({ ty == IrType:F32 }, { 0 }, { 0x66 });
			enc:sseScalarOpMem(prefix: cmpPfx, op: 0x2E, dstXmm: aX, base: X64Encoder:RBP, disp: slots:get(key: bVal, default: -8));
		} else {
			local Int is bX: resolveXmmOrLoad(slots: slots, val: bVal, ty: ty, scratchXmm: X64Encoder:XMM1);
			if { ty == IrType:F32 } then {
				enc:ucomiss(lhsXmm: aX, rhsXmm: bX);
			} else {
				enc:ucomisd(lhsXmm: aX, rhsXmm: bX);
			}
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
		local Int is sz: layout:structSize(mod: mod, structName: structName);
		enc:movRI64(dst: X64Encoder:RDI, imm: sz);
		local String is bareDfn: stripAt(sym: destroyFn);
		if { bareDfn != '' && bareDfn != 'null' && layout:knownFnNames:has(key: bareDfn) } then {
			emitFnAddrLoad(fnName: bareDfn, dstReg: X64Encoder:RSI);
		} else {
			enc:xorRR(dst: X64Encoder:RSI, src: X64Encoder:RSI);
		}
		local String is allocSym: if({ layout:acyclicStructs:get(key: structName, default: false) }, { 'spec_rt_alloc_acyclic' }, { 'spec_alloc_obj' });
		callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: allocSym));
		emitInitObjHeader(structName: structName, objReg: X64Encoder:RAX);
		emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
	}

	local Function is lowerInitStackObj(IrModule is mod, Map of Int is slots, Array of Int is nextOff, String is dst, String is structName){
		local Int is sz: layout:structSize(mod: mod, structName: structName);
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
			emitLoadFloatVal(slots: slots, val: operand, ty: ty, dstXmm: X64Encoder:XMM0);
			enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
			local Int is signBit: if({ ty == IrType:F32 }, { 1 << 31 }, { 1 << 63 });
			enc:movRI64(dst: X64Encoder:RCX, imm: signBit);
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
			if { ty == IrType:F64 } then {
				enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RAX);
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: X64Encoder:XMM0);
			} else {
				local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8);
				enc:storeRbp(disp: d, src: X64Encoder:RAX);
			}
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

	local Function is emitTlsLoadSlot(Int is dstReg, Int is slotByteOff){
		local Int is tlsBase: if({ elf:isDynamic }, { -256 }, { 0 });
		enc:fsLoadMem(dst: dstReg, disp: tlsBase + slotByteOff);
		symDataRelocs:add(item: SymDataReloc(patchPos: enc:pos() - 4, kind: SymDataReloc:TLS_SLOT, bits: slotByteOff));
	}

	local Function is emitTlsStoreSlot(Int is slotByteOff, Int is srcReg){
		local Int is tlsBase: if({ elf:isDynamic }, { -256 }, { 0 });
		enc:fsStoreMem(disp: tlsBase + slotByteOff, src: srcReg);
		symDataRelocs:add(item: SymDataReloc(patchPos: enc:pos() - 4, kind: SymDataReloc:TLS_SLOT, bits: slotByteOff));
	}

	local Function of Boolean is tryInlineStaticTlsIntrinsic(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		String is bareCallee,
		[String] is args
	){
		local Int is argc: args:length();
		if { argc == 0 && bareCallee == 'spec_pool_frame' } then {
			emitTlsLoadSlot(dstReg: X64Encoder:RAX, slotByteOff: 32);
			if { hasDst && dst != '' } then {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return true;
		}
		if { argc == 1 && bareCallee == 'spec_pool_release_to' } then {
			local Int is markReg: resolveRegOrLoad(slots: slots, val: args:get(index: 0, default: '0'), scratchReg: X64Encoder:RDI);
			emitTlsLoadSlot(dstReg: X64Encoder:RAX, slotByteOff: 32);
			enc:cmpRR(lhs: X64Encoder:RAX, rhs: markReg);
			local Int is skipRel: enc:jleRel32Placeholder();
			enc:movRR(dst: X64Encoder:RDI, src: markReg);
			callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_pool_release_to'));
			enc:patchRel32(patchPos: skipRel, targetPos: enc:pos());
			return true;
		}
		if { argc == 2 && bareCallee == 'spec_pool_release_to_transfer' } then {
			local Int is markReg: resolveRegOrLoad(slots: slots, val: args:get(index: 0, default: '0'), scratchReg: X64Encoder:RDI);
			emitTlsLoadSlot(dstReg: X64Encoder:RAX, slotByteOff: 32);
			enc:cmpRR(lhs: X64Encoder:RAX, rhs: markReg);
			local Int is skipTr: enc:jleRel32Placeholder();
			enc:movRR(dst: X64Encoder:RDI, src: markReg);
			emitLoadVal(slots: slots, val: args:get(index: 1, default: '0'), dstReg: X64Encoder:RSI);
			callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'spec_pool_release_to_transfer'));
			enc:patchRel32(patchPos: skipTr, targetPos: enc:pos());
			return true;
		}
		if { argc == 2 && bareCallee == 'Pool_pushErrorHandler' } then {
			emitLoadVal(slots: slots, val: args:get(index: 1, default: '0'), dstReg: X64Encoder:RSI);
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
			enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
			local Int is doneNull: enc:jeRel32Placeholder();
			emitTlsLoadSlot(dstReg: X64Encoder:RCX, slotByteOff: 56);
			enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
			local Int is slowEmpty: enc:jleRel32Placeholder();
			emitTlsLoadSlot(dstReg: X64Encoder:RDX, slotByteOff: 48);
			enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
			local Int is slowNoStk: enc:jeRel32Placeholder();
			enc:aluRI32(dst: X64Encoder:RCX, subOp: 5, imm: 1);
			enc:loadMemSib(dst: X64Encoder:R10, base: X64Encoder:RDX, index: X64Encoder:RCX, scaleBits: 3, disp: 0);
			enc:cmpRR(lhs: X64Encoder:R10, rhs: X64Encoder:RSI);
			local Int is doneTop: enc:jeRel32Placeholder();
			enc:patchRel32(patchPos: slowEmpty, targetPos: enc:pos());
			enc:patchRel32(patchPos: slowNoStk, targetPos: enc:pos());
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			callRelocs:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: 'Pool_pushErrorHandler'));
			enc:patchRel32(patchPos: doneNull, targetPos: enc:pos());
			enc:patchRel32(patchPos: doneTop, targetPos: enc:pos());
			if { hasDst && dst != '' } then {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return true;
		}
		if { argc == 1 && bareCallee == '__spec_mem_tls_get_i64' } then {
			local String is slotArg: args:get(index: 0, default: '0');
			if { fnConstInts:has(key: slotArg) } then {
				emitTlsLoadSlot(dstReg: X64Encoder:RAX, slotByteOff: (fnConstInts:get(key: slotArg, default: 0) & 31) * 8);
				if { hasDst && dst != '' } then {
					emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
				}
				return true;
			}
		}
		if { argc == 2 && bareCallee == '__spec_mem_tls_set_i64' } then {
			local String is slotArg: args:get(index: 0, default: '0');
			if { fnConstInts:has(key: slotArg) } then {
				local Int is valReg: resolveRegOrLoad(slots: slots, val: args:get(index: 1, default: '0'), scratchReg: X64Encoder:RAX);
				emitTlsStoreSlot(slotByteOff: (fnConstInts:get(key: slotArg, default: 0) & 31) * 8, srcReg: valReg);
				return true;
			}
		}
		return false;
	}

	local Function of Boolean is tryInlineByteLoad(Map of Int is slots, Array of Int is nextOff, String is dst, Boolean is hasDst, [String] is args){
		local String is ptrArg: args:get(index: 0, default: '0');
		local String is offArg: args:get(index: 1, default: '0');
		local Int is dstReg: if({ hasDst && dst != '' }, { targetRegFor(dst: dst) }, { X64Encoder:RAX });
		if { fnConstInts:has(key: offArg) } then {
			local Int is imm: fnConstInts:get(key: offArg, default: 0);
			if { imm >= -2147483648 && imm <= 2147483647 } then {
				local Int is baseReg: resolveRegOrLoad(slots: slots, val: ptrArg, scratchReg: X64Encoder:R10);
				enc:loadU8Disp(dst: dstReg, base: baseReg, disp: imm);
				if { hasDst && dst != '' && !hasRegTarget(dst: dst) } then {
					emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
				}
				return true;
			}
		}
		local Int is baseReg: resolveRegOrLoad(slots: slots, val: ptrArg, scratchReg: X64Encoder:R10);
		local Int is offReg: resolveRegOrLoad(slots: slots, val: offArg, scratchReg: X64Encoder:RCX);
		if { baseReg != X64Encoder:RSP && offReg != X64Encoder:RSP } then {
			enc:loadU8Sib(dst: dstReg, base: baseReg, index: offReg, disp: 0);
			if { hasDst && dst != '' && !hasRegTarget(dst: dst) } then {
				emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
			}
			return true;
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
			local Int is dstReg: if({ hasDst && dst != '' }, { targetRegFor(dst: dst) }, { X64Encoder:RAX });
			if { fnConstInts:has(key: offArg) } then {
				local Int is imm: fnConstInts:get(key: offArg, default: 0);
				if { imm >= -2147483648 && imm <= 2147483647 } then {
					local Int is baseReg: resolveRegOrLoad(slots: slots, val: ptrArg, scratchReg: X64Encoder:R10);
					enc:loadMem(dst: dstReg, base: baseReg, disp: imm);
					if { hasDst && dst != '' && !hasRegTarget(dst: dst) } then {
						emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
					}
					return true;
				}
			}
			if { !disableOpts() } then {
				local Int is baseReg: resolveRegOrLoad(slots: slots, val: ptrArg, scratchReg: X64Encoder:R10);
				local Int is offReg: resolveRegOrLoad(slots: slots, val: offArg, scratchReg: X64Encoder:RCX);
				if { baseReg != X64Encoder:RSP && offReg != X64Encoder:RSP } then {
					enc:loadMemSib(dst: dstReg, base: baseReg, index: offReg, scaleBits: 0, disp: 0);
					if { hasDst && dst != '' && !hasRegTarget(dst: dst) } then {
						emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: X64Encoder:RAX);
					}
					return true;
				}
			}
			emitMemAddrToR10(slots: slots, ptrVal: ptrArg, offVal: offArg);
			enc:loadMem(dst: dstReg, base: X64Encoder:R10, disp: 0);
			if { hasDst && dst != '' && !hasRegTarget(dst: dst) } then {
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
			if { !disableOpts() } then {
				local Int is baseReg: resolveRegOrLoad(slots: slots, val: ptrArg, scratchReg: X64Encoder:R10);
				local Int is offReg: resolveRegOrLoad(slots: slots, val: offArg, scratchReg: X64Encoder:RCX);
				local Int is valReg: resolveRegOrLoad(slots: slots, val: valArg, scratchReg: X64Encoder:RAX);
				if { baseReg != X64Encoder:RSP && offReg != X64Encoder:RSP } then {
					enc:storeMemSib(base: baseReg, index: offReg, scaleBits: 0, disp: 0, src: valReg);
					return true;
				}
			}
			emitMemAddrToR10(slots: slots, ptrVal: ptrArg, offVal: offArg);
			local Int is valReg: resolveRegOrLoad(slots: slots, val: valArg, scratchReg: X64Encoder:RAX);
			enc:storeMem(base: X64Encoder:R10, disp: 0, src: valReg);
			return true;
		}
		if { argc == 2 && bareCallee == '__spec_mem_load_byte' && !disableOpts() } then {
			if { tryInlineByteLoad(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, args: args) } then { return true; }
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

	local Function of Boolean is tryInlineMathIntrinsic(
		Map of Int is slots,
		Array of Int is nextOff,
		String is dst,
		Boolean is hasDst,
		String is bareCallee,
		[String] is args
	){
		local Int is argc: args:length();
		local Int is tx: if({ hasDst && dst != '' }, { targetXmmFor(dst: dst) }, { -1 });
		local Int is dstXmm: if({ tx >= 0 }, { tx }, { X64Encoder:XMM0 });
		if { argc == 1 && bareCallee == 'sqrt' } then {
			local Int is srcXmm: resolveXmmOrLoad(slots: slots, val: args:get(index: 0, default: '0.0'), ty: IrType:F64, scratchXmm: X64Encoder:XMM0);
			enc:sseScalarOp(prefix: 0xF2, op: 0x51, dstXmm: dstXmm, srcXmm: srcXmm);
			if { hasDst && dst != '' } then {
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: dstXmm);
			}
			return true;
		}
		if { argc == 1 && bareCallee == 'fabs' } then {
			emitLoadFloatVal(slots: slots, val: args:get(index: 0, default: '0.0'), ty: IrType:F64, dstXmm: dstXmm);
			symDataRelocs:add(item: SymDataReloc(
				patchPos: enc:andpdRipRel32Placeholder(xmm: dstXmm),
				kind: SymDataReloc:F64_ABS_MASK
			));
			if { hasDst && dst != '' } then {
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: dstXmm);
			}
			return true;
		}
		if { argc == 2 && (bareCallee == 'fmin' || bareCallee == 'fmax') } then {
			local Int is rXmm: resolveXmmOrLoad(slots: slots, val: args:get(index: 1, default: '0.0'), ty: IrType:F64, scratchXmm: X64Encoder:XMM1);
			if { rXmm == dstXmm } then {
				enc:movsdRR(dstXmm: X64Encoder:XMM1, srcXmm: rXmm);
				rXmm: X64Encoder:XMM1;
			}
			emitLoadFloatVal(slots: slots, val: args:get(index: 0, default: '0.0'), ty: IrType:F64, dstXmm: dstXmm);
			enc:sseScalarOp(prefix: 0xF2, op: if({ bareCallee == 'fmin' }, { 0x5D }, { 0x5F }), dstXmm: dstXmm, srcXmm: rXmm);
			if { hasDst && dst != '' } then {
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: dstXmm);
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
		if { tryInlineMathIntrinsic(slots: slots, nextOff: nextOff, dst: dst, hasDst: hasDst, bareCallee: bareCallee, args: args) } then {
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
			if { retType == IrType:F64 } then {
				emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: X64Encoder:XMM0);
			} else if { isFloatType(ty: retType) } then {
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
				if { !disableOpts() && !hasRegTarget(dst: dst) && curPlan:useCounts:get(key: dst, default: 0) <= 1 } then {
					fnConstStrings:set(key: dst, value: strId);
					return;
				}
				local Int is dstReg: targetRegFor(dst: dst);
				emitConstStrHdrLoad(strId: strId, dstReg: dstReg);
				if { !hasRegTarget(dst: dst) } then {
					enc:storeRbp(disp: assignSlot(slots: slots, nextOff: nextOff, name: dst, bytes: 8), src: X64Encoder:RAX);
				}
			},
			IrInst:Alloca: local Function(String is slot, IrType is _ty){
				if { curPlan:allocaRegs:has(key: slot) } then {
					if { !curPlan:skipZeroInit:has(key: slot) } then {
						local Int is reg: curPlan:allocaRegs:get(key: slot, default: X64Encoder:RBX);
						enc:xorRR(dst: reg, src: reg);
					}
				} else if { isXmmAlloca(slot: slot) } then {
					if { !curPlan:skipZeroInit:has(key: slot) } then {
						local Int is xr: curPlan:xmmRegs:get(key: slot, default: X64Encoder:XMM8);
						enc:xorpdRR(dstXmm: xr, srcXmm: xr);
					}
				} else {
					local Int is storageDisp: assignSlot(slots: slots, nextOff: nextOff, name: "{{slot}}__buf", bytes: 8);
					fnAllocaBufs:set(key: slot, value: storageDisp);
					if { !curPlan:skipZeroInit:has(key: slot) } then {
						enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
						enc:storeRbp(disp: storageDisp, src: X64Encoder:RAX);
					}
				}
			},
			IrInst:AllocaStruct: local Function(String is slot, String is structName){
				local Int is sz: layout:structSize(mod: mod, structName: structName);
				local Int is storageDisp: assignSlot(slots: slots, nextOff: nextOff, name: "{{slot}}__buf", bytes: sz);
				fnAllocaBufs:set(key: slot, value: storageDisp);
			},
			IrInst:InitStackObj: local Function(String is dst, String is structName){
				lowerInitStackObj(mod: mod, slots: slots, nextOff: nextOff, dst: dst, structName: structName);
			},
			IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
				if { curPlan:allocaRegs:has(key: slot) } then {
					local Int is aReg: curPlan:allocaRegs:get(key: slot, default: X64Encoder:RBX);
					if { ty == IrType:F64 && targetXmmFor(dst: dst) >= 0 } then {
						enc:movqXmmR(xmm: targetXmmFor(dst: dst), gp: aReg);
					} else {
						emitStoreResult(slots: slots, nextOff: nextOff, dst: dst, srcReg: aReg);
					}
				} else if { isXmmAlloca(slot: slot) } then {
					emitStoreF64Result(slots: slots, nextOff: nextOff, dst: dst, srcXmm: curPlan:xmmRegs:get(key: slot, default: X64Encoder:XMM8));
				} else if { ty == IrType:F64 && targetXmmFor(dst: dst) >= 0 } then {
					local Int is dstXmm: targetXmmFor(dst: dst);
					if { fnAllocaBufs:has(key: slot) } then {
						enc:movsdLoadRbp(xmm: dstXmm, disp: fnAllocaBufs:get(key: slot, default: -8));
					} else if { fnFieldBases:has(key: slot) } then {
						local Int is baseReg: resolveRegOrLoad(slots: slots, val: fnFieldBases:get(key: slot, default: ''), scratchReg: X64Encoder:R10);
						enc:movsdLoadMem(xmm: dstXmm, base: baseReg, disp: fnFieldDisps:get(key: slot, default: 0));
					} else {
						local Int is ptrReg: resolveRegOrLoad(slots: slots, val: slot, scratchReg: X64Encoder:R10);
						enc:movsdLoadMem(xmm: dstXmm, base: ptrReg, disp: 0);
					}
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
				if { curPlan:allocaRegs:has(key: slot) } then {
					local Int is aReg: curPlan:allocaRegs:get(key: slot, default: X64Encoder:RBX);
					if { ty == IrType:F64 && regOf(val: val) < 0 && xmmOf(val: val) < 0 && !slots:has(key: val) && !fnConstFloatBits:has(key: val) } then {
						enc:movRI64(dst: aReg, imm: Mem:floatToBits(val: parseFloatExact(text: val)));
					} else {
						emitLoadVal(slots: slots, val: val, dstReg: aReg);
					}
					return;
				}
				if { isXmmAlloca(slot: slot) } then {
					emitLoadFloatVal(slots: slots, val: val, ty: IrType:F64, dstXmm: curPlan:xmmRegs:get(key: slot, default: X64Encoder:XMM8));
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
				if { !disableOpts() && !hasRegTarget(dst: dst) && curPlan:useCounts:get(key: dst, default: 0) <= 1 } then {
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
				if { hasRegTarget(dst: dst) && (op == '+' || op == '-' || op == '*' || op == '&' || op == '|' || op == '^' || op == '<<' || op == '>>' || op == '>>>') } then {
					local Int is dstReg: targetRegFor(dst: dst);
					if { fnConstInts:has(key: rhs) } then {
						emitLoadVal(slots: slots, val: lhs, dstReg: dstReg);
						if { tryLowerBinOpImmReg(reg: dstReg, op: op, rhs: rhs) } then {
							return;
						}
						emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
						if { tryLowerInPlaceRegOp(dstReg: dstReg, op: op, rhsReg: X64Encoder:RCX) } then {
							return;
						}
					} else if { op == '+' || op == '-' || op == '*' || op == '&' || op == '|' || op == '^' } then {
						local Int is rhsReg: resolveRegOrLoad(slots: slots, val: rhs, scratchReg: X64Encoder:RCX);
						if { rhsReg == dstReg } then {
							enc:movRR(dst: X64Encoder:RCX, src: rhsReg);
							rhsReg: X64Encoder:RCX;
						}
						emitLoadVal(slots: slots, val: lhs, dstReg: dstReg);
						if { tryLowerInPlaceRegOp(dstReg: dstReg, op: op, rhsReg: rhsReg) } then {
							return;
						}
					}
				}
				emitLoadVal(slots: slots, val: lhs, dstReg: X64Encoder:RAX);
				if { !tryLowerBinOpImm(op: op, rhs: rhs) } then {
					local Int is memOp: binOpRegMemOpcode(op: op);
					local Int is rhsDisp: if({ memOp != 0 }, { spilledSlotDisp(slots: slots, val: rhs) }, { 0 });
					if { rhsDisp != 0 } then {
						enc:aluRegMem(opcode: memOp, dst: X64Encoder:RAX, base: X64Encoder:RBP, disp: rhsDisp);
					} else {
						emitLoadVal(slots: slots, val: rhs, dstReg: X64Encoder:RCX);
						lowerBinOp(op: op);
					}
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

	local Function of Int is pow2Shift(Int is imm){
		if { imm <= 0 || (imm & (imm - 1)) != 0 } then { return -1; }
		local Int is k: 0;
		local Int is v: imm;
		while { v > 1 } {
			v: v >> 1;
			k++;
		}
		return k;
	}

	local Function of Boolean is tryLowerBinOpImmReg(Int is reg, String is op, String is rhs){
		if { !fnConstInts:has(key: rhs) } then { return false; }
		local Int is imm: fnConstInts:get(key: rhs, default: 0);
		if { op == '*' } then {
			if { imm == 0 } then { enc:xorRR(dst: reg, src: reg); return true; }
			if { imm == 1 } then { return true; }
			local Int is sh: pow2Shift(imm: imm);
			if { sh > 0 && sh <= 63 } then { enc:shiftImm8(dst: reg, subOp: 4, count: sh); return true; }
		} else if { op == 'u/' } then {
			if { imm == 1 } then { return true; }
			local Int is sh: pow2Shift(imm: imm);
			if { sh > 0 && sh <= 63 } then { enc:shiftImm8(dst: reg, subOp: 5, count: sh); return true; }
		} else if { op == 'u%' } then {
			if { imm == 1 } then { enc:xorRR(dst: reg, src: reg); return true; }
			local Int is sh: pow2Shift(imm: imm);
			if { sh > 0 && (imm - 1) <= 2147483647 } then { enc:aluRI32(dst: reg, subOp: 4, imm: imm - 1); return true; }
		}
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

	local Function of Int is packedOpCodeFor(String is op){
		if { op == '+' } then { return 0x58; }
		if { op == '-' } then { return 0x5C; }
		if { op == '*' } then { return 0x59; }
		if { op == '/' } then { return 0x5E; }
		return -1;
	}

	## Matches a 3-instruction `Load(fp, F64) -> BinOp(op, v, rhs, F64) -> Store(fp, r, F64)`
	## update on a cached field pointer. Returns `[fp, v, op, rhs, r]` or empty list.
	local Function of [String] is matchFieldF64Update(IrBlock is blk, Int is idx){
		if { idx + 2 >= blk:insts:length() } then { return []; }
		local String is ldDst: '';
		local String is ldSlot: '';
		match blk:insts:get(index: idx) when [
			IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
				if { ty == IrType:F64 && fnFieldBases:has(key: slot) } then {
					ldDst: dst;
					ldSlot: slot;
				}
			},
			else: {}
		];
		if { ldDst == '' || curPlan:useCounts:get(key: ldDst, default: 0) != 1 } then { return []; }
		local String is opDst: '';
		local String is opStr: '';
		local String is opRhs: '';
		match blk:insts:get(index: idx + 1) when [
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { ty == IrType:F64 && lhs == ldDst && packedOpCodeFor(op: op) >= 0 } then {
					opDst: dst;
					opStr: op;
					opRhs: rhs;
				}
			},
			else: {}
		];
		if { opDst == '' || curPlan:useCounts:get(key: opDst, default: 0) != 1 } then { return []; }
		local Boolean is stOk: match(on: blk:insts:get(index: idx + 2), when: [
			IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is ty){
				return ty == IrType:F64 && slot == ldSlot && val == opDst;
			},
			else: { return false; }
		]);
		if { !stOk } then { return []; }
		return [ldSlot, ldDst, opStr, opRhs, opDst];
	}

	## Fuses two consecutive F64 field updates on adjacent fields (`disp` and `disp + 8`) of the
	## same object into baseline SSE2 packed-double (`movupd` + `addpd`/`subpd`/`mulpd`/`divpd` + `movupd`).
	local Function of Boolean is tryFuseAdjacentF64Pair(Map of Int is slots, IrBlock is blk, Int is ii){
		if { disableOpts() || ii + 5 >= blk:insts:length() } then { return false; }
		local [String] is u0: matchFieldF64Update(blk: blk, idx: ii);
		if { u0:length() != 5 } then { return false; }
		local [String] is u1: matchFieldF64Update(blk: blk, idx: ii + 3);
		if { u1:length() != 5 } then { return false; }
		if { u0:get(index: 2) != u1:get(index: 2) } then { return false; }
		local String is fp0: u0:get(index: 0);
		local String is fp1: u1:get(index: 0);
		local String is baseObj: fnFieldBases:get(key: fp0, default: '');
		if { baseObj == '' || baseObj != fnFieldBases:get(key: fp1, default: '') } then { return false; }
		local Int is disp0: fnFieldDisps:get(key: fp0, default: -1);
		local Int is disp1: fnFieldDisps:get(key: fp1, default: -1);
		if { disp0 < 0 || disp1 != disp0 + 8 } then { return false; }
		local String is rhs0: u0:get(index: 3);
		local String is rhs1: u1:get(index: 3);
		local String is v0: u0:get(index: 1);
		local String is r0: u0:get(index: 4);
		local String is v1: u1:get(index: 1);
		local String is r1: u1:get(index: 4);
		if { rhs0 == v0 || rhs0 == r0 || rhs0 == v1 || rhs0 == r1 } then { return false; }
		if { rhs1 == v0 || rhs1 == r0 || rhs1 == v1 || rhs1 == r1 } then { return false; }

		local Int is opCode: packedOpCodeFor(op: u0:get(index: 2));
		emitLoadFloatVal(slots: slots, val: rhs0, ty: IrType:F64, dstXmm: X64Encoder:XMM1);
		if { rhs1 == rhs0 } then {
			enc:unpcklpdRR(dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM1);
		} else {
			emitLoadFloatVal(slots: slots, val: rhs1, ty: IrType:F64, dstXmm: X64Encoder:XMM0);
			enc:unpcklpdRR(dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
		}
		local Int is baseReg: resolveRegOrLoad(slots: slots, val: baseObj, scratchReg: X64Encoder:R10);
		enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: baseReg, disp: disp0);
		enc:ssePackedPdOp(op: opCode, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:movupdStoreMem(base: baseReg, disp: disp0, xmm: X64Encoder:XMM0);
		return true;
	}

	local Function of Boolean is tryAliasLoad(Map of Int is slots, IrBlock is blk, Int is ii){
		if { disableOpts() } then { return false; }
		return match blk:insts:get(index: ii) when [
			IrInst:Load: local Function of Boolean(String is dst, String is slot, IrType is _ty){
				if { hasRegTarget(dst: dst) || targetXmmFor(dst: dst) >= 0 } then { return false; }
				if { curPlan:allocaRegs:has(key: slot) } then {
					if { regAlloc:isLoadLocalBeforeStore(plan: curPlan, blk: blk, loadIdx: ii, dst: dst, slot: slot) } then {
						fnRegAliases:set(key: dst, value: curPlan:allocaRegs:get(key: slot, default: X64Encoder:RBX));
						return true;
					}
					return false;
				}
				if { isXmmAlloca(slot: slot) } then {
					if { !curPlan:xmmRegs:has(key: dst) && regAlloc:isLoadLocalBeforeStore(plan: curPlan, blk: blk, loadIdx: ii, dst: dst, slot: slot) } then {
						fnXmmAliases:set(key: dst, value: curPlan:xmmRegs:get(key: slot, default: X64Encoder:XMM8));
						return true;
					}
					return false;
				}
				if { fnAllocaBufs:has(key: slot) && curPlan:scalarAllocas:has(key: slot) && !curPlan:addrTaken:has(key: slot) } then {
					if { regAlloc:isLoadLocalBeforeStore(plan: curPlan, blk: blk, loadIdx: ii, dst: dst, slot: slot) } then {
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
		if { disableOpts() || ii + 1 >= blk:insts:length() } then { return false; }
		return match blk:insts:get(index: ii) when [
			IrInst:BinOp: local Function of Boolean(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { curPlan:useCounts:get(key: dst, default: 0) != 1 } then { return false; }
				return match blk:insts:get(index: ii + 1) when [
					IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is storeTy){
						if { val != dst || ty != storeTy } then { return false; }
						if { isFloatType(ty: ty) } then {
							if { isXmmAlloca(slot: slot) && ty == IrType:F64 } then {
								computeFloatBinOpToXmm(
									slots: slots, op: op, lhs: lhs, rhs: rhs, ty: ty,
									dstXmm: curPlan:xmmRegs:get(key: slot, default: X64Encoder:XMM8)
								);
								return true;
							}
							if { !fnAllocaBufs:has(key: slot) } then { return false; }
							computeFloatBinOpToXmm(slots: slots, op: op, lhs: lhs, rhs: rhs, ty: ty, dstXmm: X64Encoder:XMM0);
							local Int is fDisp: fnAllocaBufs:get(key: slot, default: -8);
							if { ty == IrType:F32 } then {
								enc:movdRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
								enc:storeRbp(disp: fDisp, src: X64Encoder:RAX);
							} else {
								enc:movsdStoreRbp(disp: fDisp, xmm: X64Encoder:XMM0);
							}
							return true;
						}
						if { !curPlan:allocaRegs:has(key: slot) } then { return false; }
						local Int is dstReg: curPlan:allocaRegs:get(key: slot, default: X64Encoder:RBX);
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
			if { imm == 0 } then {
				enc:testRR(lhs: lReg, rhs: lReg);
				return;
			}
			if { imm >= -2147483648 && imm <= 2147483647 } then {
				enc:aluRI32(dst: lReg, subOp: 7, imm: imm);
				return;
			}
		}
		local Int is rhsDisp: spilledSlotDisp(slots: slots, val: rhs);
		if { rhsDisp != 0 } then {
			enc:aluRegMem(opcode: 0x3B, dst: lReg, base: X64Encoder:RBP, disp: rhsDisp);
			return;
		}
		local Int is rReg: resolveRegOrLoad(slots: slots, val: rhs, scratchReg: X64Encoder:RCX);
		enc:cmpRR(lhs: lReg, rhs: rReg);
	}

	local Function of Map of Int is buildBlkIdxByLabel(IrFunction is fn){
		local Map of Int is m: Map();
		times fn:blocks:length() { (Int is bi)
			m:set(key: fn:blocks:get(index: bi):label, value: bi);
		}
		return m;
	}

	local Function of Map of Int is countBlockPreds(IrFunction is fn){
		local Map of Int is preds: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is n: blk:insts:length();
			if { n > 0 } then {
				match blk:insts:get(index: n - 1) when [
					IrInst:Br: local Function(String is target){
						preds:set(key: target, value: preds:get(key: target, default: 0) + 1);
					},
					IrInst:CondBr: local Function(String is _c, String is tLbl, String is eLbl){
						preds:set(key: tLbl, value: preds:get(key: tLbl, default: 0) + 1);
						preds:set(key: eLbl, value: preds:get(key: eLbl, default: 0) + 1);
					},
					else: {}
				]
			}
		}
		return preds;
	}

	local Function of String is matchSingleIncBlock(IrBlock is blk, String is joinLabel){
		local Int is n: blk:insts:length();
		if { n != 4 && n != 5 } then { return ''; }
		local String is loadDst: '';
		local String is loadSlot: '';
		match blk:insts:get(index: 0) when [
			IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
				if { ty == IrType:I64 && curPlan:allocaRegs:has(key: slot) } then {
					loadDst: dst;
					loadSlot: slot;
				}
			},
			else: {}
		]
		if { loadSlot == '' || curPlan:useCounts:get(key: loadDst, default: 0) != 1 } then { return ''; }
		local Int is binIdx: 1;
		local String is oneSym: '1';
		if { n == 5 } then {
			local Boolean is okOne: match blk:insts:get(index: 1) when [
				IrInst:ConstInt: local Function of Boolean(String is dst, Int is value){
					if { value == 1 && curPlan:useCounts:get(key: dst, default: 0) == 1 } then { oneSym: dst; return true; }
					return false;
				},
				else: { false }
			];
			if { !okOne } then { return ''; }
			binIdx: 2;
		}
		local String is binDst: '';
		match blk:insts:get(index: binIdx) when [
			IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { op == '+' && ty == IrType:I64 && ((lhs == loadDst && rhs == oneSym) || (lhs == oneSym && rhs == loadDst)) } then {
					binDst: dst;
				}
			},
			else: {}
		]
		if { binDst == '' || curPlan:useCounts:get(key: binDst, default: 0) != 1 } then { return ''; }
		local Boolean is okStore: match blk:insts:get(index: binIdx + 1) when [
			IrInst:Store: local Function of Boolean(String is slot, String is val, IrType is ty){
				return slot == loadSlot && val == binDst && ty == IrType:I64;
			},
			else: { false }
		];
		if { !okStore } then { return ''; }
		local Boolean is okBr: match blk:insts:get(index: binIdx + 2) when [
			IrInst:Br: local Function of Boolean(String is target){
				return target == joinLabel;
			},
			else: { false }
		];
		return if({ okBr }, { loadSlot }, { '' });
	}

	local Function of Boolean is tryLowerBranchlessDiamondInc(
		IrFunction is fn,
		Map of Int is slots,
		IrBlock is blk,
		Int is ii,
		Map of Int is blkIdxByLabel,
		Map of Int is predCounts,
		Map of Int is labelPositions,
		Map of Boolean is skippedBlocks,
		Array of SymReloc is brRelocs
	){
		if { disableOpts() || ii + 1 != blk:insts:length() - 1 } then { return false; }
		return match blk:insts:get(index: ii) when [
			IrInst:Cmp: local Function of Boolean(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				if { curPlan:useCounts:get(key: dst, default: 0) != 1 } then { return false; }
				return match blk:insts:get(index: ii + 1) when [
					IrInst:CondBr: local Function of Boolean(String is cond, String is thenLabel, String is elseLabel){
						if { cond != dst || !blkIdxByLabel:has(key: thenLabel) || labelPositions:has(key: thenLabel) } then { return false; }
						if { predCounts:get(key: thenLabel, default: 0) != 1 } then { return false; }
						local IrBlock is thenBlk: fn:blocks:get(index: blkIdxByLabel:get(key: thenLabel, default: 0));
						local String is incSlot: matchSingleIncBlock(blk: thenBlk, joinLabel: elseLabel);
						if { incSlot == '' } then { return false; }
						local Int is cc: 0;
						if { isFloatType(ty: ty) } then {
							local Boolean is isGt: op == '>' || op == 'ogt' || op == '<' || op == 'olt';
							local Boolean is isGe: op == '>=' || op == 'oge' || op == '<=' || op == 'ole';
							if { !isGt && !isGe } then { return false; }
							local Boolean is swap: op == '<' || op == 'olt' || op == '<=' || op == 'ole';
							local String is aVal: if({ swap }, { rhs }, { lhs });
							local String is bVal: if({ swap }, { lhs }, { rhs });
							local Int is aX: resolveXmmOrLoad(slots: slots, val: aVal, ty: ty, scratchXmm: X64Encoder:XMM0);
							if { isSpilledFloatSlot(slots: slots, val: bVal) } then {
								local Int is cmpPfx: if({ ty == IrType:F32 }, { 0 }, { 0x66 });
								enc:sseScalarOpMem(prefix: cmpPfx, op: 0x2E, dstXmm: aX, base: X64Encoder:RBP, disp: slots:get(key: bVal, default: -8));
							} else {
								local Int is bX: resolveXmmOrLoad(slots: slots, val: bVal, ty: ty, scratchXmm: X64Encoder:XMM1);
								if { ty == IrType:F32 } then { enc:ucomiss(lhsXmm: aX, rhsXmm: bX); } else { enc:ucomisd(lhsXmm: aX, rhsXmm: bX); }
							}
							cc: if({ isGt }, { 0x97 }, { 0x93 });
						} else {
							emitIntCmpFlags(slots: slots, lhs: lhs, rhs: rhs);
							cc: cmpCcForOp(op: op);
						}
						enc:setccRax(cc: cc);
						local Int is slotReg: curPlan:allocaRegs:get(key: incSlot, default: X64Encoder:RBX);
						enc:addRR(dst: slotReg, src: X64Encoder:RAX);
						skippedBlocks:set(key: thenLabel, value: true);
						if { elseLabel != curNextBlock } then {
							brRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: elseLabel));
						}
						return true;
					},
					else: { false }
				];
			},
			else: { false }
		];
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
				if { curPlan:useCounts:get(key: dst, default: 0) != 1 } then { return false; }
				return match blk:insts:get(index: ii + 1) when [
					IrInst:CondBr: local Function of Boolean(String is cond, String is thenLabel, String is elseLabel){
						if { cond != dst } then { return false; }
						local Int is cc: 0;
						if { isFloatType(ty: ty) } then {
							local Boolean is isGt: op == '>' || op == 'ogt' || op == '<' || op == 'olt';
							local Boolean is isGe: op == '>=' || op == 'oge' || op == '<=' || op == 'ole';
							if { !isGt && !isGe } then { return false; }
							local Boolean is swap: op == '<' || op == 'olt' || op == '<=' || op == 'ole';
							local String is aVal: if({ swap }, { rhs }, { lhs });
							local String is bVal: if({ swap }, { lhs }, { rhs });
							local Int is aX: resolveXmmOrLoad(slots: slots, val: aVal, ty: ty, scratchXmm: X64Encoder:XMM0);
							if { !disableOpts() && isSpilledFloatSlot(slots: slots, val: bVal) } then {
								local Int is cmpPfx: if({ ty == IrType:F32 }, { 0 }, { 0x66 });
								enc:sseScalarOpMem(prefix: cmpPfx, op: 0x2E, dstXmm: aX, base: X64Encoder:RBP, disp: slots:get(key: bVal, default: -8));
							} else {
								local Int is bX: resolveXmmOrLoad(slots: slots, val: bVal, ty: ty, scratchXmm: X64Encoder:XMM1);
								if { ty == IrType:F32 } then {
									enc:ucomiss(lhsXmm: aX, rhsXmm: bX);
								} else {
									enc:ucomisd(lhsXmm: aX, rhsXmm: bX);
								}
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

	local Function is emitFnFrameTeardown(){
		if { curPlan:isFramelessLeaf } then { return; }
		local Int is nSaved: curPlan:usedRegs:length();
		if { nSaved == 0 } then {
			enc:movRR(dst: X64Encoder:RSP, src: X64Encoder:RBP);
			enc:pop(reg: X64Encoder:RBP);
			return;
		}
		enc:leaRbp(dst: X64Encoder:RSP, disp: 0 - (nSaved * 8));
		local Int is ri: nSaved - 1;
		while { ri >= 0 } {
			enc:pop(reg: curPlan:usedRegs:get(index: ri, default: X64Encoder:RBX));
			ri--;
		}
		enc:pop(reg: X64Encoder:RBP);
	}

	local Function is emitFnEpilogue(){
		emitFnFrameTeardown();
		enc:ret();
	}

	local Function of Boolean is scanFnHasEscapingStack(IrFunction is fn, NativeFnPlan is plan){
		local Boolean is found: false;
		times fn:blocks:length() { (Int is bi)
			if { !found } then {
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					if { !found } then {
						local Boolean is esc: match blk:insts:get(index: ii) when [
							IrInst:InitStackObj: { true },
							IrInst:AllocaStruct: { true },
							IrInst:Alloca: local Function of Boolean(String is slot, IrType is _ty){
								return plan:addrTaken:has(key: slot);
							},
							else: { false }
						];
						if { esc } then { found: true; }
					}
				}
			}
		}
		return found;
	}

	local Function of Boolean is tryLowerTailCall(Map of Int is slots, IrBlock is blk, Int is ii){
		if { disableOpts() || ii + 1 != blk:insts:length() - 1 || fnHasEscapingStack } then { return false; }
		return match blk:insts:get(index: ii) when [
			IrInst:IrCall: local Function of Boolean(
				String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args
			){
				local String is bare: stripAt(sym: callee);
				if { NativeLoopAndColdPass:isInlinedZeroCallIntrinsic(bareCallee: bare, argc: args:length()) } then { return false; }
				if { bare == 'spec_pool_release_to' || bare == 'spec_pool_release_to_transfer' } then { return false; }
				if { bare == '__spec_mem_tls_get_i64' || bare == '__spec_mem_tls_set_i64' } then { return false; }
				if { bare:startsWith(prefix: '__spec_dynlib_call_') } then { return false; }
				local Int is gpN: 0;
				local Int is fpN: 0;
				times args:length() { (Int is ai)
					local IrType is aty: if({ ai < argTypes:length() }, { argTypes:get(index: ai) }, { IrType:I64 });
					if { isFloatType(ty: aty) } then { fpN++; } else { gpN++; }
				}
				if { gpN > 6 || fpN > 8 } then { return false; }
				return match blk:insts:get(index: ii + 1) when [
					IrInst:Ret: local Function of Boolean(Boolean is hasVal, String is val, IrType is ty){
						local Boolean is okVoid: !hasVal && !hasDst;
						local Boolean is okVal: hasVal && hasDst && val == dst && ty == retType;
						if { !okVoid && !okVal } then { return false; }
						emitArgRegsTyped(slots: slots, argTypes: argTypes, args: args);
						emitFnFrameTeardown();
						callRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: callee));
						return true;
					},
					else: { false }
				];
			},
			IrInst:Release: local Function of Boolean(String is val){
				if { val == '' || val == 'null' || (fnConstInts:has(key: val) && fnConstInts:get(key: val, default: 0) == 0) } then {
					return false;
				}
				return match blk:insts:get(index: ii + 1) when [
					IrInst:Ret: local Function of Boolean(Boolean is hasVal, String is _v, IrType is _t){
						if { hasVal } then { return false; }
						emitLoadVal(slots: slots, val: val, dstReg: X64Encoder:RDI);
						emitFnFrameTeardown();
						callRelocs:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: 'spec_rt_release'));
						return true;
					},
					else: { false }
				];
			},
			else: { false }
		];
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
				if { p:ty == IrType:F64 && curPlan:xmmRegs:has(key: p:name) } then {
					local Int is xReg: curPlan:xmmRegs:get(key: p:name, default: X64Encoder:XMM8);
					if { fpIdx < 8 } then {
						enc:movsdRR(dstXmm: xReg, srcXmm: fpIdx);
						fpIdx++;
					} else {
						enc:movsdLoadRbp(xmm: xReg, disp: 16 + stackIdx * 8);
						stackIdx++;
					}
				} else if { p:ty == IrType:F64 && curPlan:paramRegs:has(key: p:name) } then {
					local Int is gpReg: curPlan:paramRegs:get(key: p:name, default: X64Encoder:RBX);
					if { fpIdx < 8 } then {
						enc:movqRXmm(gp: gpReg, xmm: fpIdx);
						fpIdx++;
					} else {
						enc:loadMem(dst: gpReg, base: X64Encoder:RBP, disp: 16 + stackIdx * 8);
						stackIdx++;
					}
				} else if { curPlan:isFramelessLeaf && curPlan:useCounts:get(key: p:name, default: 0) == 0 } then {
					if { fpIdx < 8 } then { fpIdx++; } else { stackIdx++; }
				} else {
					local Int is d: assignSlot(slots: slots, nextOff: nextOff, name: p:name, bytes: 8);
					if { fpIdx < 8 } then {
						enc:movsdStoreRbp(disp: d, xmm: fpIdx);
						fpIdx++;
					} else {
						enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RBP, disp: 16 + stackIdx * 8);
						enc:storeRbp(disp: d, src: X64Encoder:RAX);
						stackIdx++;
					}
				}
			} else if { curPlan:paramRegs:has(key: p:name) } then {
				local Int is pReg: curPlan:paramRegs:get(key: p:name, default: X64Encoder:RBX);
				if { gpIdx < 6 } then {
					enc:movRR(dst: pReg, src: regOrder:get(index: gpIdx));
					gpIdx++;
				} else {
					enc:loadMem(dst: pReg, base: X64Encoder:RBP, disp: 16 + stackIdx * 8);
					stackIdx++;
				}
			} else if { curPlan:isFramelessLeaf && curPlan:useCounts:get(key: p:name, default: 0) == 0 } then {
				if { gpIdx < 6 } then { gpIdx++; } else { stackIdx++; }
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
		fnXmmAliases: Map();
		blkScratchRegs: Map();
		blkXmmScratchRegs: Map();
		fnAllocaBufs: Map();
		fnFieldBases: Map();
		fnFieldDisps: Map();
		local Boolean is noOpt: disableOpts();
		curPlan: pipeline:planFunction(fn: fn, debugMode: noOpt);
		fnHasEscapingStack: scanFnHasEscapingStack(fn: fn, plan: curPlan);
		local Int is savedBytes: curPlan:usedRegs:length() * 8;
		local Map of Int is slots: Map();
		local Array of Int is nextOff: Array([savedBytes]);

		local Int is framePatchPos: -1;
		if { !curPlan:isFramelessLeaf } then {
			enc:push(reg: X64Encoder:RBP);
			enc:movRR(dst: X64Encoder:RBP, src: X64Encoder:RSP);
			times curPlan:usedRegs:length() { (Int is ri)
				enc:push(reg: curPlan:usedRegs:get(index: ri, default: X64Encoder:RBX));
			}
			framePatchPos: enc:subRspPlaceholder();
		}
		emitParamPrologue(fn: fn, slots: slots, nextOff: nextOff);

		local Map of Int is labelPositions: Map();
		local Array of SymReloc is brRelocs: Array();

		local Map of Int is blkIdxByLabel: buildBlkIdxByLabel(fn: fn);
		local Map of Int is predCounts: countBlockPreds(fn: fn);
		local Map of Boolean is skippedBlocks: Map();

		local Int is nOrd: curPlan:blockOrder:length();
		times nOrd { (Int is oi)
			local Int is bi: curPlan:blockOrder:get(index: oi, default: oi);
			local IrBlock is blk: fn:blocks:get(index: bi);
			if { !skippedBlocks:has(key: blk:label) } then {
				blkScratchRegs: regAlloc:allocateBlockScratch(plan: curPlan, blk: blk, disabled: noOpt);
				blkXmmScratchRegs: regAlloc:allocateBlockXmmScratch(plan: curPlan, blk: blk, disabled: noOpt);
				curNextBlock: if({ oi + 1 < nOrd }, { fn:blocks:get(index: curPlan:blockOrder:get(index: oi + 1, default: 0)):label }, { '' });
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
					if { tryFuseAdjacentF64Pair(slots: slots, blk: blk, ii: ii) } then {
						ii: ii + 6;
					} else if { tryAliasLoad(slots: slots, blk: blk, ii: ii) } then {
						ii++;
					} else if { tryFuseBinOpStore(slots: slots, blk: blk, ii: ii) } then {
						ii: ii + 2;
					} else if { tryLowerBranchlessDiamondInc(
						fn: fn, slots: slots, blk: blk, ii: ii,
						blkIdxByLabel: blkIdxByLabel, predCounts: predCounts,
						labelPositions: labelPositions, skippedBlocks: skippedBlocks, brRelocs: brRelocs
					) } then {
						ii: ii + 2;
					} else if { tryFuseCmpCondBr(slots: slots, blk: blk, ii: ii, brRelocs: brRelocs) } then {
						ii: ii + 2;
					} else if { tryLowerTailCall(slots: slots, blk: blk, ii: ii) } then {
						ii: ii + 2;
					} else {
						lowerInst(mod: mod, slots: slots, nextOff: nextOff, inst: blk:insts:get(index: ii), brRelocs: brRelocs);
						ii++;
					}
				}
			}
		}
		blkScratchRegs: Map();
		blkXmmScratchRegs: Map();
		curNextBlock: '';

		if { framePatchPos >= 0 } then {
			local Int is totalFrame: (nextOff:get(index: 0, default: 0) + 15) & -16;
			local Int is subAmt: if({ totalFrame > savedBytes }, { totalFrame - savedBytes }, { 0 });
			if { !noOpt && curPlan:isLeaf && !curPlan:hasAnyCall && savedBytes == 0 && totalFrame <= 128 } then {
				subAmt: 0;
			}
			enc:code:patchI32(offset: framePatchPos, v: subAmt);
		}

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
		pipeline: NativePipeline();
		loopColdPass: NativeLoopAndColdPass();
		pipeline:register(pass: loopColdPass);
		pipeline:register(pass: regAlloc);
		pipeline:register(pass: NativeBlockLayoutPass());
		pipeline:register(pass: NativeLeafFramePass());
		curPlan: NativeFnPlan();
		layout: NativeDataLayout();
		tramps: LinuxTrampolineEmitter();
		emitDebug: false;
		optLevel: 1;
		fnConstInts: Map();
		fnConstFloatBits: Map();
		fnConstStrings: Map();
		fnGlobalAddrs: Map();
		fnRegAliases: Map();
		fnXmmAliases: Map();
		blkScratchRegs: Map();
		blkXmmScratchRegs: Map();
		fnAllocaBufs: Map();
		fnFieldBases: Map();
		fnFieldDisps: Map();
		curNextBlock: '';
		enc: X64Encoder();
		rt: LinuxRuntimeStubs();
		fnOffsets: Map();
		callRelocs: Array();
		dataRelocs: Array();
		symDataRelocs: Array();
		chunkStringPool: Array();
		chunkStringIdx: Map();
		fnAddrRelocs: Array();
		seenUnsupported: Map();
		unsupportedList: '';
		seenUnresolvedGlobals: Map();
		unresolvedGlobals: '';
		savedChunkPaths: Array();
		savedChunkBlobs: Array();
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

	local Function is seedNoReturnFns(IrModule is mod){
		local Map of Boolean is nr: Map();
		if { mod:noReturnComputed } then {
			each mod:noReturnFns:keys() { (String is k)
				nr:set(key: k, value: true);
			}
		}
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { fn:isNoReturn } then { nr:set(key: fn:name, value: true); }
		}
		loopColdPass:noReturnFns: nr;
	}

	## Lowers a contiguous slice `[sIdx, eIdx)` of [reachable] into an isolated [LoweredChunk].
	Function of LoweredChunk is lowerRangeChunk(
		IrModule is mod,
		NativeDataLayout is sharedLayout,
		Map of Int is sharedRtOffsets,
		Boolean is isDynamic,
		Array of IrFunction is reachable,
		Int is sIdx,
		Int is eIdx,
		Int is optLvl: 1
	){
		resetState();
		curMod: mod;
		seedNoReturnFns(mod: mod);
		emitDebug: false;
		optLevel: optLvl;
		layout: sharedLayout;
		rt:runtimeOffsets: sharedRtOffsets;
		elf:isDynamic: isDynamic;
		local Array of String is names: Array();
		local Array of Int is offs: Array();
		local Int is fi: sIdx;
		while { fi < eIdx } {
			local IrFunction is fn: reachable:get(index: fi);
			names:add(item: fn:name);
			offs:add(item: enc:pos());
			lowerFunction(mod: mod, fn: fn);
			fi++;
		}
		return LoweredChunk(
			code: enc:code,
			fnNames: names,
			fnRelOffsets: offs,
			callRelocs: callRelocs,
			dataRelocs: dataRelocs,
			symDataRelocs: symDataRelocs,
			stringPool: chunkStringPool,
			fnAddrRelocs: fnAddrRelocs,
			unsupportedList: unsupportedList,
			unresolvedGlobals: unresolvedGlobals
		);
	}

	local Function of Task of LoweredChunk is spawnLowerWorker(
		ThreadScope is scope,
		IrModule is mod,
		NativeDataLayout is sharedLayout,
		Map of Int is sharedRtOffsets,
		Boolean is isDynamic,
		Array of IrFunction is reachable,
		Int is sIdx,
		Int is eIdx,
		Int is optLvl: 1
	){
		local >>IrModule<< is modQ: ();
		local >>NativeDataLayout<< is layQ: ();
		local >>Map of Int<< is rtQ: ();
		local >>Array of IrFunction<< is fnQ: ();
		modQ:push(item: mod);
		layQ:push(item: sharedLayout);
		rtQ:push(item: sharedRtOffsets);
		fnQ:push(item: reachable);
		return scope:spawnTyped(task: local Function of LoweredChunk(){
			local IrModule is wMod: modQ:pop(default: IrModule());
			local NativeDataLayout is wLay: layQ:pop(default: NativeDataLayout());
			local Map of Int is wRt: rtQ:pop(default: Map());
			local Array of IrFunction is wFns: fnQ:pop(default: Array());
			local SpecNativeLowerer is worker: ();
			return worker:lowerRangeChunk(
				mod: wMod, sharedLayout: wLay, sharedRtOffsets: wRt, isDynamic: isDynamic,
				reachable: wFns, sIdx: sIdx, eIdx: eIdx, optLvl: optLvl
			);
		});
	}

	local Function is resolveSymDataRelocs(Int is baseOff, Array of SymDataReloc is relocs, Array of String is strPool){
		local Int is tlsBase: if({ elf:isDynamic }, { -256 }, { 0 });
		times relocs:length() { (Int is i)
			local SymDataReloc is r: relocs:get(index: i);
			local Int is p: baseOff + r:patchPos;
			if { r:kind == SymDataReloc:STR_HDR } then {
				local StaticStringSlot is sl: layout:ensureStaticString(elf: elf, text: strPool:get(index: r:bits, default: ''));
				dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:RODATA, offset: sl:hdrOff));
			} else if { r:kind == SymDataReloc:STR_CSTR } then {
				local StaticStringSlot is sl: layout:ensureStaticString(elf: elf, text: strPool:get(index: r:bits, default: ''));
				dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:RODATA, offset: sl:cstrOff));
			} else if { r:kind == SymDataReloc:F64_CONST } then {
				local Int is fOff: layout:ensureF64Const(elf: elf, bits: r:bits);
				dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:RODATA, offset: fOff));
			} else if { r:kind == SymDataReloc:F64_ABS_MASK } then {
				local Int is mOff: layout:ensureF64AbsMask(elf: elf);
				dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:RODATA, offset: mOff));
			} else if { r:kind == SymDataReloc:TLS_SLOT } then {
				enc:code:patchI32(offset: p, v: tlsBase + r:bits);
			} else if { r:kind == SymDataReloc:SYM } then {
				local String is gn: r:name;
				local String is normName: if({ gn:startsWith(prefix: '@') }, { gn }, { "@{{gn}}" });
				local String is bare: stripAt(sym: gn);
				if { layout:rodataSymOffsets:has(key: normName) } then {
					dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:RODATA, offset: layout:rodataSymOffsets:get(key: normName, default: 0)));
				} else if { layout:globalDataOffsets:has(key: gn) } then {
					dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:DATA, offset: layout:globalDataOffsets:get(key: gn, default: 0)));
				} else if { layout:globalDataOffsets:has(key: normName) } then {
					dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:DATA, offset: layout:globalDataOffsets:get(key: normName, default: 0)));
				} else if { layout:globalDataOffsets:has(key: bare) } then {
					dataRelocs:add(item: AddrReloc(patchPos: p, kind: AddrReloc:DATA, offset: layout:globalDataOffsets:get(key: bare, default: 0)));
				} else {
					recordUnresolvedGlobal(name: gn);
				}
			}
		}
	}

	local Function is mergeLoweredChunk(LoweredChunk is chunk){
		local Int is baseOff: enc:pos();
		enc:code:writeBuf(other: chunk:code);
		times chunk:fnNames:length() { (Int is i)
			fnOffsets:set(key: chunk:fnNames:get(index: i, default: ''), value: baseOff + chunk:fnRelOffsets:get(index: i, default: 0));
		}
		times chunk:callRelocs:length() { (Int is i)
			local SymReloc is r: chunk:callRelocs:get(index: i);
			callRelocs:add(item: SymReloc(patchPos: baseOff + r:patchPos, name: r:name));
		}
		times chunk:dataRelocs:length() { (Int is i)
			local AddrReloc is r: chunk:dataRelocs:get(index: i);
			dataRelocs:add(item: AddrReloc(patchPos: baseOff + r:patchPos, kind: r:kind, offset: r:offset));
		}
		resolveSymDataRelocs(baseOff: baseOff, relocs: chunk:symDataRelocs, strPool: chunk:stringPool);
		times chunk:fnAddrRelocs:length() { (Int is i)
			local SymReloc is r: chunk:fnAddrRelocs:get(index: i);
			fnAddrRelocs:add(item: SymReloc(patchPos: baseOff + r:patchPos, name: r:name));
		}
		if { chunk:unsupportedList != '' } then {
			if { unsupportedList != '' } then { unsupportedList: unsupportedList . ', '; }
			unsupportedList: unsupportedList . chunk:unsupportedList;
		}
		if { chunk:unresolvedGlobals != '' } then {
			if { unresolvedGlobals != '' } then { unresolvedGlobals: unresolvedGlobals . ', '; }
			unresolvedGlobals: unresolvedGlobals . chunk:unresolvedGlobals;
		}
	}

	local Function is lowerAllParallel(IrModule is mod, Array of IrFunction is reachable, ThreadScope is scope, Int is threads){
		layout:freezeForParallel(mod: mod, runtimeOffsets: rt:runtimeOffsets);
		local Int is nFn: reachable:length();
		local Int is maxW: nFn / 16;
		if { maxW < 1 } then { maxW: 1; }
		local Int is nWorkers: if({ threads < maxW }, { threads }, { maxW });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of LoweredChunk] is tasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			tasks:push(item: spawnLowerWorker(
				scope: scope, mod: mod, sharedLayout: layout, sharedRtOffsets: rt:runtimeOffsets,
				isDynamic: elf:isDynamic, reachable: reachable, sIdx: sIdx, eIdx: eIdx, optLvl: optLevel
			));
		}
		times tasks:length() { (Int is ti)
			mergeLoweredChunk(chunk: tasks:get(index: ti):await());
		}
	}

	local Function of [LoweredChunk] is decodeCachedChunksScoped(
		Array of String is paths,
		Int is optLvl,
		Int is cpuTier,
		ThreadScope is scope,
		Int is threads
	){
		local [LoweredChunk] is out: [];
		local Int is n: paths:length();
		if { n == 0 } then { return out; }
		if { threads <= 1 || n < 8 } then {
			times n { (Int is i)
				local String is raw: File:fileReadResult(path: paths:get(index: i, default: '')):unwrapOr(default: '');
				local LoweredChunk is ch: NativeChunkCodec:decodeChunk(data: raw, expectedOptLevel: optLvl, expectedCpuTier: cpuTier);
				if { ch:fnNames:length() > 0 } then { out:push(item: ch); }
			}
			return out;
		}
		local Int is nW: if({ threads < n }, { threads }, { n });
		local Int is base: n / nW;
		local Int is rem: n % nW;
		local [Task of [LoweredChunk]] is tasks: [];
		local Int is cur: 0;
		times nW { (Int is w)
			local Int is cnt: base + if({ w < rem }, { 1 }, { 0 });
			local Int is s: cur;
			local Int is e: cur + cnt;
			cur: e;
			local >>Array of String<< is pQ: ();
			pQ:push(item: paths);
			tasks:push(item: scope:spawnTyped(task: local Function of [LoweredChunk](){
				local Array of String is wp: pQ:pop(default: Array());
				local [LoweredChunk] is part: [];
				local Int is idx: s;
				while { idx < e } {
					local String is raw: File:fileReadResult(path: wp:get(index: idx, default: '')):unwrapOr(default: '');
					local LoweredChunk is ch: NativeChunkCodec:decodeChunk(data: raw, expectedOptLevel: optLvl, expectedCpuTier: cpuTier);
					if { ch:fnNames:length() > 0 } then { part:push(item: ch); }
					idx++;
				}
				return part;
			}));
		}
		times tasks:length() { (Int is ti)
			local [LoweredChunk] is part: tasks:get(index: ti):await();
			times part:length() { (Int is pi)
				out:push(item: part:get(index: pi));
			}
		}
		return out;
	}

	local Function of Array of IrFunction is lowerPendingSlices(
		IrModule is mod,
		Array of IrFunction is reachable,
		Array of String is pendingPaths,
		[Array of String] is pendingFnNames,
		ThreadScope is scope,
		Int is threads,
		Int is cpuTier
	){
		if { pendingPaths:length() == 0 || emitDebug } then { return reachable; }
		local Map of IrFunction is fnByName: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then { fnByName:set(key: fn:name, value: fn); }
		}
		local Map of Boolean is reachSet: Map();
		times reachable:length() { (Int is ri)
			reachSet:set(key: reachable:get(index: ri):name, value: true);
		}
		local Map of Boolean is ownedByPending: Map();
		local [Array of IrFunction] is sliceFnLists: [];
		local Array of Boolean is sliceReach: Array();
		local Array of String is activePaths: Array();
		times pendingPaths:length() { (Int is pi)
			local Array of String is fns: pendingFnNames:get(index: pi);
			local Array of IrFunction is list: Array();
			local Map of Boolean is inSlice: Map();
			local Boolean is anyReach: false;
			times fns:length() { (Int is fi)
				local String is nm: fns:get(index: fi, default: '');
				local Boolean is isCspec: nm:contains(needle: '__cspec_');
				local Boolean is canAdd: if({ isCspec }, { !inSlice:has(key: nm) }, { !ownedByPending:has(key: nm) });
				if { fnByName:has(key: nm) && canAdd } then {
					local IrFunction is fObj: fnByName:get(key: nm, default: IrFunction(name: '', retType: IrType:Void));
					if { !isCspec } then { ownedByPending:set(key: nm, value: true); }
					inSlice:set(key: nm, value: true);
					list:add(item: fObj);
					if { reachSet:has(key: nm) } then { anyReach: true; }
				}
			}
			# Pull in any ClosureSpecPass (__cspec_) helper clones called by this slice so the .specnc chunk is self-contained.
			local Int is li: 0;
			while { li < list:length() } {
				local IrFunction is sf: list:get(index: li);
				times sf:blocks:length() { (Int is bi)
					local IrBlock is blk: sf:blocks:get(index: bi);
					times blk:insts:length() { (Int is ii)
						match blk:insts:get(index: ii) when [
							IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
								local String is b: stripAt(sym: callee);
								if { b:contains(needle: '__cspec_') && fnByName:has(key: b) && !inSlice:has(key: b) } then {
									inSlice:set(key: b, value: true);
									list:add(item: fnByName:get(key: b, default: IrFunction(name: '', retType: IrType:Void)));
								}
							},
							else: {}
						]
					}
				}
				li++;
			}
			if { list:length() > 0 } then {
				sliceFnLists:push(item: list);
				sliceReach:add(item: anyReach);
				activePaths:add(item: pendingPaths:get(index: pi, default: ''));
			}
		}
		local Int is nSlices: sliceFnLists:length();
		if { nSlices == 0 } then { return reachable; }

		layout:freezeForParallel(mod: mod, runtimeOffsets: rt:runtimeOffsets);
		local [LoweredChunk] is chunks: [];
		if { threads > 1 && nSlices >= 4 } then {
			local [Task of LoweredChunk] is tasks: [];
			times nSlices { (Int is si)
				local Array of IrFunction is sFns: sliceFnLists:get(index: si);
				tasks:push(item: spawnLowerWorker(
					scope: scope, mod: mod, sharedLayout: layout, sharedRtOffsets: rt:runtimeOffsets,
					isDynamic: elf:isDynamic, reachable: sFns, sIdx: 0, eIdx: sFns:length(), optLvl: optLevel
				));
			}
			times tasks:length() { (Int is ti)
				chunks:push(item: tasks:get(index: ti):await());
			}
		} else {
			times nSlices { (Int is si)
				local Array of IrFunction is sFns: sliceFnLists:get(index: si);
				local SpecNativeLowerer is worker: ();
				chunks:push(item: worker:lowerRangeChunk(
					mod: mod, sharedLayout: layout, sharedRtOffsets: rt:runtimeOffsets,
					isDynamic: elf:isDynamic, reachable: sFns, sIdx: 0, eIdx: sFns:length(), optLvl: optLevel
				));
			}
		}
		return mergeReachablePendingChunks(
			chunks: chunks, activePaths: activePaths, sliceReach: sliceReach,
			reachable: reachable, fnByName: fnByName, cpuTier: cpuTier
		);
	}

	local Function is collectRelocDepsForMergedChunk(
		LoweredChunk is ch,
		Map of Int is pendingFnToSlice,
		Map of IrFunction is fnByName,
		Array of Boolean is mergedSlice,
		Array of Int is mergeQ,
		Map of Boolean is extraSeen,
		Array of IrFunction is extraFns
	){
		local Function is visitSym: local Function(String is raw){
			local String is sym: stripAt(sym: raw);
			if { pendingFnToSlice:has(key: sym) } then {
				local Int is depSi: pendingFnToSlice:get(key: sym, default: -1);
				if { depSi >= 0 && !mergedSlice:get(index: depSi, default: false) } then {
					mergedSlice:set(index: depSi, item: true);
					mergeQ:add(item: depSi);
				}
			} else if { fnByName:has(key: sym) && !fnOffsets:has(key: sym) && !extraSeen:has(key: sym) } then {
				extraSeen:set(key: sym, value: true);
				extraFns:add(item: fnByName:get(key: sym, default: IrFunction(name: '', retType: IrType:Void)));
			}
		};
		times ch:callRelocs:length() { (Int is ri) visitSym(ch:callRelocs:get(index: ri):name); }
		times ch:fnAddrRelocs:length() { (Int is fi) visitSym(ch:fnAddrRelocs:get(index: fi):name); }
	}

	local Function of Array of IrFunction is mergeReachablePendingChunks(
		[LoweredChunk] is chunks,
		Array of String is activePaths,
		Array of Boolean is sliceReach,
		Array of IrFunction is reachable,
		Map of IrFunction is fnByName,
		Int is cpuTier
	){
		local Int is nSlices: chunks:length();
		local Map of Int is pendingFnToSlice: Map();
		local Array of Boolean is mergedSlice: Array();
		local Array of Int is mergeQ: Array();
		times nSlices { (Int is si)
			local LoweredChunk is ch: chunks:get(index: si);
			if { ch:unsupportedList == '' && ch:unresolvedGlobals == '' } then {
				savedChunkPaths:add(item: activePaths:get(index: si, default: ''));
				savedChunkBlobs:add(item: NativeChunkCodec:encodeChunk(chunk: ch, optLevel: optLevel, cpuTier: cpuTier));
			}
			times ch:fnNames:length() { (Int is fi)
				local String is fnm: ch:fnNames:get(index: fi, default: '');
				if { fnm != '' && !pendingFnToSlice:has(key: fnm) } then {
					pendingFnToSlice:set(key: fnm, value: si);
				}
			}
			local Boolean is initReach: sliceReach:get(index: si, default: false);
			mergedSlice:add(item: initReach);
			if { initReach } then { mergeQ:add(item: si); }
		}
		local Map of Boolean is extraSeen: Map();
		local Array of IrFunction is extraFns: Array();
		local Int is qi: 0;
		while { qi < mergeQ:length() } {
			local LoweredChunk is mch: chunks:get(index: mergeQ:get(index: qi, default: 0));
			mergeLoweredChunk(chunk: mch);
			collectRelocDepsForMergedChunk(
				ch: mch, pendingFnToSlice: pendingFnToSlice, fnByName: fnByName,
				mergedSlice: mergedSlice, mergeQ: mergeQ, extraSeen: extraSeen, extraFns: extraFns
			);
			qi++;
		}
		local Array of IrFunction is remaining: Array();
		times reachable:length() { (Int is ri)
			local IrFunction is fn: reachable:get(index: ri);
			if { !fnOffsets:has(key: fn:name) } then {
				extraSeen:set(key: fn:name, value: true);
				remaining:add(item: fn);
			}
		}
		times extraFns:length() { (Int is ei)
			local IrFunction is efn: extraFns:get(index: ei);
			if { !fnOffsets:has(key: efn:name) } then {
				remaining:add(item: efn);
			}
		}
		return remaining;
	}

	local Function of ByteBuf is buildExecutableCore(
		IrModule is mod,
		X64Features is features,
		Boolean is debugMode,
		String is inputPath,
		Int is optLvl,
		[LoweredChunk] is cachedChunks,
		Function of Void(Array of IrFunction) is lowerAll
	){
		resetState();
		curMod: mod;
		seedNoReturnFns(mod: mod);
		emitDebug: debugMode;
		optLevel: if({ debugMode }, { 0 }, { optLvl });
		local String is entryName: 'main';
		local Array of Boolean is chunkReachable: Array();
		local Array of IrFunction is reachable: layout:collectReachable(
			mod: mod, entryName: entryName, cachedChunks: cachedChunks, chunkReachableOut: chunkReachable
		);
		if { reachable:length() == 0 && mod:entryFunction != '' } then {
			entryName: mod:entryFunction;
			chunkReachable: Array();
			reachable: layout:collectReachable(
				mod: mod, entryName: entryName, cachedChunks: cachedChunks, chunkReachableOut: chunkReachable
			);
		}
		local Boolean is anyChunkReach: false;
		times chunkReachable:length() { (Int is ci)
			if { chunkReachable:get(index: ci, default: false) } then { anyChunkReach: true; }
		}
		if { reachable:length() == 0 && !anyChunkReach } then {
			errorMessage: "specnative: entry function '{{entryName}}' not found in IR module.";
			return ByteBuf();
		}
		local Array of String is extSyms: Array();
		local Array of Boolean is dynFlags: Array([false, false]);
		layout:collectDynamicNeeds(
			mod: mod, reachable: reachable, extSyms: extSyms, dynFlags: dynFlags,
			cachedChunks: cachedChunks, chunkReachable: chunkReachable
		);
		layout:prepareDataSections(
			mod: mod, elf: elf,
			needsDynamic: dynFlags:get(index: 0, default: false),
			needsLibm: dynFlags:get(index: 1, default: false),
			extSyms: extSyms
		);
		layout:prepareFloatConstPool(elf: elf, reachable: reachable);
		local Map of Boolean is usedRtSyms: layout:collectUsedRuntimeSyms(
			reachable: reachable, cachedChunks: cachedChunks, chunkReachable: chunkReachable
		);
		rt:emitAll(
			enc: enc, dataOffs: layout:globalDataOffsets, rodataOffs: layout:stringCstrOffsets,
			features: features, gotOffsets: elf:gotSymOffsets, isDynamic: elf:isDynamic, usedSyms: usedRtSyms
		);
		local Array of IrFunction is allMetaFns: Array();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then { allMetaFns:add(item: fn); }
		}
		layout:prepareMetadata(
			mod: mod, reachable: allMetaFns, cachedChunks: cachedChunks, chunkReachable: chunkReachable
		);
		lowerAll(reachable);
		times cachedChunks:length() { (Int is ci)
			if { chunkReachable:get(index: ci, default: false) } then {
				mergeLoweredChunk(chunk: cachedChunks:get(index: ci));
			}
		}
		if { symDataRelocs:length() > 0 } then {
			resolveSymDataRelocs(baseOff: 0, relocs: symDataRelocs, strPool: chunkStringPool);
		}
		if { unsupportedList != '' } then {
			errorMessage: "specnative: unsupported IR op(s): {{unsupportedList}}.";
			return ByteBuf();
		}
		if { unresolvedGlobals != '' } then {
			errorMessage: "specnative: unresolved global(s): {{unresolvedGlobals}}.";
			return ByteBuf();
		}
		tramps:emitAllocatorTrampolines(
			enc: enc, fnOffsets: fnOffsets, globalDataOffsets: layout:globalDataOffsets,
			stringCstrOffsets: layout:stringCstrOffsets, dataRelocs: dataRelocs, isDynamic: elf:isDynamic
		);
		tramps:emitExternalGotTrampolines(
			enc: enc, elf: elf, extSyms: extSyms, fnOffsets: fnOffsets, dataRelocs: dataRelocs
		);

		local Int is textLen: enc:pos();
		local Int is textVaddr: Elf64Writer:BASE_VADDR + elf:codeOffset();
		local Int is rodataVaddr: Elf64Writer:BASE_VADDR + elf:rodataOffset(textLen: textLen);
		local Int is dataVaddr: Elf64Writer:BASE_VADDR + elf:dataOffset(textLen: textLen);
		if { !patchFinalExecutable(mod: mod, entryName: entryName, textVaddr: textVaddr, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr) } then {
			return ByteBuf();
		}
		isDynamicOutput: elf:isDynamic;
		attachSymbolAndDebugSections(textVaddr: textVaddr, textLen: textLen, inputPath: inputPath);
		return elf:buildExecutable(textBuf: enc:code, entryCodeOffset: rt:startOffset);
	}

	local Function of Boolean is patchFinalExecutable(
		IrModule is mod,
		String is entryName,
		Int is textVaddr,
		Int is rodataVaddr,
		Int is dataVaddr
	){
		elf:patchDynamicTables(rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
		layout:patchStaticStrings(elf: elf, rodataVaddr: rodataVaddr);
		layout:patchRttiPairs(mod: mod, elf: elf, rodataVaddr: rodataVaddr);
		local Function of Int(String) is symResolver: local Function of Int(String is sym){
			return resolveSymVaddr(sym: sym, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);
		};
		layout:patchStructTables(mod: mod, elf: elf, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr, resolveSym: symResolver);
		layout:regs:patchAll(mod: mod, elf: elf, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr, resolveSym: symResolver);
		rt:patchRelocations(enc: enc, textVaddr: textVaddr, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr);

		if { !fnOffsets:has(key: entryName) } then {
			errorMessage: "specnative: entry function '{{entryName}}' not found in IR module.";
			return false;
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
			return false;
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
		return true;
	}

	## Lowers [mod] into a runnable Linux x86-64 ELF64 executable buffer on a single thread.
	Function of ByteBuf is buildExecutable(
		IrModule is mod,
		X64Features is features: (),
		Boolean is debugMode: false,
		String is inputPath: '',
		Int is optLevel: 1
	){
		return buildExecutableCore(
			mod: mod, features: features, debugMode: debugMode, inputPath: inputPath,
			optLvl: optLevel, cachedChunks: [],
			lowerAll: local Function(Array of IrFunction is reachable){
				times reachable:length() { (Int is fi)
					lowerFunction(mod: mod, fn: reachable:get(index: fi));
				}
			}
		);
	}

	## Lowers [mod] into a runnable Linux x86-64 ELF64 executable buffer, lowering reachable
	## functions in parallel across up to [threads] workers in [scope] when `!debugMode`,
	## and reusing/producing per-class `.specnc` native chunks when provided.
	Function of ByteBuf is buildExecutableScoped(
		IrModule is mod,
		X64Features is features: (),
		ThreadScope is scope,
		Int is threads: 1,
		Boolean is debugMode: false,
		String is inputPath: '',
		Int is optLevel: 1,
		Array of String is cachedChunkPaths: Array(),
		Array of String is pendingChunkPaths: Array(),
		[Array of String] is pendingChunkFnNames: []
	){
		local Int is effOpt: if({ debugMode }, { 0 }, { optLevel });
		local [LoweredChunk] is cachedChunks: if({ !debugMode && cachedChunkPaths:length() > 0 }, {
			decodeCachedChunksScoped(
				paths: cachedChunkPaths, optLvl: effOpt, cpuTier: features:staticMask, scope: scope, threads: threads
			)
		}, { [] });
		return buildExecutableCore(
			mod: mod, features: features, debugMode: debugMode, inputPath: inputPath,
			optLvl: effOpt, cachedChunks: cachedChunks,
			lowerAll: local Function(Array of IrFunction is reachable){
				local Array of IrFunction is rem: lowerPendingSlices(
					mod: mod, reachable: reachable, pendingPaths: pendingChunkPaths,
					pendingFnNames: pendingChunkFnNames, scope: scope, threads: threads, cpuTier: features:staticMask
				);
				if { !debugMode && threads > 1 && rem:length() >= 32 } then {
					lowerAllParallel(mod: mod, reachable: rem, scope: scope, threads: threads);
				} else {
					times rem:length() { (Int is fi)
						lowerFunction(mod: mod, fn: rem:get(index: fi));
					}
				}
			}
		);
	}
}
