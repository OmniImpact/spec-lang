#! Package base:plugin:specnative
#! x86-64 ISA feature bitmask, `--cpu` tier resolution (`x86-64-v1..v4`, `native`, portable),
#! and compile-time host feature detection on Linux.

Class is X64Features{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', File]
	];

	held Int is SSE2: 1;
	held Int is SSE4_2: 2;
	held Int is POPCNT: 4;
	held Int is BMI1: 8;
	held Int is BMI2: 16;
	held Int is AVX: 32;
	held Int is AVX2: 64;
	held Int is FMA3: 128;
	held Int is AVX512F: 256;
	held Int is AVX512DQ: 512;
	held Int is AVX512BW: 1024;
	held Int is AVX512VL: 2048;
	held Int is AES: 4096;
	held Int is SHA: 8192;

	held Int is V1_MASK: 1;
	held Int is V2_MASK: 7;
	held Int is V3_MASK: 255;
	held Int is V4_MASK: 4095;
	held Int is ALL_MASK: 16383;

	## Features guaranteed at compile time (safe to emit inline without runtime dispatch).
	Int is staticMask: 1;
	## Upper bound mask applied to runtime `CPUID`/`XGETBV` detection.
	Int is runtimeCeilingMask: 16383;
	## When `true`, hot kernels dispatch via `_start` `CPUID`/`XGETBV`; when `false`, bind directly to [staticMask].
	Boolean is useRuntimeDispatch: true;
	## Normalized mode label for diagnostics (`portable`, `x86-64-v1..v4`, `native`).
	String is label: 'portable';

	## True when all feature bits in [bits] are statically enabled.
	Function of Boolean is hasStatic(Int is bits){
		return (staticMask & bits) == bits;
	}

	## True when all feature bits in [bits] are permitted by the runtime ceiling.
	Function of Boolean is allowsRuntime(Int is bits){
		return (runtimeCeilingMask & bits) == bits;
	}

	## True when AVX2+FMA3 (`x86-64-v3`) is statically enabled.
	Function of Boolean is hasStaticV3(){
		return hasStatic(bits: X64Features:AVX | X64Features:AVX2 | X64Features:FMA3);
	}

	## True when AVX-512F/BW/VL (`x86-64-v4`) is statically enabled.
	Function of Boolean is hasStaticV4(){
		return hasStatic(bits: X64Features:AVX512F | X64Features:AVX512BW | X64Features:AVX512VL);
	}

	## True when AVX2+FMA3 (`x86-64-v3`) is allowed at runtime.
	Function of Boolean is allowsV3(){
		return allowsRuntime(bits: X64Features:AVX | X64Features:AVX2 | X64Features:FMA3);
	}

	## True when AVX-512F/BW/VL (`x86-64-v4`) is allowed at runtime.
	Function of Boolean is allowsV4(){
		return allowsRuntime(bits: X64Features:AVX512F | X64Features:AVX512BW | X64Features:AVX512VL);
	}

	## Probes host x86-64 feature flags from `/proc/cpuinfo` (falls back to `V1_MASK` if unreadable).
	held Function of Int is detectHostLinux(){
		local String is info: File():fileRead(path: '/proc/cpuinfo');
		if { info == '' } then { return X64Features:V1_MASK; }
		local Array of String is lines: info:split(delimiter: "\n");
		local String is flagLine: '';
		times lines:length() { (Int is li)
			local String is ln: lines:get(index: li, default: '');
			if { flagLine == '' && ln:startsWith(prefix: 'flags') } then {
				flagLine: ln;
			}
		}
		if { flagLine == '' } then { return X64Features:V1_MASK; }
		local String is padded: " {{flagLine}} ";
		local Boolean is hasXsave: padded:contains(needle: ' xsave ');
		local Int is mask: X64Features:SSE2;
		if { padded:contains(needle: ' sse4_2 ') } then { mask: mask | X64Features:SSE4_2; }
		if { padded:contains(needle: ' popcnt ') } then { mask: mask | X64Features:POPCNT; }
		if { padded:contains(needle: ' bmi1 ') } then { mask: mask | X64Features:BMI1; }
		if { padded:contains(needle: ' bmi2 ') } then { mask: mask | X64Features:BMI2; }
		if { hasXsave && padded:contains(needle: ' avx ') } then { mask: mask | X64Features:AVX; }
		if { hasXsave && padded:contains(needle: ' avx2 ') } then { mask: mask | X64Features:AVX2; }
		if { hasXsave && padded:contains(needle: ' fma ') } then { mask: mask | X64Features:FMA3; }
		if { hasXsave && padded:contains(needle: ' avx512f ') } then { mask: mask | X64Features:AVX512F; }
		if { hasXsave && padded:contains(needle: ' avx512dq ') } then { mask: mask | X64Features:AVX512DQ; }
		if { hasXsave && padded:contains(needle: ' avx512bw ') } then { mask: mask | X64Features:AVX512BW; }
		if { hasXsave && padded:contains(needle: ' avx512vl ') } then { mask: mask | X64Features:AVX512VL; }
		if { padded:contains(needle: ' aes ') } then { mask: mask | X64Features:AES; }
		if { padded:contains(needle: ' sha_ni ') } then { mask: mask | X64Features:SHA; }
		return mask;
	}

	## Resolves a CLI `--cpu` value (`''`, `'portable'`, `'baseline'`, `'x86-64-v1..v4'`, `'native'`).
	held Function of X64Features is fromCpuMode(String is mode, Boolean is nativeFlag: false){
		local String is m: mode:trim():toLower();
		if { m == '' && nativeFlag } then { m: 'native'; }
		if { m == '' || m == 'portable' || m == 'generic' } then {
			return X64Features(
				staticMask: X64Features:V1_MASK,
				runtimeCeilingMask: X64Features:ALL_MASK,
				useRuntimeDispatch: true,
				label: 'portable'
			);
		}
		if { m == 'baseline' || m == 'x86-64-v1' || m == 'v1' || m == 'sse2' } then {
			return X64Features(
				staticMask: X64Features:V1_MASK,
				runtimeCeilingMask: X64Features:V1_MASK,
				useRuntimeDispatch: false,
				label: 'x86-64-v1'
			);
		}
		if { m == 'x86-64-v2' || m == 'v2' } then {
			return X64Features(
				staticMask: X64Features:V2_MASK,
				runtimeCeilingMask: X64Features:V2_MASK,
				useRuntimeDispatch: false,
				label: 'x86-64-v2'
			);
		}
		if { m == 'x86-64-v3' || m == 'v3' || m == 'avx2' } then {
			return X64Features(
				staticMask: X64Features:V3_MASK,
				runtimeCeilingMask: X64Features:V3_MASK,
				useRuntimeDispatch: false,
				label: 'x86-64-v3'
			);
		}
		if { m == 'x86-64-v4' || m == 'v4' || m == 'avx512' } then {
			return X64Features(
				staticMask: X64Features:V4_MASK,
				runtimeCeilingMask: X64Features:V4_MASK,
				useRuntimeDispatch: false,
				label: 'x86-64-v4'
			);
		}
		if { m == 'native' } then {
			local Int is host: X64Features:detectHostLinux();
			return X64Features(
				staticMask: host,
				runtimeCeilingMask: host,
				useRuntimeDispatch: false,
				label: 'native'
			);
		}
		return X64Features(
			staticMask: X64Features:V1_MASK,
			runtimeCeilingMask: X64Features:ALL_MASK,
			useRuntimeDispatch: true,
			label: 'portable'
		);
	}
}
