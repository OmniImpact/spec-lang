#! Package base:plugin:specnative
#! Tiered Linux x86-64 SIMD runtime kernels (`spec_simd_*4`) with AVX2+FMA3 (`x86-64-v3`)
#! fast paths and mandatory SSE2 (`x86-64-v1`) fallbacks.

Class is LinuxSimdStubs{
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

	local Function of Int is emitV3GuardIfPortable(){
		if { !features:useRuntimeDispatch } then { return -1; }
		local Int is need: X64Features:AVX | X64Features:AVX2 | X64Features:FMA3;
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: X64Encoder:R10), kind: AddrReloc:DATA, offset: cpuFeaturesOff));
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:R11, imm: need);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:R11);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		return enc:jneRel32Placeholder();
	}

	local Function is emitTieredV3V1(String is name, Function is emitV3, Function is emitV1){
		runtimeOffsets:set(key: name, value: enc:pos());
		if { !features:useRuntimeDispatch } then {
			if { features:hasStaticV3() } then {
				emitV3();
			} else {
				emitV1();
			}
			return;
		}
		local Int is toV1: emitV3GuardIfPortable();
		emitV3();
		enc:patchRel32(patchPos: toV1, targetPos: enc:pos());
		emitV1();
	}

	local Function is emitBin4(String is name, Int is op){
		emitTieredV3V1(
			name: name,
			emitV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 0);
				enc:vexPdOp256(op: op, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 0);
				enc:ssePackedPdOp(op: op, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 16);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 16);
				enc:ssePackedPdOp(op: op, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM0);
				enc:ret();
			}
		);
	}

	local Function is emitVec4Basic(){
		# spec_simd_fill4(rdi=dst, xmm0=val)
		emitTieredV3V1(
			name: 'spec_simd_fill4',
			emitV3: {
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:ssePackedPdOp(op: 0x14, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM0);
				enc:ret();
			}
		);

		emitBin4(name: 'spec_simd_add4', op: 0x58);
		emitBin4(name: 'spec_simd_sub4', op: 0x5C);
		emitBin4(name: 'spec_simd_mul4', op: 0x59);
		emitBin4(name: 'spec_simd_min4', op: 0x5D);
		emitBin4(name: 'spec_simd_max4', op: 0x5F);

		# spec_simd_scale4(rdi=dst, rsi=a, xmm0=scalar)
		emitTieredV3V1(
			name: 'spec_simd_scale4',
			emitV3: {
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vexPdOp256(op: 0x59, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:ssePackedPdOp(op: 0x14, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM1);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 16);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM1);
				enc:ret();
			}
		);
	}

	local Function is emitVec4FmaAndClamp(){
		# spec_simd_fma4(rdi=dst, rsi=a, rdx=b, rcx=c) -> dst = a * b + c
		emitTieredV3V1(
			name: 'spec_simd_fma4',
			emitV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM2, base: X64Encoder:RCX, disp: 0);
				enc:vfmadd213pd256(dstYmm: X64Encoder:XMM0, mulYmm: X64Encoder:XMM1, addYmm: X64Encoder:XMM2);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RCX, disp: 0);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM2);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 16);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDX, disp: 16);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RCX, disp: 16);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM2);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM0);
				enc:ret();
			}
		);

		# spec_simd_axpy4(rdi=dst, rsi=a, xmm0=scalar, rdx=c) -> dst = a * scalar + c
		emitTieredV3V1(
			name: 'spec_simd_axpy4',
			emitV3: {
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM2, base: X64Encoder:RDX, disp: 0);
				enc:vfmadd213pd256(dstYmm: X64Encoder:XMM0, mulYmm: X64Encoder:XMM1, addYmm: X64Encoder:XMM2);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:ssePackedPdOp(op: 0x14, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RDX, disp: 0);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM2);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM1);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 16);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RDX, disp: 16);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM0);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM2);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM1);
				enc:ret();
			}
		);

		# spec_simd_clamp4(rdi=dst, rsi=a, xmm0=lo, xmm1=hi) -> dst = min(max(a, lo), hi)
		emitTieredV3V1(
			name: 'spec_simd_clamp4',
			emitV3: {
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM0);
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM3, srcXmm: X64Encoder:XMM1);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vexPdOp256(op: 0x5F, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM2);
				enc:vexPdOp256(op: 0x5D, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM3);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:ssePackedPdOp(op: 0x14, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:ssePackedPdOp(op: 0x14, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM1);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x5F, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM0);
				enc:ssePackedPdOp(op: 0x5D, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM1);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM2);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RSI, disp: 16);
				enc:ssePackedPdOp(op: 0x5F, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM0);
				enc:ssePackedPdOp(op: 0x5D, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM1);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM2);
				enc:ret();
			}
		);
	}

	local Function is emitHadd2Pd(){
		# Reduces XMM0 = [lane0, lane1] -> XMM0[0] = lane0 + lane1 (pure SSE2)
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:ssePackedPdOp(op: 0x15, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
	}

	local Function is emitVec4UnaryAndReduce(){
		# spec_simd_sqrt4(rdi=dst, rsi=a)
		emitTieredV3V1(
			name: 'spec_simd_sqrt4',
			emitV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vexPdOp256(op: 0x51, dstYmm: X64Encoder:XMM0, src1Ymm: 0, src2Ymm: X64Encoder:XMM0);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x51, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 16);
				enc:ssePackedPdOp(op: 0x51, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM0);
				enc:ret();
			}
		);

		# spec_simd_abs4(rdi=dst, rsi=a)
		emitTieredV3V1(
			name: 'spec_simd_abs4',
			emitV3: {
				enc:movRI64(dst: X64Encoder:RAX, imm: 0x7FFFFFFFFFFFFFFF);
				enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
				enc:vbroadcastsdRR(dstYmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM1);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:vexPdOp256(op: 0x54, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:vmovupdStoreMem(base: X64Encoder:RDI, disp: 0, ymm: X64Encoder:XMM0);
				enc:vzeroupper();
				enc:ret();
			},
			emitV1: {
				enc:movRI64(dst: X64Encoder:RAX, imm: 0x7FFFFFFFFFFFFFFF);
				enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
				enc:ssePackedPdOp(op: 0x14, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM1);
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x54, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RSI, disp: 16);
				enc:ssePackedPdOp(op: 0x54, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:movupdStoreMem(base: X64Encoder:RDI, disp: 16, xmm: X64Encoder:XMM0);
				enc:ret();
			}
		);

		# spec_simd_sum4(rdi=a) -> xmm0
		emitTieredV3V1(
			name: 'spec_simd_sum4',
			emitV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
				enc:vextractf128(dstXmm: X64Encoder:XMM1, srcYmm: X64Encoder:XMM0, imm8: 1);
				enc:vzeroupper();
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHadd2Pd();
				enc:ret();
			},
			emitV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RDI, disp: 16);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHadd2Pd();
				enc:ret();
			}
		);

		# spec_simd_dot4(rdi=a, rsi=b) -> xmm0
		emitTieredV3V1(
			name: 'spec_simd_dot4',
			emitV3: {
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
				enc:vmovupdLoadMem(ymm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:vexPdOp256(op: 0x59, dstYmm: X64Encoder:XMM0, src1Ymm: X64Encoder:XMM0, src2Ymm: X64Encoder:XMM1);
				enc:vextractf128(dstXmm: X64Encoder:XMM1, srcYmm: X64Encoder:XMM0, imm8: 1);
				enc:vzeroupper();
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				emitHadd2Pd();
				enc:ret();
			},
			emitV1: {
				enc:movupdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
				enc:movupdLoadMem(xmm: X64Encoder:XMM1, base: X64Encoder:RSI, disp: 0);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
				enc:movupdLoadMem(xmm: X64Encoder:XMM2, base: X64Encoder:RDI, disp: 16);
				enc:movupdLoadMem(xmm: X64Encoder:XMM3, base: X64Encoder:RSI, disp: 16);
				enc:ssePackedPdOp(op: 0x59, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM3);
				enc:ssePackedPdOp(op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM2);
				emitHadd2Pd();
				enc:ret();
			}
		);
	}

	local Function of Int is emitFeatureGuard(
		X64Encoder is enc,
		Array of AddrReloc is addrRelocs,
		X64Features is features,
		Int is cpuFeaturesOff,
		Int is needBits
	){
		if { !features:useRuntimeDispatch } then { return -1; }
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: X64Encoder:R10), kind: AddrReloc:DATA, offset: cpuFeaturesOff));
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:R11, imm: needBits);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:R11);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R11);
		return enc:jneRel32Placeholder();
	}

	## Emits tiered AVX-512 (64B/iter) -> AVX2 (32B/iter) copy prefixes for `rdi=dst, rsi=src, rdx=bytes`.
	## Updates `rdi`, `rsi`, `rdx` to remaining tail bytes; emits zero VEX/EVEX under `v1`/`v2`.
	Function is emitAvx2MemCopyPrefix(
		X64Encoder is enc,
		Array of AddrReloc is addrRelocs,
		X64Features is features,
		Int is cpuFeaturesOff
	){
		if { features:allowsRuntime(bits: X64Features:AVX512F) } then {
			enc:movRI64(dst: X64Encoder:R8, imm: 64);
			enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
			local Int is sm512: enc:jbRel32Placeholder();
			local Int is no512: emitFeatureGuard(
				enc: enc, addrRelocs: addrRelocs, features: features,
				cpuFeaturesOff: cpuFeaturesOff, needBits: X64Features:AVX512F
			);
			local Int is lp512: enc:pos();
			enc:vmovdqu32LoadMem512(zmm: X64Encoder:XMM0, base: X64Encoder:RSI);
			enc:vmovdqu32StoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM0);
			enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
			enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
			enc:subRR(dst: X64Encoder:RDX, src: X64Encoder:R8);
			enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
			local Int is bk512: enc:jaeRel32Placeholder();
			enc:patchRel32(patchPos: bk512, targetPos: lp512);
			enc:vzeroupper();
			if { no512 >= 0 } then { enc:patchRel32(patchPos: no512, targetPos: enc:pos()); }
			enc:patchRel32(patchPos: sm512, targetPos: enc:pos());
		}
		if { !features:allowsRuntime(bits: X64Features:AVX | X64Features:AVX2) } then { return; }
		enc:movRI64(dst: X64Encoder:R8, imm: 32);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
		local Int is tooSmall: enc:jbRel32Placeholder();
		local Int is noAvx2: emitFeatureGuard(
			enc: enc, addrRelocs: addrRelocs, features: features,
			cpuFeaturesOff: cpuFeaturesOff, needBits: X64Features:AVX | X64Features:AVX2
		);
		local Int is lp: enc:pos();
		enc:vmovdquLoadMem(ymm: X64Encoder:XMM0, base: X64Encoder:RSI);
		enc:vmovdquStoreMem(base: X64Encoder:RDI, ymm: X64Encoder:XMM0);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
		enc:subRR(dst: X64Encoder:RDX, src: X64Encoder:R8);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
		local Int is back: enc:jaeRel32Placeholder();
		enc:patchRel32(patchPos: back, targetPos: lp);
		enc:vzeroupper();
		if { noAvx2 >= 0 } then { enc:patchRel32(patchPos: noAvx2, targetPos: enc:pos()); }
		enc:patchRel32(patchPos: tooSmall, targetPos: enc:pos());
	}

	## Emits tiered AVX-512 (64B/iter) -> AVX2 (32B/iter) memset prefixes for `rdi=dst, rsi=byteVal, rdx=bytes`.
	## Updates `rdi`, `rdx` to remaining tail bytes; emits zero VEX/EVEX under `v1`/`v2`.
	Function is emitAvx2MemSetPrefix(
		X64Encoder is enc,
		Array of AddrReloc is addrRelocs,
		X64Features is features,
		Int is cpuFeaturesOff
	){
		local Int is avx512SetBits: X64Features:AVX512F | X64Features:AVX512BW;
		if { features:allowsRuntime(bits: avx512SetBits) } then {
			enc:movRI64(dst: X64Encoder:R8, imm: 64);
			enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
			local Int is sm512: enc:jbRel32Placeholder();
			local Int is no512: emitFeatureGuard(
				enc: enc, addrRelocs: addrRelocs, features: features,
				cpuFeaturesOff: cpuFeaturesOff, needBits: avx512SetBits
			);
			enc:movdXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RSI);
			enc:vpbroadcastb512(dstZmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
			local Int is lp512: enc:pos();
			enc:vmovdqu32StoreMem512(base: X64Encoder:RDI, zmm: X64Encoder:XMM0);
			enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
			enc:subRR(dst: X64Encoder:RDX, src: X64Encoder:R8);
			enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
			local Int is bk512: enc:jaeRel32Placeholder();
			enc:patchRel32(patchPos: bk512, targetPos: lp512);
			enc:vzeroupper();
			if { no512 >= 0 } then { enc:patchRel32(patchPos: no512, targetPos: enc:pos()); }
			enc:patchRel32(patchPos: sm512, targetPos: enc:pos());
		}
		if { !features:allowsRuntime(bits: X64Features:AVX | X64Features:AVX2) } then { return; }
		enc:movRI64(dst: X64Encoder:R8, imm: 32);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
		local Int is tooSmall: enc:jbRel32Placeholder();
		local Int is noAvx2: emitFeatureGuard(
			enc: enc, addrRelocs: addrRelocs, features: features,
			cpuFeaturesOff: cpuFeaturesOff, needBits: X64Features:AVX | X64Features:AVX2
		);
		enc:movdXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RSI);
		enc:vpbroadcastb256(dstYmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
		local Int is lp: enc:pos();
		enc:vmovdquStoreMem(base: X64Encoder:RDI, ymm: X64Encoder:XMM0);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
		enc:subRR(dst: X64Encoder:RDX, src: X64Encoder:R8);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
		local Int is back: enc:jaeRel32Placeholder();
		enc:patchRel32(patchPos: back, targetPos: lp);
		enc:vzeroupper();
		if { noAvx2 >= 0 } then { enc:patchRel32(patchPos: noAvx2, targetPos: enc:pos()); }
		enc:patchRel32(patchPos: tooSmall, targetPos: enc:pos());
	}

	## Emits all 14 `4 x f64` SIMD kernels with AVX2+FMA3 (`v3`) fast paths and SSE2 (`v1`) fallbacks.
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
		emitVec4Basic();
		emitVec4FmaAndClamp();
		emitVec4UnaryAndReduce();
	}
}
