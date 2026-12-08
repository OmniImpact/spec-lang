#! Package base:sysinternal
#! The caller-return floor primitive: returns directly from the enclosing
#! caller's stack frame when invoked inside a structurally inlined method.

Class is Control{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Returns [value] directly from the calling function's stack frame,
	## running the caller's Defer cleanups and ARC releases before exiting.
	## Any method whose body reaches this primitive (directly or transitively)
	## is structurally classified as a caller-returning inline method.
	##
	## @param value: The value to return from the caller's frame.
	Function of Any is returnCaller(Any is value);
}
