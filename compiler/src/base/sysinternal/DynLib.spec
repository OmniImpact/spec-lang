#! Package base:sysinternal
#! Dynamic library loader and zero-overhead indirect C-ABI call intrinsics.
##
## Body-less declarations lowered directly to LLVM IR by DynLibCallLowerer.
## Only `base:sys` and `base:sysinternal` classes may call this floor directly.

Class is DynLib{
	replace [String] is namespace: ['base', 'sysinternal'];

	## Opens a native shared library by UTF-8 C string pointer. Returns 0 on failure.
	Function of Int is open(Int is pathCstr);

	## Resolves a symbol by UTF-8 C string pointer from a loaded library handle. Returns 0 on failure.
	Function of Int is sym(Int is handle, Int is nameCstr);

	## Closes a previously opened native shared library handle.
	Function is close(Int is handle);

	## Returns the last thread-local OS error code captured by the runtime floor.
	Function of Int is osLastErrno();

	## Returns a pointer to the last thread-local OS error message C string.
	Function of Int is osLastErrorCstr();

	## Indirect C-ABI calls returning a 64-bit integer or pointer (arities 0..10).
	Function of Int is callI64_0(Int is fnPtr);
	Function of Int is callI64_1(Int is fnPtr, Int is a0);
	Function of Int is callI64_2(Int is fnPtr, Int is a0, Int is a1);
	Function of Int is callI64_3(Int is fnPtr, Int is a0, Int is a1, Int is a2);
	Function of Int is callI64_4(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3);
	Function of Int is callI64_5(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4);
	Function of Int is callI64_6(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5);
	Function of Int is callI64_7(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6);
	Function of Int is callI64_8(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7);
	Function of Int is callI64_9(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8);
	Function of Int is callI64_10(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8, Int is a9);

	## Indirect C-ABI calls returning a sign-extended 32-bit C `int` (arities 0..10).
	Function of Int is callI32_0(Int is fnPtr);
	Function of Int is callI32_1(Int is fnPtr, Int is a0);
	Function of Int is callI32_2(Int is fnPtr, Int is a0, Int is a1);
	Function of Int is callI32_3(Int is fnPtr, Int is a0, Int is a1, Int is a2);
	Function of Int is callI32_4(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3);
	Function of Int is callI32_5(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4);
	Function of Int is callI32_6(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5);
	Function of Int is callI32_7(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6);
	Function of Int is callI32_8(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7);
	Function of Int is callI32_9(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8);
	Function of Int is callI32_10(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8, Int is a9);

	## Indirect C-ABI calls returning void (arities 0..10).
	Function is callVoid_0(Int is fnPtr);
	Function is callVoid_1(Int is fnPtr, Int is a0);
	Function is callVoid_2(Int is fnPtr, Int is a0, Int is a1);
	Function is callVoid_3(Int is fnPtr, Int is a0, Int is a1, Int is a2);
	Function is callVoid_4(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3);
	Function is callVoid_5(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4);
	Function is callVoid_6(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5);
	Function is callVoid_7(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6);
	Function is callVoid_8(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7);
	Function is callVoid_9(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8);
	Function is callVoid_10(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8, Int is a9);
}
