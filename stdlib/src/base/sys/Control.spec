#! Package base:sys
#! Control-flow primitive wrapper over the base:sysinternal:Control floor.
#! Provides structural caller-frame return (`returnCaller`) so any library or
#! user-defined unwrapper (such as `Result:try` or custom enum helpers) can
#! return early from its caller without hardcoding function names in the compiler.

Class is Control{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sysinternal', Control]
	];

	## Returns [value] directly from the enclosing caller's stack frame.
	## Any method that invokes this (directly or transitively) is structurally
	## inlined at call sites and verified against the caller's return type.
	##
	## @param value: The value to return from the caller's frame.
	as Function of Any is returnCaller(Any is value){
		base:sysinternal:Control:returnCaller(value: value);
		return value;
	}

	## Raises [error] on the current thread, unwinding cleanly to the nearest
	## [SpecErrorHandler] or [ThreadScope] supervisor. Callable from enums and
	## classes alike via `as Control()`.
	##
	## @param error: The structured error to raise.
	as Function of Any is raise(SpecError is error){
		:raiseError(error: error);
		return error;
	}
}
