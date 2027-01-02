#! Package base:plugin:specnative
#! Tiered Linux x86-64 arbitrary-length stride-1 `f64` SIMD span kernels
#! (`spec_simd_span_f64_*`): AVX-512F (8x f64) -> AVX2+FMA3 (4x f64) -> SSE2 (2x f64) -> scalar tail.

Class is LinuxF64SpanStubs{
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

	local Function of Int is emitFeatureGuard(Int is needBits){
		if { !features:useRuntimeDispatch } then { return -1; }
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: X64Encoder:R10), kind: AddrReloc:DATA, offset: cpuFeaturesOff));
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:R11, imm: needBits);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:R11);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		return enc:jneRel32Placeholder();
	}

	## Emits a tiered count loop: v4 (8/iter) -> v3 (4/iter) -> v1 (2/iter) -> scalar tail (1).
	## [cntReg] holds remaining elements; callbacks advance pointer regs by 64/32/16/8 bytes.
	local Function is emitTieredSpanLoop(
		Int is cntReg,
		Function is prepV4,
		Function is stepV4,
		Function is endV4,
		Function is prepV3,
		Function is stepV3,
		Function is endV3,
		Function is prepV1,
		Function is stepV1,
		Function is stepScalar
	){
		enc:testRR(lhs: cntReg, rhs: cntReg);
		local Int is doneEmpty: enc:jleRel32Placeholder();

		local Int is needV3: X64Features:AVX | X64Features:AVX2 | X64Features:FMA3;
		if { features:allowsRuntime(bits: X64Features:AVX512F) } then {
			enc:aluRI32(dst: cntReg, subOp: 7, imm: 8);
			local Int is skipV4: enc:jlRel32Placeholder();
			local Int is noV4: emitFeatureGuard(needBits: X64Features:AVX512F);
			prepV4();
			local Int is loopV4: enc:pos();
			stepV4();
			enc:aluRI32(dst: cntReg, subOp: 5, imm: 8);
			enc:aluRI32(dst: cntReg, subOp: 7, imm: 8);
			enc:patchRel32(patchPos: enc:jgeRel32Placeholder(), targetPos: loopV4);
			endV4();
			enc:vzeroupper();
			if { noV4 >= 0 } then { enc:patchRel32(patchPos: noV4, targetPos: enc:pos()); }
			enc:patchRel32(patchPos: skipV4, targetPos: enc:pos());
		}

		if { features:allowsRuntime(bits: needV3) } then {
			enc:aluRI32(dst: cntReg, subOp: 7, imm: 4);
			local Int is skipV3: enc:jlRel32Placeholder();
			local Int is noV3: emitFeatureGuard(needBits: needV3);
			prepV3();
			local Int is loopV3: enc:pos();
			stepV3();
			enc:aluRI32(dst: cntReg, subOp: 5, imm: 4);
			enc:aluRI32(dst: cntReg, subOp: 7, imm: 4);
			enc:patchRel32(patchPos: enc:jgeRel32Placeholder(), targetPos: loopV3);
			endV3();
			enc:vzeroupper();
			if { noV3 >= 0 } then { enc:patchRel32(patchPos: noV3, targetPos: enc:pos()); }
			enc:patchRel32(patchPos: skipV3, targetPos: enc:pos());
		}

		enc:aluRI32(dst: cntReg, subOp: 7, imm: 2);
		local Int is skipV1: enc:jlRel32Placeholder();
		prepV1();
		local Int is loopV1: enc:pos();
		stepV1();
		enc:aluRI32(dst: cntReg, subOp: 5, imm: 2);
		enc:aluRI32(dst: cntReg, subOp: 7, imm: 2);
		enc:patchRel32(patchPos: enc:jgeRel32Placeholder(), targetPos: loopV1);
		enc:patchRel32(patchPos: skipV1, targetPos: enc:pos());

		enc:testRR(lhs: cntReg, rhs: cntReg);
		local Int is skipTail: enc:jleRel32Placeholder();
		stepScalar();
		enc:patchRel32(patchPos: skipTail, targetPos: enc:pos());
		enc:patchRel32(patchPos: doneEmpty, targetPos: enc:pos());
	}

	local Function is emitHaddXmm0ToXmm7(){
		enc:movhlpsRR(dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
		enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM7, srcXmm: X64Encoder:XMM0);
	}

	local Function is emitSpanFill(){
		# spec_simd_span_f64_fill(rdi=dst, rsi=count, xmm0=val)
		runtimeOffsets:set(key: 'spec_simd_span_f64_fill', value: enc:pos());
		emitTieredSpanLoop(
			cntReg: X64Encoder:RSI,
			prepV4: { enc:vbroadcastsd512(dstZmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0); },
			stepV4: {
				enc:vmovupdStoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 64);
			},
			endV4: {},
			prepV3: { enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0); },
			stepV3: {
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 32);
			},
			endV3: {},
			prepV1: {
				enc:movsdRR(dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:unpcklpdRR(dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM1);
			},
			stepV1: {
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 16);
			},
			stepScalar: {
				enc:movsdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
			}
		);
		enc:ret();
	}

	local Function is emitSpanBinary(String is name, Int is op){
		# spec_simd_span_f64_{add|sub|mul}(rdi=dst, rsi=a, rdx=b, rcx=count)
		runtimeOffsets:set(key: name, value: enc:pos());
		emitTieredSpanLoop(
			cntReg: X64Encoder:RCX,
			prepV4: {},
			stepV4: {
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM0, base: X64Encoder:RSI);
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM1, base: X64Encoder:RDX);
				enc:evexPdOp512(op: op, dstZmm: X64Encoder:XMM0, src1Zmm: X64Encoder:XMM0, src2Zmm: X64Encoder:XMM1);
				enc:vmovupdStoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM0);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 64);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 64);
				enc:aluRI32(dst: X64Encoder:RDX, subOp: 0, imm: 64);
			},
			endV4: {},
			prepV3: {},
			stepV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 0);
				enc:vexPdOp256(op: op, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 32);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 32);
				enc:aluRI32(dst: X64Encoder:RDX, subOp: 0, imm: 32);
			},
			endV3: {},
			prepV1: {},
			stepV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 0);
				enc:ssePackedPdOp(op: op, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 16);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 16);
				enc:aluRI32(dst: X64Encoder:RDX, subOp: 0, imm: 16);
			},
			stepScalar: {
				enc:movsdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:movsdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 0);
				enc:sseScalarOp(prefix: 0xF2, op: op, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:movsdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
			}
		);
		enc:ret();
	}

	local Function is emitSpanScaleAndAxpy(){
		# spec_simd_span_f64_scale(rdi=dst, rsi=a, rdx=count, xmm0=scalar)
		runtimeOffsets:set(key: 'spec_simd_span_f64_scale', value: enc:pos());
		emitTieredSpanLoop(
			cntReg: X64Encoder:RDX,
			prepV4: { enc:vbroadcastsd512(dstZmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM0); },
			stepV4: {
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM1, base: X64Encoder:RSI);
				enc:evexPdOp512(op: 0x59, dstZmm: X64Encoder:XMM1, src1Zmm: X64Encoder:XMM1, src2Zmm: X64Encoder:XMM2);
				enc:vmovupdStoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 64);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 64);
			},
			endV4: {},
			prepV3: { enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM0); },
			stepV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:vexPdOp256(op: 0x59, dstYmm: X64Encoder:XMM1, src1Ymm: X64Encoder:XMM1, src2Ymm: X64Encoder:XMM2);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 32);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 32);
			},
			endV3: {},
			prepV1: {
				enc:movsdRR(dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM0);
				enc:unpcklpdRR(dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM2);
			},
			stepV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM2);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 16);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 16);
			},
			stepScalar: {
				enc:movsdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:sseScalarOp(prefix: 0xF2, op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:movsdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM1);
			}
		);
		enc:ret();

		# spec_simd_span_f64_axpy(rdi=dst, rsi=a, rdx=b, rcx=count, xmm0=scalar) -> dst[i] = a[i]*scalar + b[i]
		runtimeOffsets:set(key: 'spec_simd_span_f64_axpy', value: enc:pos());
		emitTieredSpanLoop(
			cntReg: X64Encoder:RCX,
			prepV4: { enc:vbroadcastsd512(dstZmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM0); },
			stepV4: {
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM1, base: X64Encoder:RSI);
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM2, base: X64Encoder:RDX);
				enc:vfmadd213pd512(dstZmm: X64Encoder:XMM1, mulZmm: X64Encoder:XMM3, addZmm: X64Encoder:XMM2);
				enc:vmovupdStoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 64);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 64);
				enc:aluRI32(dst: X64Encoder:RDX, subOp: 0, imm: 64);
			},
			endV4: {},
			prepV3: { enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM0); },
			stepV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM2, base: X64Encoder:RDX, disp: 0);
				enc:vfmadd213pd256(dstYmm: X64Encoder:XMM1, mulYmm: X64Encoder:XMM3, addYmm: X64Encoder:XMM2);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 32);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 32);
				enc:aluRI32(dst: X64Encoder:RDX, subOp: 0, imm: 32);
			},
			endV3: {},
			prepV1: {
				enc:movsdRR(dstXmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM0);
				enc:unpcklpdRR(dstXmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM3);
			},
			stepV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RDX, disp: 0);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM3);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM2);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 16);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 16);
				enc:aluRI32(dst: X64Encoder:RDX, subOp: 0, imm: 16);
			},
			stepScalar: {
				enc:movsdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:movsdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RDX, disp: 0);
				enc:sseScalarOp(prefix: 0xF2, op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM2);
				enc:movsdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM1);
			}
		);
		enc:ret();
	}

	local Function is emitSpanClamp(){
		# spec_simd_span_f64_clamp(rdi=dst, rsi=a, rdx=count, xmm0=lo, xmm1=hi)
		runtimeOffsets:set(key: 'spec_simd_span_f64_clamp', value: enc:pos());
		emitTieredSpanLoop(
			cntReg: X64Encoder:RDX,
			prepV4: {
				enc:vbroadcastsd512(dstZmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM0);
				enc:vbroadcastsd512(dstZmm: X64Encoder:XMM4, srcXmm: X64Encoder:XMM1);
			},
			stepV4: {
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM2, base: X64Encoder:RSI);
				enc:evexPdOp512(op: 0x5F, dstZmm: X64Encoder:XMM2, src1Zmm: X64Encoder:XMM2, src2Zmm: X64Encoder:XMM3);
				enc:evexPdOp512(op: 0x5D, dstZmm: X64Encoder:XMM2, src1Zmm: X64Encoder:XMM2, src2Zmm: X64Encoder:XMM4);
				enc:vmovupdStoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM2);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 64);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 64);
			},
			endV4: {},
			prepV3: {
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM0);
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM4, srcXmm: X64Encoder:XMM1);
			},
			stepV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM2, base: X64Encoder:RSI, disp: 0);
				enc:vexPdOp256(op: 0x5F, dstYmm: X64Encoder:XMM2, src1Ymm: X64Encoder:XMM2, src2Ymm: X64Encoder:XMM3);
				enc:vexPdOp256(op: 0x5D, dstYmm: X64Encoder:XMM2, src1Ymm: X64Encoder:XMM2, src2Ymm: X64Encoder:XMM4);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM2);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 32);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 32);
			},
			endV3: {},
			prepV1: {
				enc:movsdRR(dstXmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM0);
				enc:unpcklpdRR(dstXmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM3);
				enc:movsdRR(dstXmm: X64Encoder:XMM4, srcXmm: X64Encoder:XMM1);
				enc:unpcklpdRR(dstXmm: X64Encoder:XMM4, srcXmm: X64Encoder:XMM4);
			},
			stepV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x5F, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM3);
				enc:ssePackedPdOp(op: 0x5D, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM4);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM2);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 16);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 16);
			},
			stepScalar: {
				enc:movsdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RSI, disp: 0);
				enc:sseScalarOp(prefix: 0xF2, op: 0x5F, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM0);
				enc:sseScalarOp(prefix: 0xF2, op: 0x5D, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM1);
				enc:movsdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM2);
			}
		);
		enc:ret();
	}

	local Function is emitSpanReduce(){
		# spec_simd_span_f64_sum(rdi=a, rsi=count) -> xmm0
		runtimeOffsets:set(key: 'spec_simd_span_f64_sum', value: enc:pos());
		enc:xorpdRR(dstXmm: X64Encoder:XMM7, srcXmm: X64Encoder:XMM7);
		emitTieredSpanLoop(
			cntReg: X64Encoder:RSI,
			prepV4: { enc:vpxorq512(dstZmm: X64Encoder:XMM0, src1Zmm: X64Encoder:XMM0, src2Zmm: X64Encoder:XMM0); },
			stepV4: {
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM1, base: X64Encoder:RDI);
				enc:evexPdOp512(op: 0x58, dstZmm: X64Encoder:XMM0, src1Zmm: X64Encoder:XMM0, src2Zmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 64);
			},
			endV4: {
				enc:vshuff64x2(dstZmm: X64Encoder:XMM1, src1Zmm: X64Encoder:XMM0, src2Zmm: X64Encoder:XMM0, imm8: 0x4E);
				enc:vexPdOp256(op: 0x58, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:vextractf128(dstXmm: X64Encoder:XMM1, srcYmm: X64Encoder:XMM0, imm8: 1);
				enc:vzeroupper();
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHaddXmm0ToXmm7();
			},
			prepV3: { enc:vexPdOp256(op: 0x57, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM0); },
			stepV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RDI, disp: 0);
				enc:vexPdOp256(op: 0x58, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 32);
			},
			endV3: {
				enc:vextractf128(dstXmm: X64Encoder:XMM1, srcYmm: X64Encoder:XMM0, imm8: 1);
				enc:vzeroupper();
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHaddXmm0ToXmm7();
			},
			prepV1: { enc:xorpdRR(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0); },
			stepV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDI, disp: 0);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 16);
				emitHaddXmm0ToXmm7();
				enc:xorpdRR(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
			},
			stepScalar: {
				enc:movsdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
				enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM7, srcXmm: X64Encoder:XMM0);
			}
		);
		enc:movsdRR(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM7);
		enc:ret();

		# spec_simd_span_f64_dot(rdi=a, rsi=b, rdx=count) -> xmm0
		runtimeOffsets:set(key: 'spec_simd_span_f64_dot', value: enc:pos());
		enc:xorpdRR(dstXmm: X64Encoder:XMM7, srcXmm: X64Encoder:XMM7);
		emitTieredSpanLoop(
			cntReg: X64Encoder:RDX,
			prepV4: { enc:vpxorq512(dstZmm: X64Encoder:XMM0, src1Zmm: X64Encoder:XMM0, src2Zmm: X64Encoder:XMM0); },
			stepV4: {
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM1, base: X64Encoder:RDI);
				enc:vmovupdLoadMem512(zmm: X64Encoder:XMM2, base: X64Encoder:RSI);
				enc:vfmadd231pd512(dstZmm: X64Encoder:XMM0, src1Zmm: X64Encoder:XMM1, src2Zmm: X64Encoder:XMM2);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 64);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 64);
			},
			endV4: {
				enc:vshuff64x2(dstZmm: X64Encoder:XMM1, src1Zmm: X64Encoder:XMM0, src2Zmm: X64Encoder:XMM0, imm8: 0x4E);
				enc:vexPdOp256(op: 0x58, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:vextractf128(dstXmm: X64Encoder:XMM1, srcYmm: X64Encoder:XMM0, imm8: 1);
				enc:vzeroupper();
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHaddXmm0ToXmm7();
			},
			prepV3: { enc:vexPdOp256(op: 0x57, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM0); },
			stepV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RDI, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM2, base: X64Encoder:RSI, disp: 0);
				enc:vfmadd231pd256(dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM1, src2Ymm: X64Encoder:XMM2);
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 32);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 32);
			},
			endV3: {
				enc:vextractf128(dstXmm: X64Encoder:XMM1, srcYmm: X64Encoder:XMM0, imm8: 1);
				enc:vzeroupper();
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHaddXmm0ToXmm7();
			},
			prepV1: {},
			stepV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHaddXmm0ToXmm7();
				enc:aluRI32(dst: X64Encoder:RDI, subOp: 0, imm: 16);
				enc:aluRI32(dst: X64Encoder:RSI, subOp: 0, imm: 16);
			},
			stepScalar: {
				enc:movsdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
				enc:movsdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:sseScalarOp(prefix: 0xF2, op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM7, srcXmm: X64Encoder:XMM0);
			}
		);
		enc:movsdRR(dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM7);
		enc:ret();
	}

	## Emits all 9 arbitrary-length tiered `spec_simd_span_f64_*` kernels into [enc].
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
		emitSpanFill();
		emitSpanBinary(name: 'spec_simd_span_f64_add', op: 0x58);
		emitSpanBinary(name: 'spec_simd_span_f64_sub', op: 0x5C);
		emitSpanBinary(name: 'spec_simd_span_f64_mul', op: 0x59);
		emitSpanScaleAndAxpy();
		emitSpanClamp();
		emitSpanReduce();
	}
}
