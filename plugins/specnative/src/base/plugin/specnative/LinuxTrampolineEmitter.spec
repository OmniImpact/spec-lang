#! Package base:plugin:specnative
#! Emits self-null allocator/pool/interning trampolines, leaf ST/MT ARC
#! retain/release fast-path trampolines, and dynamic ELF64 GOT jump stubs.

Class is LinuxTrampolineEmitter{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [AddrReloc, Elf64Writer, X64Encoder]],
		['base', 'struct', [Array, Map]]
	];

	local Function is emitDataReloc(
		X64Encoder is enc,
		Array of AddrReloc is dataRelocs,
		Int is dstReg,
		Int is kind,
		Int is off
	){
		dataRelocs:add(item: AddrReloc(patchPos: enc:leaRipRel32Placeholder(dst: dstReg), kind: kind, offset: off));
	}

	local Function of Int is emitSelfNull0(X64Encoder is enc, Map of Int is fnOffsets, String is targetFn){
		local Int is off: enc:pos();
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jp: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jp, targetPos: fnOffsets:get(key: targetFn, default: 0));
		return off;
	}

	local Function of Int is emitSelfNull1(X64Encoder is enc, Map of Int is fnOffsets, String is targetFn){
		local Int is off: enc:pos();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jp: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jp, targetPos: fnOffsets:get(key: targetFn, default: 0));
		return off;
	}

	local Function of Int is emitSelfNull2(X64Encoder is enc, Map of Int is fnOffsets, String is targetFn){
		local Int is off: enc:pos();
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jp: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jp, targetPos: fnOffsets:get(key: targetFn, default: 0));
		return off;
	}

	local Function of Int is emitArcRetain(
		X64Encoder is enc,
		Map of Int is fnOffsets,
		Map of Int is globalDataOffsets,
		Array of AddrReloc is dataRelocs
	){
		local Int is off: enc:pos();
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is retZero: enc:jeRel32Placeholder();
		enc:leaMem(dst: X64Encoder:R10, base: X64Encoder:RDI, disp: -16);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 8);
		enc:movRI64(dst: X64Encoder:R11, imm: 73083690742142);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		local Int is slowFreed: enc:jeRel32Placeholder();
		emitDataReloc(
			enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:R11,
			kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__active_threads__', default: 0)
		);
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
		emitDataReloc(
			enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:R11,
			kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__arc_prune_state__', default: 0)
		);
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
		emitDataReloc(
			enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:R11,
			kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__arc_prune_state__', default: 0)
		);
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
			emitDataReloc(
				enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:RSI,
				kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__arc_prune_state__', default: 0)
			);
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

	local Function of Int is emitArcRelease(
		X64Encoder is enc,
		Map of Int is fnOffsets,
		Map of Int is globalDataOffsets,
		Array of AddrReloc is dataRelocs
	){
		local Boolean is hasPrune: fnOffsets:has(key: 'Arc_addPossibleRoot');
		local Int is off: enc:pos();
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is retNull: enc:jeRel32Placeholder();
		enc:leaMem(dst: X64Encoder:R10, base: X64Encoder:RDI, disp: -16);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 8);
		enc:movRI64(dst: X64Encoder:R11, imm: 73083690742142);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		local Int is slowFreed: enc:jeRel32Placeholder();
		emitDataReloc(
			enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:R11,
			kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__active_threads__', default: 0)
		);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R11, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is slowMt: enc:jneRel32Placeholder();
		# Single-threaded leaf fast path
		local Boolean is hasDtor: fnOffsets:has(key: 'Arc_destroyObj');
		enc:leaMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 4);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R11);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 1);
		local Int is retImmortal: enc:jneRel32Placeholder();
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R10);
		local Int is slowDestroy: -1;
		local Int is stDestroy: -1;
		if { hasDtor } then {
			enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
			slowDestroy: enc:jeRel32Placeholder();
			enc:aluRI32(dst: X64Encoder:RCX, subOp: 5, imm: 1);
			enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RCX);
			stDestroy: enc:jeRel32Placeholder();
		} else {
			enc:aluRI32(dst: X64Encoder:RCX, subOp: 7, imm: 1);
			slowDestroy: enc:jbeRel32Placeholder();
			enc:aluRI32(dst: X64Encoder:RCX, subOp: 5, imm: 1);
			enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RCX);
		}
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
		if { hasDtor } then {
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
			enc:patchRel32(patchPos: stDestroy, targetPos: enc:pos());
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

	local Function of Int is emitClaimPool(
		X64Encoder is enc,
		Map of Int is fnOffsets,
		Map of Int is globalDataOffsets,
		Array of AddrReloc is dataRelocs,
		Boolean is isDynamic
	){
		local Int is tlsBase: if({ isDynamic }, { -256 }, { 0 });
		local Int is off: enc:pos();
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is retZero: enc:jeRel32Placeholder();
		enc:fsLoadMem(dst: X64Encoder:RAX, disp: tlsBase + 32);
		enc:fsLoadMem(dst: X64Encoder:RCX, disp: tlsBase + 40);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is slowClaim: enc:jgeRel32Placeholder();
		enc:fsLoadMem(dst: X64Encoder:R10, disp: tlsBase + 24);
		enc:storeMemSib(base: X64Encoder:R10, index: X64Encoder:RAX, scaleBits: 3, disp: 0, src: X64Encoder:RDI);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 0, imm: 1);
		enc:fsStoreMem(disp: tlsBase + 32, src: X64Encoder:RAX);
		emitDataReloc(
			enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:R11,
			kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__active_threads__', default: 0)
		);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R11, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is retSt: enc:jeRel32Placeholder();
		emitDataReloc(
			enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:R11,
			kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__arc_prune_state__', default: 0)
		);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R11, disp: 56);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is retNotPruning: enc:jeRel32Placeholder();
		enc:leaMem(dst: X64Encoder:R10, base: X64Encoder:RDI, disp: -12);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:R10);
		enc:aluRI32(dst: X64Encoder:RAX, subOp: 4, imm: 17);
		local Int is retSkipRescue: enc:jneRel32Placeholder();
		if { fnOffsets:has(key: 'Arc_recordPruneRescue') } then {
			enc:prologue(frameSize: 16);
			enc:storeRbp(disp: -8, src: X64Encoder:RDI);
			enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RDI);
			enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:R11);
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			local Int is callRescue: enc:callRel32Placeholder();
			enc:patchRel32(patchPos: callRescue, targetPos: fnOffsets:get(key: 'Arc_recordPruneRescue', default: 0));
			enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
			enc:epilogue();
		} else {
			enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
			enc:ret();
		}
		enc:patchRel32(patchPos: retSt, targetPos: enc:pos());
		enc:patchRel32(patchPos: retNotPruning, targetPos: enc:pos());
		enc:patchRel32(patchPos: retSkipRescue, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();
		enc:patchRel32(patchPos: retZero, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
		enc:patchRel32(patchPos: slowClaim, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		local Int is jpClaim: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: jpClaim, targetPos: fnOffsets:get(key: 'Pool_claimPool', default: 0));
		return off;
	}

	## Routes heap, ARC, pool, and interning symbols to the pure-Spec `sysinternal` floor when present.
	Function is emitAllocatorTrampolines(
		X64Encoder is enc,
		Map of Int is fnOffsets,
		Map of Int is globalDataOffsets,
		Map of Int is stringCstrOffsets,
		Array of AddrReloc is dataRelocs,
		Boolean is isDynamic: false
	){
		if { fnOffsets:has(key: 'Heap_allocMem') && fnOffsets:has(key: 'Heap_freeMem') && fnOffsets:has(key: 'Heap_reallocMem') } then {
			local Int is malOff: emitSelfNull1(enc: enc, fnOffsets: fnOffsets, targetFn: 'Heap_allocMem');
			fnOffsets:set(key: 'malloc', value: malOff);
			fnOffsets:set(key: '__spec_mem_alloc', value: malOff);
			local Int is freeOff: emitSelfNull1(enc: enc, fnOffsets: fnOffsets, targetFn: 'Heap_freeMem');
			fnOffsets:set(key: 'free', value: freeOff);
			fnOffsets:set(key: '__spec_mem_free', value: freeOff);
			fnOffsets:set(key: '__spec_mem_realloc', value: emitSelfNull2(enc: enc, fnOffsets: fnOffsets, targetFn: 'Heap_reallocMem'));
		}
		if { fnOffsets:has(key: 'Arc_allocObj') && fnOffsets:has(key: 'Arc_allocObjAcyclic') && fnOffsets:has(key: 'Arc_retain') && fnOffsets:has(key: 'Arc_release') } then {
			local Int is aoOff: emitSelfNull2(enc: enc, fnOffsets: fnOffsets, targetFn: 'Arc_allocObj');
			fnOffsets:set(key: 'spec_alloc_obj', value: aoOff);
			fnOffsets:set(key: 'spec_rt_alloc', value: aoOff);
			fnOffsets:set(key: 'spec_rt_alloc_acyclic', value: emitSelfNull2(enc: enc, fnOffsets: fnOffsets, targetFn: 'Arc_allocObjAcyclic'));
			local Int is retOff: emitArcRetain(
				enc: enc, fnOffsets: fnOffsets, globalDataOffsets: globalDataOffsets, dataRelocs: dataRelocs
			);
			fnOffsets:set(key: 'spec_rt_retain', value: retOff);
			fnOffsets:set(key: 'spec_arc_retain', value: retOff);
			fnOffsets:set(key: '__spec_mem_retain_addr', value: retOff);
			local Int is relOff: emitArcRelease(
				enc: enc, fnOffsets: fnOffsets, globalDataOffsets: globalDataOffsets, dataRelocs: dataRelocs
			);
			fnOffsets:set(key: 'spec_rt_release', value: relOff);
			fnOffsets:set(key: 'spec_arc_release', value: relOff);
			fnOffsets:set(key: '__spec_mem_release_addr', value: relOff);
		}
		local Boolean is hasPool: fnOffsets:has(key: 'Pool_poolFrame') && fnOffsets:has(key: 'Pool_poolReleaseTo')
			&& fnOffsets:has(key: 'Pool_releaseToTransferring') && fnOffsets:has(key: 'Pool_claimPool');
		if { hasPool } then {
			fnOffsets:set(key: 'spec_pool_frame', value: emitSelfNull0(enc: enc, fnOffsets: fnOffsets, targetFn: 'Pool_poolFrame'));
			fnOffsets:set(key: 'spec_pool_release_to', value: emitSelfNull1(enc: enc, fnOffsets: fnOffsets, targetFn: 'Pool_poolReleaseTo'));
			fnOffsets:set(key: 'spec_pool_release_to_transfer', value: emitSelfNull2(enc: enc, fnOffsets: fnOffsets, targetFn: 'Pool_releaseToTransferring'));
			local Int is cpOff: emitClaimPool(
				enc: enc, fnOffsets: fnOffsets, globalDataOffsets: globalDataOffsets,
				dataRelocs: dataRelocs, isDynamic: isDynamic
			);
			fnOffsets:set(key: 'spec_claim_pool', value: cpOff);
			fnOffsets:set(key: '__spec_mem_claim_pool_addr', value: cpOff);
		}
		if { fnOffsets:has(key: 'Pool_threadCleanup') } then {
			fnOffsets:set(key: 'spec_pool_thread_cleanup', value: emitSelfNull0(enc: enc, fnOffsets: fnOffsets, targetFn: 'Pool_threadCleanup'));
		}
		if { fnOffsets:has(key: 'Intern_internCstr') } then {
			local Int is intOff: enc:pos();
			enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
			local Int is intNull: enc:jeRel32Placeholder();
			enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 8);
			enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
			enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
			local Int is intEmptyLen: enc:jleRel32Placeholder();
			enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RDI, disp: 0);
			enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
			local Int is intNoData: enc:jeRel32Placeholder();
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			emitDataReloc(
				enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:RDX,
				kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__intern_state__', default: 0)
			);
			local Int is jpInt: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: jpInt, targetPos: fnOffsets:get(key: 'Intern_internCstr', default: 0));
			enc:patchRel32(patchPos: intNull, targetPos: enc:pos());
			enc:patchRel32(patchPos: intEmptyLen, targetPos: enc:pos());
			enc:patchRel32(patchPos: intNoData, targetPos: enc:pos());
			emitDataReloc(
				enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:RAX,
				kind: AddrReloc:RODATA, off: stringCstrOffsets:get(key: '__empty_hdr__', default: 0)
			);
			enc:ret();
			fnOffsets:set(key: '__spec_mem_intern_str', value: intOff);

			local Int is cstrIntOff: enc:pos();
			enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
			local Int is ciNull: enc:jeRel32Placeholder();
			enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
			enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
			emitDataReloc(
				enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:RDX,
				kind: AddrReloc:DATA, off: globalDataOffsets:get(key: '__intern_state__', default: 0)
			);
			local Int is jpCi: enc:jmpRel32Placeholder();
			enc:patchRel32(patchPos: jpCi, targetPos: fnOffsets:get(key: 'Intern_internCstr', default: 0));
			enc:patchRel32(patchPos: ciNull, targetPos: enc:pos());
			emitDataReloc(
				enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:RAX,
				kind: AddrReloc:RODATA, off: stringCstrOffsets:get(key: '__empty_hdr__', default: 0)
			);
			enc:ret();
			fnOffsets:set(key: 'spec_string_intern', value: cstrIntOff);
			fnOffsets:set(key: '__spec_mem_cstr_to_str', value: cstrIntOff);
		}
	}

	## Emits GOT indirect-jump trampolines for dynamically imported external symbols.
	Function is emitExternalGotTrampolines(
		X64Encoder is enc,
		Elf64Writer is elf,
		Map of Int is fnOffsets,
		Array of AddrReloc is dataRelocs,
		Array of String is extSyms
	){
		times extSyms:length() { (Int is ei)
			local String is sym: extSyms:get(index: ei, default: '');
			if { sym != '' && !fnOffsets:has(key: sym) && elf:gotSymOffsets:has(key: sym) } then {
				fnOffsets:set(key: sym, value: enc:pos());
				emitDataReloc(
					enc: enc, dataRelocs: dataRelocs, dstReg: X64Encoder:R10,
					kind: AddrReloc:DATA, off: elf:gotSymOffsets:get(key: sym, default: 0)
				);
				enc:loadMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 0);
				enc:jmpR(reg: X64Encoder:R11);
			}
		}
	}
}
