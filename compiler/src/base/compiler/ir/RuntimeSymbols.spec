#! Package base:compiler:ir
#! Centralized LLVM runtime symbol names and structural predicates shared by
#! LLVM lowering and IR optimizer passes.

Class is RuntimeSymbols{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	held String is POOL_FRAME: 'spec_pool_frame';
	held String is POOL_RELEASE: 'spec_pool_release_to';
	held String is POOL_RELEASE_TRANSFER: 'spec_pool_release_to_transfer';
	held String is CLAIM_POOL: 'spec_claim_pool';
	held String is MEM_CLAIM_POOL_ADDR: '__spec_mem_claim_pool_addr';
	held String is RT_BOX_GET: 'spec_rt_box_get';
	held String is RT_BOX_SET: 'spec_rt_box_set';
	held String is STRING_CONCAT: 'spec_string_concat';
	held String is RT_CPU_HAS_SIMD: 'spec_rt_cpu_has_simd';
	held String is RT_DYNLIB_OPEN: 'spec_rt_dynlib_open';
	held String is RT_DYNLIB_SYM: 'spec_rt_dynlib_sym';
	held String is RT_DYNLIB_CLOSE: 'spec_rt_dynlib_close';
	held String is RT_OS_LAST_ERRNO: 'spec_rt_os_last_errno';
	held String is RT_OS_LAST_ERROR_CSTR: 'spec_rt_os_last_error_cstr';
	held String is RT_RANDOM_BYTES: 'spec_rt_random_bytes';
	held String is RT_WAIT_WORD: 'spec_rt_wait_word';
	held String is RT_WAKE_WORD: 'spec_rt_wake_word';
	held String is MEM_LOAD_I64: '__spec_mem_load_i64';
	held String is MEM_COPY: '__spec_mem_copy';
	held String is MEM_STR_FROM_BYTES: '__spec_mem_str_from_bytes';
	held String is STRING_FROM_BYTES: 'spec_string_from_bytes';
	held String is MEM_RETAIN_ADDR: '__spec_mem_retain_addr';
	held String is MEM_ADDR_TO_OBJ: '__spec_mem_addr_to_obj';
	held String is MEM_CHECK_PTR: '__spec_mem_check_ptr';
	held String is MEM_TLS_GET_I64: '__spec_mem_tls_get_i64';
	held String is MEM_TLS_SET_I64: '__spec_mem_tls_set_i64';
	held String is SPEC_PANIC: 'spec_panic';
	held String is MEM_PANIC: '__spec_mem_panic';
	held String is SPEC_PANIC_BYTE_RANGE: 'spec_panic_byte_range';
	held String is SPEC_PANIC_CAST: 'spec_panic_cast';
	held String is CHECK_CLOSURE_ARITY: 'spec_rt_check_closure_arity';

	## Thread-local storage slot indices in `@_spec_tls_i64`.
	held Int is TLS_CONCAT_SCRATCH: 2;
	held Int is TLS_ARGC: 12;
	held Int is TLS_ARGV: 13;
	held Int is TLS_PENDING_ERROR: 15;
	held Int is TLS_DESTROY_PHASE: 16;

	## True when [callee] is a noreturn runtime panic function.
	held Function of Boolean is isPanic(String is callee){
		return callee == RuntimeSymbols:SPEC_PANIC
			|| callee == RuntimeSymbols:MEM_PANIC
			|| callee == RuntimeSymbols:SPEC_PANIC_BYTE_RANGE
			|| callee == RuntimeSymbols:SPEC_PANIC_CAST;
	}

	## True when [callee] is any pool-release runtime call.
	held Function of Boolean is isPoolRelease(String is callee){
		return callee == RuntimeSymbols:POOL_RELEASE || callee == RuntimeSymbols:POOL_RELEASE_TRANSFER;
	}

	## True when [callee] is a pool-frame entry or any pool-release call.
	held Function of Boolean is isPoolFrameOrRelease(String is callee){
		return callee == RuntimeSymbols:POOL_FRAME || RuntimeSymbols:isPoolRelease(callee: callee);
	}

	## True when [callee] claims an object onto the thread-local claim pool.
	held Function of Boolean is isPoolClaim(String is callee){
		return callee == RuntimeSymbols:CLAIM_POOL
			|| callee == RuntimeSymbols:MEM_CLAIM_POOL_ADDR
			|| callee == RuntimeSymbols:RT_BOX_GET
			|| callee == RuntimeSymbols:RT_BOX_SET
			|| callee == RuntimeSymbols:STRING_CONCAT;
	}

	## True when [callee] is a pure read-only runtime memory/math/query intrinsic that
	## cannot mutate heap memory, decrement reference counts, or escape pointers.
	held Function of Boolean is isPureReadIntrinsic(String is callee){
		return callee == '__spec_mem_obj_to_addr'
			|| callee == RuntimeSymbols:MEM_ADDR_TO_OBJ
			|| callee == RuntimeSymbols:MEM_CHECK_PTR
			|| callee == '__spec_mem_load_i64'
			|| callee == '__spec_mem_load_i32'
			|| callee == '__spec_mem_load_u32'
			|| callee == '__spec_mem_load_s32'
			|| callee == '__spec_mem_load_byte'
			|| callee == '__spec_mem_load_ptr'
			|| callee == '__spec_mem_load_f64'
			|| callee == '__spec_mem_cmp'
			|| callee == '__spec_mem_cstr_len'
			|| callee == '__spec_vtable_for'
			|| callee == 'sqrt'
			|| callee == 'sin'
			|| callee == 'cos'
			|| callee == 'tan'
			|| callee == 'fabs'
			|| callee == 'floor'
			|| callee == 'ceil'
			|| callee == 'round'
			|| callee == 'pow'
			|| callee == 'exp'
			|| callee == 'log'
			|| callee == 'log2'
			|| callee == 'log10'
			|| callee == 'spec_math_log'
			|| callee == 'spec_math_log2'
			|| callee == 'spec_math_log10'
			|| callee == RuntimeSymbols:RT_CPU_HAS_SIMD;
	}

	## Returns standard C library symbols pre-declared by every Spec runtime prelude.
	held Function of Array of String is declaredCSymbols(){
		return Array([
			'strcmp', 'strlen', 'strstr', 'snprintf', 'malloc', 'calloc', 'realloc', 'free',
			'memcpy', 'memmove', 'memset', 'memcmp',
			'sqrt', 'round', 'ceil', 'floor', 'fabs', 'fmin', 'fmax', 'fma',
			'sin', 'cos', 'tan', 'atan2', 'log', 'log2', 'pow', 'exp',
			'log10', 'cbrt', 'asin', 'acos', 'atan'
		]);
	}
}
