#! Package base:sysinternal
#! The process floor: execution, timing, and atomics bound to C by the
#! naming convention. The C names are the internal provenance — the
#! base:sys Process wrapper decides what WE call them on the Spec side.

Class is Process{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Terminates the current process with the given exit status.
	## Bound to `spec_process_exit`.
	Function is process_exit(Int is status);

	## Returns the current process ID. Bound to `spec_process_get_pid`.
	Function of Int is process_get_pid();

	## Returns the C-string address of the operating system name ('linux', 'macos', 'windows', or 'unknown').
	## Bound to `spec_pal_os_name`.
	Function of Int is pal_os_name();

	## Returns cumulative process CPU time (user + kernel) in microseconds.
	## Bound to `spec_cpu_time_us`.
	Function of Int is cpu_time_us();

	## Returns the current resident memory in kilobytes. Bound to `spec_mem_current_kb`.
	Function of Int is mem_current_kb();

	## Returns the peak resident memory in kilobytes. Bound to `spec_mem_peak_kb`.
	Function of Int is mem_peak_kb();

	## Returns the number of hardware threads available. Bound to `spec_thread_count`.
	Function of Int is thread_count();

	## Atomically adds [value] to the slot at [slot] and returns the previous value.
	## Bound to `spec_atomic_add`.
	Function of Int is atomic_add(Int is slot, Int is value);

	## Atomically writes [value] into the slot at [slot].
	## Bound to `spec_atomic_put`.
	Function is atomic_put(Int is slot, Int is value);

	## Atomically reads the slot at [slot]. Bound to `spec_atomic_get`.
	Function of Int is atomic_get(Int is slot);

	## Returns 1 when hardware SIMD vectors (SSE2/AVX2/NEON) are available, else 0.
	## Bound to `spec_pal_cpu_has_simd`.
	Function of Int is pal_cpu_has_simd();

	## Returns 1 when x86 AVX2 is supported at runtime, else 0.
	## Bound to `spec_pal_cpu_has_avx2`.
	Function of Int is pal_cpu_has_avx2();

	## Captures a formatted native stack trace into [out_buf] and returns bytes written.
	## Bound to `spec_pal_capture_backtrace`.
	Function of Int is pal_capture_backtrace(Int is out_buf, Int is out_cap, Int is skip_frames);
}
