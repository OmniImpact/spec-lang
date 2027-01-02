#! Package base:plugin:specnative
#! Emits Linux x86-64 `SpecBuf` allocation/destruction, string operations,
#! type-name / boolean formatting, and decimal integer formatting stubs.

Class is LinuxStringStubs{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [AddrReloc, SymReloc, X64Encoder]],
		['base', 'struct', [Array, Map]]
	];

	Int is bufDestroyOff: 0;
	Int is bufAllocOff: 0;

	local Function is emitRelocImm(X64Encoder is enc, Array of AddrReloc is addrRelocs, Int is dst, Int is kind, Int is off){
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: dst), kind: kind, offset: off));
	}

	local Function is emitExtCall(X64Encoder is enc, Array of SymReloc is extCalls, String is name){
		extCalls:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: name));
	}

	local Function is emitSpecBufHelpers(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Array of SymReloc is extCalls
	){
		# spec_buf_destroy(rdi=self) -> free heap data (if != self+36) and cache_key ([self+40] > 0)
		bufDestroyOff: enc:pos();
		runtimeOffsets:set(key: 'spec_buf_destroy', value: bufDestroyOff);
		enc:prologue(frameSize: 16);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bdNull: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bdNoData: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDX, imm: 36);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is bdSbo: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		emitExtCall(enc: enc, extCalls: extCalls, name: '__spec_mem_free');
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RAX);
		# Only heap-backed SpecBufs store a cache_key at [self+40]; SBO buffers store inline chars at [self+36..59].
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 40);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is bdNoCk: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		emitExtCall(enc: enc, extCalls: extCalls, name: '__spec_mem_free');
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeMem(base: X64Encoder:RDI, disp: 40, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: bdNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: bdNoData, targetPos: enc:pos());
		enc:patchRel32(patchPos: bdSbo, targetPos: enc:pos());
		enc:patchRel32(patchPos: bdNoCk, targetPos: enc:pos());
		enc:epilogue();

		# Shared internal helper: __spec_buf_alloc(rdi=len) -> rax=SpecBuf*, rdx=dataPtr (SBO <= 23, heap > 23)
		bufAllocOff: enc:pos();
		enc:prologue(frameSize: 32);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI); # len
		enc:movRI64(dst: X64Encoder:RDI, imm: 64);
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RSI, kind: AddrReloc:CODE, off: bufDestroyOff);
		emitExtCall(enc: enc, extCalls: extCalls, name: 'spec_rt_alloc_acyclic');
		enc:storeRbp(disp: -16, src: X64Encoder:RAX); # buf
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);   # len
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:storeMem(base: X64Encoder:RAX, disp: 24, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 23);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RCX);
		local Int is baHeap: enc:jaRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 36);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 24);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RCX);
		enc:epilogue();
		enc:patchRel32(patchPos: baHeap, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:incR(reg: X64Encoder:RDI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDI); # cap = len + 1
		emitExtCall(enc: enc, extCalls: extCalls, name: '__spec_mem_alloc');
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -24);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RCX);
		enc:epilogue();
	}

	local Function is emitStringOps(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Array of SymReloc is extCalls,
		Int is emptyStrOff
	){
		runtimeOffsets:set(key: '__spec_mem_str_from_bytes', value: enc:pos());
		enc:prologue(frameSize: 32);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is sfbEmp0: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is sfbEmp1: enc:jleRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		local Int is sfbAlloc: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: sfbAlloc, targetPos: bufAllocOff);
		enc:storeRbp(disp: -24, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -16);
		enc:repMovsb();
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:epilogue();
		enc:patchRel32(patchPos: sfbEmp0, targetPos: enc:pos());
		enc:patchRel32(patchPos: sfbEmp1, targetPos: enc:pos());
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: emptyStrOff);
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_string_copy', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is scNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RDI, disp: 8);
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDI, disp: 0);
		local Int is scTail: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: scTail, targetPos: runtimeOffsets:get(key: '__spec_mem_str_from_bytes', default: 0));
		enc:patchRel32(patchPos: scNull, targetPos: enc:pos());
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: emptyStrOff);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_intern_str', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is isNull: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		emitExtCall(enc: enc, extCalls: extCalls, name: 'spec_rt_mark_immortal');
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:epilogue();
		enc:patchRel32(patchPos: isNull, targetPos: enc:pos());
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: emptyStrOff);
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_string_intern', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_cstr_to_str', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		local Int is csLenCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: csLenCall, targetPos: runtimeOffsets:get(key: '__spec_mem_cstr_len', default: 0));
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		local Int is csMkCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: csMkCall, targetPos: runtimeOffsets:get(key: '__spec_mem_str_from_bytes', default: 0));
		enc:storeRbp(disp: -16, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		emitExtCall(enc: enc, extCalls: extCalls, name: 'spec_rt_mark_immortal');
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_string_concat', value: enc:pos());
		enc:prologue(frameSize: 48);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is caZ: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R8, base: X64Encoder:RDI, disp: 8);
		enc:patchRel32(patchPos: caZ, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is cbZ: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R9, base: X64Encoder:RSI, disp: 8);
		enc:patchRel32(patchPos: cbZ, targetPos: enc:pos());
		enc:storeRbp(disp: -24, src: X64Encoder:R8);
		enc:storeRbp(disp: -32, src: X64Encoder:R9);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is ccEmp: enc:jleRel32Placeholder();
		local Int is ccAlloc: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: ccAlloc, targetPos: bufAllocOff);
		enc:storeRbp(disp: -40, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -24);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is ccNoA: enc:jeRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RAX, disp: 0);
		enc:repMovsb();
		enc:patchRel32(patchPos: ccNoA, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RCX, disp: -32);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is ccNoB: enc:jeRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RAX, disp: 0);
		enc:repMovsb();
		enc:patchRel32(patchPos: ccNoB, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -40);
		emitExtCall(enc: enc, extCalls: extCalls, name: 'spec_claim_pool');
		enc:loadRbp(dst: X64Encoder:RAX, disp: -40);
		enc:epilogue();
		enc:patchRel32(patchPos: ccEmp, targetPos: enc:pos());
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: emptyStrOff);
		enc:epilogue();
	}

	local Function is emitStringTypeAndBool(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Array of SymReloc is extCalls,
		Int is emptyStrOff,
		Int is typeStrOff,
		Int is trueStrOff,
		Int is falseStrOff
	){
		runtimeOffsets:set(key: 'spec_to_string_bool', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is tbFalse: enc:jeRel32Placeholder();
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: trueStrOff);
		enc:ret();
		enc:patchRel32(patchPos: tbFalse, targetPos: enc:pos());
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: falseStrOff);
		enc:ret();

		runtimeOffsets:set(key: 'spec_type_name', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 4096);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RCX);
		local Int is tnEmp0: enc:jbeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x53545242);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is tnStr0: enc:jeRel32Placeholder();
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RCX, kind: AddrReloc:CODE, off: bufDestroyOff);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is tnStr1: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is tnEmp1: enc:jeRel32Placeholder();
		extCalls:add(item: SymReloc(patchPos: enc:jmpRel32Placeholder(), name: '__spec_mem_cstr_to_str'));
		enc:patchRel32(patchPos: tnStr0, targetPos: enc:pos());
		enc:patchRel32(patchPos: tnStr1, targetPos: enc:pos());
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: typeStrOff);
		enc:ret();
		enc:patchRel32(patchPos: tnEmp0, targetPos: enc:pos());
		enc:patchRel32(patchPos: tnEmp1, targetPos: enc:pos());
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:RODATA, off: emptyStrOff);
		enc:ret();
	}

	local Function is emitFmtI64(X64Encoder is enc, Map of Int is runtimeOffsets){
		runtimeOffsets:set(key: '__spec_fmt_i64_into', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is fmtZ0: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is fmtPos: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 45);
		enc:storeU8(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:incR(reg: X64Encoder:R8);
		enc:negR(dst: X64Encoder:RAX);
		enc:patchRel32(patchPos: fmtPos, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:R11, imm: 10);
		local Int is fmtDivLoop: enc:pos();
		enc:udivR(src: X64Encoder:R11);
		enc:movRI64(dst: X64Encoder:RCX, imm: 48);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:push(reg: X64Encoder:RDX);
		enc:incR(reg: X64Encoder:R9);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is fmtDivMore: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: fmtDivMore, targetPos: fmtDivLoop);
		local Int is fmtPopLoop: enc:pos();
		enc:pop(reg: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:incR(reg: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:R9, rhs: X64Encoder:R9);
		local Int is fmtPopMore: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: fmtPopMore, targetPos: fmtPopLoop);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R8);
		enc:subRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();
		enc:patchRel32(patchPos: fmtZ0, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}

	## Emits `SpecBuf` helpers, string operations, type/bool stringifiers, and integer formatting into [enc].
	Function is emitAll(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Array of SymReloc is extCalls,
		Int is emptyStrOff,
		Int is typeStrOff,
		Int is trueStrOff,
		Int is falseStrOff
	){
		emitSpecBufHelpers(enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs, extCalls: extCalls);
		emitStringOps(enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs, extCalls: extCalls, emptyStrOff: emptyStrOff);
		emitStringTypeAndBool(
			enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs, extCalls: extCalls,
			emptyStrOff: emptyStrOff, typeStrOff: typeStrOff, trueStrOff: trueStrOff, falseStrOff: falseStrOff
		);
		emitFmtI64(enc: enc, runtimeOffsets: runtimeOffsets);
	}
}
