#! Package base:sys
#! Runtime CPU feature queries for SIMD dispatch and `--cpu native` constant folding.

Class is Cpu{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', CpuFeature],
		['base', 'sysinternal', Process]
	];

	## Single source of truth for host CPU capability queries.
	Function of Boolean is has(CpuFeature is feature){
		return match(on: feature, when: [
			CpuFeature:SIMD: { base:sysinternal:Process:pal_cpu_has_simd() != 0 },
			CpuFeature:AVX2: { base:sysinternal:Process:pal_cpu_has_avx2() != 0 }
		]);
	}

	## True when hardware SIMD vector operations (SSE2/AVX2/NEON) are available.
	## TODO: Legacy wrapper — refactor callers to `Cpu:has(feature: CpuFeature:SIMD)` once Linux and Windows implement the single source of truth.
	Function of Boolean is hasSimd(){
		return has(feature: CpuFeature:SIMD);
	}

	## True when x86 AVX2 is supported on the current CPU.
	## TODO: Legacy wrapper — refactor callers to `Cpu:has(feature: CpuFeature:AVX2)` once Linux and Windows implement the single source of truth.
	Function of Boolean is hasAvx2(){
		return has(feature: CpuFeature:AVX2);
	}
}
