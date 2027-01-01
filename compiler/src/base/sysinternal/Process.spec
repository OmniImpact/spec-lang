#! Package base:sysinternal
#! Process/platform floor declarations bound to the pure-LLVM runtime (`spec_rt_*`, `spec_atomic_*`).

Class is Process{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Returns the C-string address of the operating system name ('linux', 'macos', 'windows', or 'unknown').
	## Bound to `spec_rt_os_name`.
	Function of Int is rt_os_name();

	## Returns the process argument count (`argc`).
	## Bound to `spec_rt_argc`.
	Function of Int is rt_argc();

	## Returns the C-string address of `argv[index]`, or 0 when out of bounds.
	## Bound to `spec_rt_argv`.
	Function of Int is rt_argv(Int is index);

	## Atomically adds [value] to the slot at [slot] and returns the previous value.
	## Bound to `spec_atomic_add`.
	Function of Int is atomic_add(Int is slot, Int is value);

	## Atomically writes [value] into the slot at [slot].
	## Bound to `spec_atomic_put`.
	Function is atomic_put(Int is slot, Int is value);

	## Atomically reads the slot at [slot]. Bound to `spec_atomic_get`.
	Function of Int is atomic_get(Int is slot);

	## Returns 1 when hardware SIMD vectors (SSE2/AVX2/NEON) are available, else 0.
	## Bound to `spec_rt_cpu_has_simd`.
	Function of Int is rt_cpu_has_simd();

	## Returns 1 when x86 AVX2 is supported at runtime, else 0.
	## Bound to `spec_rt_cpu_has_avx2`.
	Function of Int is rt_cpu_has_avx2();

	## Captures a formatted native stack trace into [out_buf] and returns bytes written.
	## Bound to `spec_rt_capture_backtrace`.
	Function of Int is rt_capture_backtrace(Int is out_buf, Int is out_cap, Int is skip_frames);
}
