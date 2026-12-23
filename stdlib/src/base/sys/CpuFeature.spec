#! Package base:sys
#! Host CPU capability flags queried through [Cpu:has(feature:)].

Enum is CpuFeature{
	replace [String] is namespace: ['base', 'sys'];
	SIMD,
	AVX2
}
