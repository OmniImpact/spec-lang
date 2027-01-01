#! Package base:sys
#! Thin `base:sys` wrapper over `base:sysinternal:Syscall`.

Class is Syscall{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sysinternal', Syscall]
	];

	## Invokes a Linux x86-64 kernel syscall with number [nr] and up to 5 arguments.
	## Returns the raw kernel return value (negative `-errno` on error).
	Function of Int is call5(
		Int is nr,
		Int is a1: 0,
		Int is a2: 0,
		Int is a3: 0,
		Int is a4: 0,
		Int is a5: 0
	){
		return base:sysinternal:Syscall:rt_syscall5(
			nr: nr, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5
		);
	}
}
