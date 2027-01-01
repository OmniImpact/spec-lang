#! Package base:plugin:specnative
#! Tiered Linux x86-64 pixel span kernels (`spec_simd_fill_span_i32`, `blend_span_const_argb`,
#! `blend_span_alpha_cov`, `blit_span_src_over`) with AVX-512 (`v4`) -> AVX2 (`v3`) -> SSE2 (`v1`) fill
#! and exact `div255` ARGB blending matching `LlvmRuntimePrelude`.

Class is LinuxSpanStubs{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [AddrReloc, X64Encoder, X64Features]],
		['base', 'struct', [Array, Map]]
	];

	local X64Encoder is enc: ();
	local Map of Int is runtimeOffsets: Map();
	local Array of AddrReloc is addrRelocs: Array();
	local X64Features is features: ();
	local Int is cpuFeaturesOff: 0;
	local Int is fillSpanOff: 0;

	local Function of Int is emitFeatureGuard(Int is needBits){
		if { !features:useRuntimeDispatch } then { return -1; }
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: X64Encoder:R10), kind: AddrReloc:DATA, offset: cpuFeaturesOff));
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:R11, imm: needBits);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:R11);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		return enc:jneRel32Placeholder();
	}

	## Emits `RAX = ((RAX + 128) + ((RAX + 128) >> 8)) >> 8` (exact `/ 255` rounded to nearest; clobbers RCX, R11).
	local Function is emitDiv255Rax(){
		enc:movRI64(dst: X64Encoder:RCX, imm: 128);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 8);
		enc:shiftCl(dst: X64Encoder:R11, subOp: 5);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R11);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
	}

	## Emits `spec_simd_fill_span_i32(rdi=dst, rsi=count, rdx=argb)` with v4 (16px) -> v3 (8px) -> v1 (4px) -> 1px tail.
	local Function is emitFillSpan(){
		fillSpanOff: enc:pos();
		runtimeOffsets:set(key: 'spec_simd_fill_span_i32', value: fillSpanOff);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is fsNull: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is fsEmpty: enc:jleRel32Placeholder();

		if { features:allowsRuntime(bits: X64Features:AVX512F) } then {
			enc:movRI64(dst: X64Encoder:R8, imm: 16);
			enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:R8);
			local Int is sm512: enc:jbRel32Placeholder();
			local Int is no512: emitFeatureGuard(needBits: X64Features:AVX512F);
			enc:movdXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RDX);
			enc:vpbroadcastd512(dstZmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
			enc:movRI64(dst: X64Encoder:R9, imm: 64);
			local Int is lp512: enc:pos();
			enc:vmovdqu32StoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM0);
			enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
			enc:subRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
			enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:R8);
			local Int is bk512: enc:jaeRel32Placeholder();
			enc:patchRel32(patchPos: bk512, targetPos: lp512);
			enc:vzeroupper();
			if { no512 >= 0 } then { enc:patchRel32(patchPos: no512, targetPos: enc:pos()); }
			enc:patchRel32(patchPos: sm512, targetPos: enc:pos());
		}
		if { features:allowsRuntime(bits: X64Features:AVX | X64Features:AVX2) } then {
			enc:movRI64(dst: X64Encoder:R8, imm: 8);
			enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:R8);
			local Int is sm256: enc:jbRel32Placeholder();
			local Int is no256: emitFeatureGuard(needBits: X64Features:AVX | X64Features:AVX2);
			enc:movdXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RDX);
			enc:vpbroadcastd256(dstYmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
			enc:movRI64(dst: X64Encoder:R9, imm: 32);
			local Int is lp256: enc:pos();
			enc:vmovdquStoreMem(base: X64Encoder:RDI, ymm: X64Encoder:XMM0);
			enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
			enc:subRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
			enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:R8);
			local Int is bk256: enc:jaeRel32Placeholder();
			enc:patchRel32(patchPos: bk256, targetPos: lp256);
			enc:vzeroupper();
			if { no256 >= 0 } then { enc:patchRel32(patchPos: no256, targetPos: enc:pos()); }
			enc:patchRel32(patchPos: sm256, targetPos: enc:pos());
		}
		# SSE2 4-pixel loop
		enc:movRI64(dst: X64Encoder:R8, imm: 4);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:R8);
		local Int is sm128: enc:jbRel32Placeholder();
		enc:movdXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RDX);
		enc:pshufd(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0, imm8: 0);
		enc:movRI64(dst: X64Encoder:R9, imm: 16);
		local Int is lp128: enc:pos();
		enc:movdquStoreMem(base: X64Encoder:RDI, xmm: X64Encoder:XMM0);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
		enc:subRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:R8);
		local Int is bk128: enc:jaeRel32Placeholder();
		enc:patchRel32(patchPos: bk128, targetPos: lp128);
		enc:patchRel32(patchPos: sm128, targetPos: enc:pos());
		# Scalar tail
		enc:movRI64(dst: X64Encoder:R8, imm: 1);
		enc:movRI64(dst: X64Encoder:R9, imm: 4);
		local Int is lpTail: enc:pos();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is doneTail: enc:jleRel32Placeholder();
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
		enc:subRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
		local Int is bkTail: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: bkTail, targetPos: lpTail);
		enc:patchRel32(patchPos: doneTail, targetPos: enc:pos());
		enc:patchRel32(patchPos: fsNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: fsEmpty, targetPos: enc:pos());
		enc:ret();
	}

	## Internal helper: blends one pixel at `[rdi]` with `esi=argb`, `edx=effA (1..254)` -> stores updated ARGB at `[rdi]`.
	local Function of Int is emitBlendOnePixelHelper(){
		local Int is off: enc:pos();
		enc:prologue(frameSize: 48);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RAX, imm: 255);
		enc:subRR(dst: X64Encoder:RAX, src: X64Encoder:RDX);
		enc:storeRbp(disp: -32, src: X64Encoder:RAX); # invA
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:storeRbp(disp: -40, src: X64Encoder:RAX); # dstPx
		# Channel loop: shift = 0 (B), 8 (G), 16 (R), 24 (A); accumulate result in R10
		enc:xorRR(dst: X64Encoder:R10, src: X64Encoder:R10);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		local Int is chLoop: enc:pos();
		enc:movRI64(dst: X64Encoder:RCX, imm: 24);
		enc:cmpRR(lhs: X64Encoder:R8, rhs: X64Encoder:RCX);
		local Int is isAlpha: enc:jeRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -24);
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		local Int is haveSrcTerm: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: isAlpha, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: haveSrcTerm, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -40);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -32);
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		emitDiv255Rax();
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 4);
		enc:orRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 8);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 32);
		enc:cmpRR(lhs: X64Encoder:R8, rhs: X64Encoder:RCX);
		local Int is chBack: enc:jbRel32Placeholder();
		enc:patchRel32(patchPos: chBack, targetPos: chLoop);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:R10);
		enc:epilogue();
		return off;
	}

	local Function is emitBlendConstSpan(Int is blendPxOff){
		# spec_simd_blend_span_const_argb(rdi=dst, rsi=count, rdx=argb)
		runtimeOffsets:set(key: 'spec_simd_blend_span_const_argb', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bcN: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is bcZ: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 24);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bcZeroA: enc:jeRel32Placeholder();
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is bcOpaque: enc:jaeRel32Placeholder();
		enc:prologue(frameSize: 32);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		enc:storeRbp(disp: -32, src: X64Encoder:RAX);
		local Int is bcLp: enc:pos();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bcEnd: enc:jleRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -24);
		enc:loadRbp(dst: X64Encoder:RDX, disp: -32);
		local Int is bcCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: bcCall, targetPos: blendPxOff);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 4);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -16, src: X64Encoder:RAX);
		local Int is bcBk: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: bcBk, targetPos: bcLp);
		enc:patchRel32(patchPos: bcEnd, targetPos: enc:pos());
		enc:epilogue();
		enc:patchRel32(patchPos: bcOpaque, targetPos: fillSpanOff);
		enc:patchRel32(patchPos: bcN, targetPos: enc:pos());
		enc:patchRel32(patchPos: bcZ, targetPos: enc:pos());
		enc:patchRel32(patchPos: bcZeroA, targetPos: enc:pos());
		enc:ret();
	}

	local Function is emitBlendAlphaCovSpan(Int is blendPxOff){
		# spec_simd_blend_span_alpha_cov(rdi=dst, rsi=covPtr (double*), rdx=count, rcx=argb)
		runtimeOffsets:set(key: 'spec_simd_blend_span_alpha_cov', value: enc:pos());
		enc:prologue(frameSize: 48);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is acN0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is acN1: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		enc:storeRbp(disp: -32, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 24);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is acZeroBase: enc:jeRel32Placeholder();
		enc:cvtsi2sd(dstXmm: X64Encoder:XMM0, srcGp: X64Encoder:RAX);
		enc:movsdStoreRbp(disp: -40, xmm: X64Encoder:XMM0); # baseAF
		local Int is acLp: enc:pos();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is acEnd: enc:jleRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:R8, disp: -16);
		enc:movsdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:R8, disp: 0);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
		enc:ucomisd(lhsXmm: X64Encoder:XMM0, rhsXmm: X64Encoder:XMM1);
		local Int is acSkip0: enc:jbeRel32Placeholder();
		local Int is acSkipNan: enc:jpRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 0x3FF0000000000000);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x5D, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:movsdLoadRbp(xmm: X64Encoder:XMM1, disp: -40);
		enc:sseScalarOp(prefix: 0xF2, op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 0x3FE0000000000000);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:cvttsd2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is acSkip: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is acOpq: enc:jaeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -32);
		local Int is acCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: acCall, targetPos: blendPxOff);
		local Int is acNext: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: acOpq, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -32);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0xFF000000);
		enc:orRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: acSkip0, targetPos: enc:pos());
		enc:patchRel32(patchPos: acSkipNan, targetPos: enc:pos());
		enc:patchRel32(patchPos: acSkip, targetPos: enc:pos());
		enc:patchRel32(patchPos: acNext, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 4);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:movRI64(dst: X64Encoder:RCX, imm: 8);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -16, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -24, src: X64Encoder:RAX);
		local Int is acBk: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: acBk, targetPos: acLp);
		enc:patchRel32(patchPos: acEnd, targetPos: enc:pos());
		enc:patchRel32(patchPos: acZeroBase, targetPos: enc:pos());
		enc:patchRel32(patchPos: acN0, targetPos: enc:pos());
		enc:patchRel32(patchPos: acN1, targetPos: enc:pos());
		enc:epilogue();
	}

	local Function is emitBlitSrcOver(){
		# spec_simd_blit_span_src_over(rdi=dst, rsi=src, rdx=count) (premultiplied saturating add)
		runtimeOffsets:set(key: 'spec_simd_blit_span_src_over', value: enc:pos());
		enc:prologue(frameSize: 48);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is blN0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is blN1: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		local Int is blLp: enc:pos();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is blEnd: enc:jleRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RSI, disp: -16);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RSI);
		enc:storeRbp(disp: -32, src: X64Encoder:RAX); # sv
		enc:movRI64(dst: X64Encoder:RCX, imm: 24);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is blSkip: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is blOpq: enc:jaeRel32Placeholder();
		# invA = 255 - sa -> [rbp-40]
		enc:subRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);
		enc:storeRbp(disp: -40, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:storeRbp(disp: -48, src: X64Encoder:RAX); # dv
		enc:xorRR(dst: X64Encoder:R10, src: X64Encoder:R10);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		local Int is bCh: enc:pos();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -48);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -40);
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		emitDiv255Rax();
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -32);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 5);
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is bSatOk: enc:jbeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: bSatOk, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 4);
		enc:orRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 8);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 32);
		enc:cmpRR(lhs: X64Encoder:R8, rhs: X64Encoder:RCX);
		local Int is bChBk: enc:jbRel32Placeholder();
		enc:patchRel32(patchPos: bChBk, targetPos: bCh);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:R10);
		local Int is blNext: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: blOpq, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -32);
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: blSkip, targetPos: enc:pos());
		enc:patchRel32(patchPos: blNext, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 4);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -16, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -24, src: X64Encoder:RAX);
		local Int is blBk: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: blBk, targetPos: blLp);
		enc:patchRel32(patchPos: blEnd, targetPos: enc:pos());
		enc:patchRel32(patchPos: blN0, targetPos: enc:pos());
		enc:patchRel32(patchPos: blN1, targetPos: enc:pos());
		enc:epilogue();
	}

	## Emits all 4 pixel span kernels (`fill_span_i32`, `blend_span_const_argb`, `blend_span_alpha_cov`, `blit_span_src_over`).
	Function is emitAll(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		X64Features is features,
		Int is cpuFeaturesOff
	){
		:enc: enc;
		:runtimeOffsets: runtimeOffsets;
		:addrRelocs: addrRelocs;
		:features: features;
		:cpuFeaturesOff: cpuFeaturesOff;
		emitFillSpan();
		local Int is blendPxOff: emitBlendOnePixelHelper();
		emitBlendConstSpan(blendPxOff: blendPxOff);
		emitBlendAlphaCovSpan(blendPxOff: blendPxOff);
		emitBlitSrcOver();
	}
}
