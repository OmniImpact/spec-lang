#! Package base:plugin:specnative
#! Linux x86-64 `CPUID`/`XGETBV` feature probe and SSE2 floating-point runtime stubs
#! (`load_f64`/`store_f64`/`float_to_bits`/`bits_to_float`, `fabs`/`sqrt`/`floor`/`ceil`/`round`/`fmin`/`fmax`/`fmod`,
#! and `spec_to_string_float`).

Class is LinuxFloatStubs{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [AddrReloc, X64Encoder, X64Features]],
		['base', 'struct', [Array, Map]]
	];

	Int is detectCpuOff: 0;

	local Function is emitDataImm(X64Encoder is enc, Array of AddrReloc is addrRelocs, Int is dst, Int is dataOffset){
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: dst), kind: AddrReloc:DATA, offset: dataOffset));
	}

	local Function is emitRodataImm(X64Encoder is enc, Array of AddrReloc is addrRelocs, Int is dst, Int is rodataOffset){
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: dst), kind: AddrReloc:RODATA, offset: rodataOffset));
	}

	local Function is emitTestBitOrFeature(X64Encoder is enc, Int is reg, Int is bitMask, Int is featureBit){
		enc:movRI64(dst: X64Encoder:RAX, imm: bitMask);
		enc:testRR(lhs: reg, rhs: X64Encoder:RAX);
		local Int is skip: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: featureBit);
		enc:orRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: skip, targetPos: enc:pos());
	}

	## Emits `_spec_detect_cpu_features(rdi=ceilingMask)` using `CPUID` + `XGETBV`.
	Function is emitCpuFeatureProbe(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Int is cpuFeaturesOff
	){
		detectCpuOff: enc:pos();
		runtimeOffsets:set(key: '_spec_detect_cpu_features', value: detectCpuOff);
		enc:push(reg: X64Encoder:RBX);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:R8, imm: X64Features:SSE2);
		# Leaf 0: max standard leaf in R10
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cpuid();
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:xorRR(dst: X64Encoder:RSI, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:cmpRR(lhs: X64Encoder:R10, rhs: X64Encoder:RAX);
		local Int is noLeaf1: enc:jlRel32Placeholder();
		# Leaf 1: ECX flags in R11
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cpuid();
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 1048576, featureBit: X64Features:SSE4_2);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 8388608, featureBit: X64Features:POPCNT);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 33554432, featureBit: X64Features:AES);
		# Check OSXSAVE (bit 27) before running xgetbv(0) -> XCR0 in RSI
		enc:movRI64(dst: X64Encoder:RAX, imm: 134217728);
		enc:testRR(lhs: X64Encoder:R11, rhs: X64Encoder:RAX);
		local Int is noXsave: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:xgetbv();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		# YMM OS state: (XCR0 & 0x6) == 0x6
		enc:movRI64(dst: X64Encoder:RAX, imm: 6);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSI);
		enc:andRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is noYmm: enc:jneRel32Placeholder();
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 268435456, featureBit: X64Features:AVX);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 4096, featureBit: X64Features:FMA3);
		enc:patchRel32(patchPos: noXsave, targetPos: enc:pos());
		enc:patchRel32(patchPos: noYmm, targetPos: enc:pos());
		# Leaf 7, subleaf 0: EBX flags in R11
		enc:movRI64(dst: X64Encoder:RAX, imm: 7);
		enc:cmpRR(lhs: X64Encoder:R10, rhs: X64Encoder:RAX);
		local Int is noLeaf7: enc:jlRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 7);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cpuid();
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RBX);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 8, featureBit: X64Features:BMI1);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 256, featureBit: X64Features:BMI2);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 536870912, featureBit: X64Features:SHA);
		# AVX2 requires OS YMM state (XCR0 & 0x6 == 0x6)
		enc:movRI64(dst: X64Encoder:RAX, imm: 6);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSI);
		enc:andRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is noAvx2: enc:jneRel32Placeholder();
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 32, featureBit: X64Features:AVX2);
		enc:patchRel32(patchPos: noAvx2, targetPos: enc:pos());
		# AVX-512 requires OS YMM+ZMM+opmask state (XCR0 & 0xE6 == 0xE6)
		enc:movRI64(dst: X64Encoder:RAX, imm: 230);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSI);
		enc:andRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is noZmm: enc:jneRel32Placeholder();
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 65536, featureBit: X64Features:AVX512F);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 131072, featureBit: X64Features:AVX512DQ);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 1073741824, featureBit: X64Features:AVX512BW);
		emitTestBitOrFeature(enc: enc, reg: X64Encoder:R11, bitMask: 2147483648, featureBit: X64Features:AVX512VL);
		enc:patchRel32(patchPos: noZmm, targetPos: enc:pos());
		enc:patchRel32(patchPos: noLeaf7, targetPos: enc:pos());
		enc:patchRel32(patchPos: noLeaf1, targetPos: enc:pos());
		# Apply compile-time ceiling mask and guarantee SSE2 baseline bit
		enc:andRR(dst: X64Encoder:R8, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: X64Features:SSE2);
		enc:orRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		emitDataImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:R10, dataOffset: cpuFeaturesOff);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R8);
		enc:pop(reg: X64Encoder:RBX);
		enc:ret();
	}

	## Emits SSE2 memory/bit-cast stubs and scalar math helpers (`fabs`, `sqrt`, `floor`, `ceil`, `round`, `fmin`, `fmax`, `fmod`).
	Function is emitFloatMemAndMath(X64Encoder is enc, Map of Int is runtimeOffsets){
		runtimeOffsets:set(key: '__spec_mem_load_f64', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:movsdLoadMem(xmm: X64Encoder:XMM0, base: X64Encoder:RDI, disp: 0);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_store_f64', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:movsdStoreMem(base: X64Encoder:RDI, disp: 0, xmm: X64Encoder:XMM0);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_float_to_bits', value: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_bits_to_float', value: enc:pos());
		enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RDI);
		enc:ret();

		runtimeOffsets:set(key: 'fabs', value: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x7FFFFFFFFFFFFFFF);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RAX);
		enc:ret();

		runtimeOffsets:set(key: 'sqrt', value: enc:pos());
		enc:sseScalarOp(prefix: 0xF2, op: 0x51, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM0);
		enc:ret();

		runtimeOffsets:set(key: 'fmin', value: enc:pos());
		enc:sseScalarOp(prefix: 0xF2, op: 0x5D, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:ret();

		runtimeOffsets:set(key: 'fmax', value: enc:pos());
		enc:sseScalarOp(prefix: 0xF2, op: 0x5F, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:ret();

		# floor(xmm0) -> xmm0
		runtimeOffsets:set(key: 'floor', value: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x7FFFFFFFFFFFFFFF);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x4330000000000000);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is flDone: enc:jgeRel32Placeholder();
		enc:cvttsd2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM0);
		enc:cvtsi2sd(dstXmm: X64Encoder:XMM1, srcGp: X64Encoder:RAX);
		enc:ucomisd(lhsXmm: X64Encoder:XMM0, rhsXmm: X64Encoder:XMM1);
		local Int is flGe: enc:jaeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x3FF0000000000000);
		enc:movqXmmR(xmm: X64Encoder:XMM2, gp: X64Encoder:RCX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x5C, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM2);
		enc:patchRel32(patchPos: flGe, targetPos: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM1);
		enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RAX);
		enc:patchRel32(patchPos: flDone, targetPos: enc:pos());
		enc:ret();

		# ceil(xmm0) -> xmm0
		runtimeOffsets:set(key: 'ceil', value: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x7FFFFFFFFFFFFFFF);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x4330000000000000);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is clDone: enc:jgeRel32Placeholder();
		enc:cvttsd2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM0);
		enc:cvtsi2sd(dstXmm: X64Encoder:XMM1, srcGp: X64Encoder:RAX);
		enc:ucomisd(lhsXmm: X64Encoder:XMM0, rhsXmm: X64Encoder:XMM1);
		local Int is clLe: enc:jbeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x3FF0000000000000);
		enc:movqXmmR(xmm: X64Encoder:XMM2, gp: X64Encoder:RCX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM1, srcXmm: X64Encoder:XMM2);
		enc:patchRel32(patchPos: clLe, targetPos: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM1);
		enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RAX);
		enc:patchRel32(patchPos: clDone, targetPos: enc:pos());
		enc:ret();

		# round(xmm0) -> xmm0 (half away from zero)
		runtimeOffsets:set(key: 'round', value: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x7FFFFFFFFFFFFFFF);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x4330000000000000);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is rdDone: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 1 << 63);
		enc:andRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x3FE0000000000000);
		enc:orRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RDX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:cvttsd2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM0);
		enc:cvtsi2sd(dstXmm: X64Encoder:XMM0, srcGp: X64Encoder:RAX);
		enc:patchRel32(patchPos: rdDone, targetPos: enc:pos());
		enc:ret();

		# fmod(xmm0=x, xmm1=y) -> xmm0 = x - trunc(x / y) * y
		runtimeOffsets:set(key: 'fmod', value: enc:pos());
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:movqXmmR(xmm: X64Encoder:XMM2, gp: X64Encoder:RAX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x5E, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM1);
		enc:cvttsd2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM2);
		enc:cvtsi2sd(dstXmm: X64Encoder:XMM2, srcGp: X64Encoder:RAX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x59, dstXmm: X64Encoder:XMM2, srcXmm: X64Encoder:XMM1);
		enc:sseScalarOp(prefix: 0xF2, op: 0x5C, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM2);
		enc:ret();
	}

	local Function of Int is emitFloatSpecialGuard(
		X64Encoder is enc,
		Array of AddrReloc is addrRelocs,
		Int is nanStrOff,
		Int is infStrOff,
		Int is negInfStrOff
	){
		enc:ucomisd(lhsXmm: X64Encoder:XMM0, rhsXmm: X64Encoder:XMM0);
		local Int is isNan: enc:jpRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x7FFFFFFFFFFFFFFF);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:andRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x7FF0000000000000);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RCX);
		local Int is notInf: enc:jneRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is isNegInf: enc:jlRel32Placeholder();
		emitRodataImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, rodataOffset: infStrOff);
		enc:epilogue();
		enc:patchRel32(patchPos: isNegInf, targetPos: enc:pos());
		emitRodataImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, rodataOffset: negInfStrOff);
		enc:epilogue();
		enc:patchRel32(patchPos: isNan, targetPos: enc:pos());
		emitRodataImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, rodataOffset: nanStrOff);
		enc:epilogue();
		return notInf;
	}

	## Emits `spec_to_string_float(xmm0=v) -> rax=SpecBuf*` (NaN/Infinity/decimal with up to 6 fractional digits).
	Function is emitFloatToString(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Int is bufAllocOff,
		Int is nanStrOff,
		Int is infStrOff,
		Int is negInfStrOff
	){
		runtimeOffsets:set(key: 'spec_to_string_float', value: enc:pos());
		enc:prologue(frameSize: 96);
		enc:movqRXmm(gp: X64Encoder:RAX, xmm: X64Encoder:XMM0);
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		local Int is notInf: emitFloatSpecialGuard(
			enc: enc, addrRelocs: addrRelocs, nanStrOff: nanStrOff, infStrOff: infStrOff, negInfStrOff: negInfStrOff
		);

		# Finite value: R8 = isNeg (0/1), XMM0 = |v|
		enc:patchRel32(patchPos: notInf, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is posVal: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R8, imm: 1);
		enc:patchRel32(patchPos: posVal, targetPos: enc:pos());
		enc:storeRbp(disp: -16, src: X64Encoder:R8);
		enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RDX);
		# Scale by 1e6 and round to nearest integer: scaled = (i64)(|v| * 1000000.0 + 0.5)
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x412E848000000000);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RCX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x59, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x3FE0000000000000);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RCX);
		enc:sseScalarOp(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM0, srcXmm: X64Encoder:XMM1);
		enc:cvttsd2si(dstGp: X64Encoder:RAX, srcXmm: X64Encoder:XMM0);
		# intPart = scaled / 1000000 (RAX), fracPart = scaled % 1000000 (RDX)
		enc:movRI64(dst: X64Encoder:RCX, imm: 1000000);
		enc:idivR(src: X64Encoder:RCX);
		enc:storeRbp(disp: -24, src: X64Encoder:RAX);
		enc:storeRbp(disp: -32, src: X64Encoder:RDX);

		# Format backwards into [rbp-96..rbp-40] (end = rbp-40, cursor = R11)
		enc:leaRbp(dst: X64Encoder:R11, disp: -40);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -32);
		enc:movRI64(dst: X64Encoder:R9, imm: 6);
		# Trim trailing zeros from fracPart (keep at least 1 fractional digit)
		local Int is trimLoop: enc:pos();
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:cmpRR(lhs: X64Encoder:R9, rhs: X64Encoder:RCX);
		local Int is trimDone: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 10);
		enc:idivR(src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
		local Int is trimStop: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		local Int is trimBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: trimBack, targetPos: trimLoop);
		enc:patchRel32(patchPos: trimStop, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R10);
		enc:patchRel32(patchPos: trimDone, targetPos: enc:pos());
		# Write R9 fractional digits
		local Int is fracLoop: enc:pos();
		enc:testRR(lhs: X64Encoder:R9, rhs: X64Encoder:R9);
		local Int is fracDone: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 10);
		enc:idivR(src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 48);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:R11, src: X64Encoder:RDX);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		local Int is fracBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: fracBack, targetPos: fracLoop);
		enc:patchRel32(patchPos: fracDone, targetPos: enc:pos());
		# Write '.'
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RDX, imm: 46);
		enc:storeU8(base: X64Encoder:R11, src: X64Encoder:RDX);
		# Write integer digits
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		local Int is intLoop: enc:pos();
		enc:movRI64(dst: X64Encoder:RCX, imm: 10);
		enc:idivR(src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 48);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:R11, src: X64Encoder:RDX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is intBack: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: intBack, targetPos: intLoop);
		# Optional '-'
		enc:loadRbp(dst: X64Encoder:R8, disp: -16);
		enc:testRR(lhs: X64Encoder:R8, rhs: X64Encoder:R8);
		local Int is noSign: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RDX, imm: 45);
		enc:storeU8(base: X64Encoder:R11, src: X64Encoder:RDX);
		enc:patchRel32(patchPos: noSign, targetPos: enc:pos());
		# Allocate SpecBuf of len = (rbp - 40) - R11 and copy bytes
		enc:leaRbp(dst: X64Encoder:RDI, disp: -40);
		enc:subRR(dst: X64Encoder:RDI, src: X64Encoder:R11);
		enc:storeRbp(disp: -24, src: X64Encoder:R11);
		enc:storeRbp(disp: -32, src: X64Encoder:RDI);
		local Int is allocCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: allocCall, targetPos: bufAllocOff);
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -24);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -32);
		enc:repMovsb();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeU8(base: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:epilogue();
	}
}
