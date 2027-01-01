#! Minimal `base:sys` wrapper around `base:sysinternal` for the `spechello` example.
#! Satisfies the compiler's `base:sysinternal` boundary without using `sys:Output`.

Any is SysFloor{
	replace List of String is namespace: List('base', 'sys');

	List of List of String is using: List(
		List('base', 'sysinternal', List(Conditional, Console, Mem, Process))
	);

	Function is branch(Function of Boolean is check, Function is then){
		base:sysinternal:Conditional:branch(check: check, then: then);
	}

	Function of Int is argc(){
		return base:sysinternal:Process:rt_argc();
	}

	Function of Int is argv(Int is index){
		return base:sysinternal:Process:rt_argv(index: index);
	}

	Function of Int is objToAddr(Any is obj){
		return base:sysinternal:Mem:objToAddr(obj: obj);
	}

	Function of Int is loadI64(Int is ptr, Int is byteOffset){
		return base:sysinternal:Mem:loadI64(ptr: ptr, byteOffset: byteOffset);
	}

	Function of Int is cstrLen(Int is cstrAddr){
		return base:sysinternal:Mem:cstrLen(cstrAddr: cstrAddr);
	}

	Function of Int is alloc(Int is bytes){
		return base:sysinternal:Mem:alloc(bytes: bytes);
	}

	Function is copy(Int is dst, Int is src, Int is bytes){
		base:sysinternal:Mem:copy(dst: dst, src: src, bytes: bytes);
	}

	Function is free(Int is ptr){
		base:sysinternal:Mem:free(ptr: ptr);
	}

	Function is writeLine(Int is dataAddr, Int is len){
		base:sysinternal:Console:rt_line(data_addr: dataAddr, len: len);
	}

	Function is writeErrorLine(Int is dataAddr, Int is len){
		base:sysinternal:Console:rt_error_line(data_addr: dataAddr, len: len);
	}
}
