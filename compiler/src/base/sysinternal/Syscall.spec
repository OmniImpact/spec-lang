#! Package base:sysinternal
#! Direct Linux x86-64 kernel syscall floor primitive (zero-C).

Class is Syscall{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Invokes a kernel syscall with number [nr] and up to 5 arguments.
	## Bound to `spec_rt_syscall5`.
	Function of Int is rt_syscall5(
		Int is nr,
		Int is a1,
		Int is a2,
		Int is a3,
		Int is a4,
		Int is a5
	);
}
