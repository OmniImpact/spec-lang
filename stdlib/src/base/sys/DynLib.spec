#! Package base:sys
#! Public wrapper over `base:sysinternal:DynLib` for loading native shared
#! libraries, resolving C-ABI symbols, and invoking function pointers with zero
#! trampoline overhead.

Class is DynLib{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sys', as Control()],
		['base', 'sysinternal', [DynLib, Mem]]
	];

	local Function of Int is allocCStr(String is s){
		local Int is len: s:byteLength();
		local Int is ptr: base:sysinternal:Mem:alloc(bytes: len + 1);
		if { ptr == 0 } then { return 0; }
		times len { (Int is i)
			base:sysinternal:Mem:storeByte(ptr: ptr, byteOffset: i, val: s:byteAt(index: i, default: 0));
		}
		base:sysinternal:Mem:storeByte(ptr: ptr, byteOffset: len, val: 0);
		return ptr;
	}

	## Opens a native shared library by [path]. Returns 0 on failure (inspect [osLastError]).
	Function of Int is open(String is path){
		local Int is p: allocCStr(s: path);
		if { p == 0 } then { return 0; }
		local Int is h: base:sysinternal:DynLib:open(pathCstr: p);
		base:sysinternal:Mem:free(ptr: p);
		return h;
	}

	## Resolves symbol [name] from library [handle]. Returns 0 if not found.
	Function of Int is sym(Int is handle, String is name){
		if { handle == 0 } then { return 0; }
		local Int is p: allocCStr(s: name);
		if { p == 0 } then { return 0; }
		local Int is fnPtr: base:sysinternal:DynLib:sym(handle: handle, nameCstr: p);
		base:sysinternal:Mem:free(ptr: p);
		return fnPtr;
	}

	## Resolves required symbol [name] from library [handle], raising a `SpecError` if missing.
	Function of Int is requireSym(Int is handle, String is name){
		local Int is fnPtr: sym(handle: handle, name: name);
		if { fnPtr == 0 } then {
			local String is errDetail: osLastError();
			local String is msg: if({ errDetail != '' }, { "Required symbol '{{name}}' not found: {{errDetail}}" }, { "Required symbol '{{name}}' not found." });
			raiseError(error: SpecError(kind: 'DynLibError', description: msg));
		}
		return fnPtr;
	}

	## Closes a previously opened native shared library [handle].
	Function is close(Int is handle){
		if { handle != 0 } then {
			base:sysinternal:DynLib:close(handle: handle);
		}
	}

	## Returns the last thread-local OS error code captured by the runtime floor.
	Function of Int is osLastErrno(){
		return base:sysinternal:DynLib:osLastErrno();
	}

	## Returns the last thread-local OS error message captured by the runtime floor.
	Function of String is osLastError(){
		local Int is cstr: base:sysinternal:DynLib:osLastErrorCstr();
		if { cstr == 0 } then { return ''; }
		local Int is len: base:sysinternal:Mem:cstrLen(cstrAddr: cstr);
		if { len <= 0 } then { return ''; }
		return base:sysinternal:Mem:strFromBytes(srcAddr: cstr, len: len);
	}

	## Direct compile-time-typed indirect C-ABI calls (zero trampoline, zero boxing).
	## Arguments after [fnPtr] must be flat C-ABI scalars or `RawPtr`; exact widths and
	## integer/float register ABIs are preserved at the call site.
	Function of Int is callI64(Int is fnPtr, Array of Any is *args){ return 0; }
	Function of Int is callI32(Int is fnPtr, Array of Any is *args){ return 0; }
	Function of Int is callU32(Int is fnPtr, Array of Any is *args){ return 0; }
	Function of Int is callI16(Int is fnPtr, Array of Any is *args){ return 0; }
	Function of Int is callU16(Int is fnPtr, Array of Any is *args){ return 0; }
	Function of Int is callI8(Int is fnPtr, Array of Any is *args){ return 0; }
	Function of Int is callU8(Int is fnPtr, Array of Any is *args){ return 0; }
	Function of Float is callF64(Int is fnPtr, Array of Any is *args){ return 0.0; }
	Function of Float32 is callF32(Int is fnPtr, Array of Any is *args){ return 0.0 as Float32; }
	Function of RawPtr is callPtr(Int is fnPtr, Array of Any is *args){ return 0 as RawPtr; }
	Function is callVoid(Int is fnPtr, Array of Any is *args){}

	## Direct compile-time-typed variadic indirect C-ABI calls (safe on macOS ARM64
	## where variadic tail arguments after [fixedCount] are passed on the stack).
	Function of Int is callVarI32(Int is fnPtr, Int is fixedCount, Array of Any is *args){ return 0; }
	Function of Int is callVarI64(Int is fnPtr, Int is fixedCount, Array of Any is *args){ return 0; }
	Function is callVarVoid(Int is fnPtr, Int is fixedCount, Array of Any is *args){}

	## Compile-time C struct-by-value argument wrappers and struct-returning calls.
	## [size] and [layout] must be compile-time constants (e.g. from `specbind`).
	Function of RawPtr is byVal(Int is ptr, Int is size){ return ptr as RawPtr; }
	Function of RawPtr is structVal(Int is ptr, String is layout){ return ptr as RawPtr; }
	Function is callSret(Int is fnPtr, Int is outPtr, Int is size, Array of Any is *args){}
	Function is callStruct(Int is fnPtr, Int is outPtr, String is layout, Array of Any is *args){}

	## Indirect C-ABI calls returning a 64-bit integer or pointer (arities 0..10).
	Function of Int is callI64_0(Int is fnPtr){
		return base:sysinternal:DynLib:callI64_0(fnPtr: fnPtr);
	}

	Function of Int is callI64_1(Int is fnPtr, Int is a0){
		return base:sysinternal:DynLib:callI64_1(fnPtr: fnPtr, a0: a0);
	}

	Function of Int is callI64_2(Int is fnPtr, Int is a0, Int is a1){
		return base:sysinternal:DynLib:callI64_2(fnPtr: fnPtr, a0: a0, a1: a1);
	}

	Function of Int is callI64_3(Int is fnPtr, Int is a0, Int is a1, Int is a2){
		return base:sysinternal:DynLib:callI64_3(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2);
	}

	Function of Int is callI64_4(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3){
		return base:sysinternal:DynLib:callI64_4(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3);
	}

	Function of Int is callI64_5(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4){
		return base:sysinternal:DynLib:callI64_5(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4);
	}

	Function of Int is callI64_6(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5){
		return base:sysinternal:DynLib:callI64_6(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5);
	}

	Function of Int is callI64_7(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6){
		return base:sysinternal:DynLib:callI64_7(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6);
	}

	Function of Int is callI64_8(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7){
		return base:sysinternal:DynLib:callI64_8(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7);
	}

	Function of Int is callI64_9(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8){
		return base:sysinternal:DynLib:callI64_9(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7, a8: a8);
	}

	Function of Int is callI64_10(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8, Int is a9){
		return base:sysinternal:DynLib:callI64_10(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7, a8: a8, a9: a9);
	}

	## Indirect C-ABI calls returning a sign-extended 32-bit C `int` (arities 0..10).
	Function of Int is callI32_0(Int is fnPtr){
		return base:sysinternal:DynLib:callI32_0(fnPtr: fnPtr);
	}

	Function of Int is callI32_1(Int is fnPtr, Int is a0){
		return base:sysinternal:DynLib:callI32_1(fnPtr: fnPtr, a0: a0);
	}

	Function of Int is callI32_2(Int is fnPtr, Int is a0, Int is a1){
		return base:sysinternal:DynLib:callI32_2(fnPtr: fnPtr, a0: a0, a1: a1);
	}

	Function of Int is callI32_3(Int is fnPtr, Int is a0, Int is a1, Int is a2){
		return base:sysinternal:DynLib:callI32_3(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2);
	}

	Function of Int is callI32_4(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3){
		return base:sysinternal:DynLib:callI32_4(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3);
	}

	Function of Int is callI32_5(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4){
		return base:sysinternal:DynLib:callI32_5(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4);
	}

	Function of Int is callI32_6(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5){
		return base:sysinternal:DynLib:callI32_6(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5);
	}

	Function of Int is callI32_7(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6){
		return base:sysinternal:DynLib:callI32_7(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6);
	}

	Function of Int is callI32_8(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7){
		return base:sysinternal:DynLib:callI32_8(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7);
	}

	Function of Int is callI32_9(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8){
		return base:sysinternal:DynLib:callI32_9(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7, a8: a8);
	}

	Function of Int is callI32_10(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8, Int is a9){
		return base:sysinternal:DynLib:callI32_10(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7, a8: a8, a9: a9);
	}

	## Indirect C-ABI calls returning void (arities 0..10).
	Function is callVoid_0(Int is fnPtr){
		base:sysinternal:DynLib:callVoid_0(fnPtr: fnPtr);
	}

	Function is callVoid_1(Int is fnPtr, Int is a0){
		base:sysinternal:DynLib:callVoid_1(fnPtr: fnPtr, a0: a0);
	}

	Function is callVoid_2(Int is fnPtr, Int is a0, Int is a1){
		base:sysinternal:DynLib:callVoid_2(fnPtr: fnPtr, a0: a0, a1: a1);
	}

	Function is callVoid_3(Int is fnPtr, Int is a0, Int is a1, Int is a2){
		base:sysinternal:DynLib:callVoid_3(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2);
	}

	Function is callVoid_4(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3){
		base:sysinternal:DynLib:callVoid_4(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3);
	}

	Function is callVoid_5(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4){
		base:sysinternal:DynLib:callVoid_5(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4);
	}

	Function is callVoid_6(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5){
		base:sysinternal:DynLib:callVoid_6(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5);
	}

	Function is callVoid_7(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6){
		base:sysinternal:DynLib:callVoid_7(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6);
	}

	Function is callVoid_8(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7){
		base:sysinternal:DynLib:callVoid_8(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7);
	}

	Function is callVoid_9(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8){
		base:sysinternal:DynLib:callVoid_9(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7, a8: a8);
	}

	Function is callVoid_10(Int is fnPtr, Int is a0, Int is a1, Int is a2, Int is a3, Int is a4, Int is a5, Int is a6, Int is a7, Int is a8, Int is a9){
		base:sysinternal:DynLib:callVoid_10(fnPtr: fnPtr, a0: a0, a1: a1, a2: a2, a3: a3, a4: a4, a5: a5, a6: a6, a7: a7, a8: a8, a9: a9);
	}
}
