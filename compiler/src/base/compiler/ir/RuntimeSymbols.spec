#! Package base:compiler:ir
#! Centralized C runtime symbol names and structural predicates shared by
#! LLVM lowering and IR optimizer passes.

Class is RuntimeSymbols{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	held String is POOL_FRAME: 'spec_pool_frame';
	held String is POOL_RELEASE: 'spec_pool_release_to';
	held String is POOL_RELEASE_TRANSFER: 'spec_pool_release_to_transfer';
	held String is CLAIM_POOL: 'spec_claim_pool';
	held String is MEM_CLAIM_POOL_ADDR: '__spec_mem_claim_pool_addr';
	held String is PAL_CPU_HAS_SIMD: 'spec_pal_cpu_has_simd';
	held String is MEM_LOAD_I64: '__spec_mem_load_i64';
	held String is MEM_COPY: '__spec_mem_copy';
	held String is MEM_STR_FROM_BYTES: '__spec_mem_str_from_bytes';
	held String is STRING_FROM_BYTES: 'spec_string_from_bytes';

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
		return callee == RuntimeSymbols:CLAIM_POOL || callee == RuntimeSymbols:MEM_CLAIM_POOL_ADDR;
	}
}
