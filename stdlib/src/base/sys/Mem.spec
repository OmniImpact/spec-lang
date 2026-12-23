#! Package base:sys
#! Public wrapper over the base:sysinternal:Mem LLVM intrinsic floor.
##
## Provides raw heap allocation, typed byte-offset loads and stores,
## pointer/address conversions, and atomic operations for runtime and
## container implementations in pure Spec.

Class is Mem{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sysinternal', [Mem, Pool]],
		['base', 'sys', [as Arc(), as Conditional()]]
	];

	## Minimum valid heap object address (values below this are null or unboxed scalars).
	held Int is MIN_OBJ_ADDR: 4096;
	## Byte offset of the first instance field (inline spinlock state) in runtime objects.
	held Int is LOCK_FIELD_OFFSET: 16;
	## Byte offset of the data pointer in `SpecBuf` / `Str` / `String` objects.
	held Int is BUF_DATA_OFFSET: 0;
	## Byte offset of the byte length in `SpecBuf` / `Str` / `String` objects.
	held Int is BUF_LEN_OFFSET: 8;
	## Byte offset of the lazy UTF-8 rune checkpoint table pointer in `SpecBuf` / `String`.
	held Int is BUF_CHECKPOINT_OFFSET: 40;

	## Computes/returns alloc (`Int`) from [bytes].
	Function of Int is alloc(Int is bytes){
		return base:sysinternal:Mem:alloc(bytes: bytes);
	}

	## Computes/returns realloc (`Int`) from [ptr], [bytes].
	Function of Int is realloc(Int is ptr, Int is bytes){
		return base:sysinternal:Mem:realloc(ptr: ptr, bytes: bytes);
	}

	## Executes free with [ptr].
	Function is free(Int is ptr){
		base:sysinternal:Mem:free(ptr: ptr);
	}

	## Frees [ptr] immediately when cycle pruning is idle, or defers freeing until
	## the active [Arc:prune] pass completes so concurrent graph visitors never read unmapped memory.
	Function is freeDeferred(Int is ptr){
		Arc:freeOrQuarantine(ptr: ptr, kind: 1);
	}

	## Executes copy with [dst], [src], [bytes].
	Function is copy(Int is dst, Int is src, Int is bytes){
		base:sysinternal:Mem:copy(dst: dst, src: src, bytes: bytes);
	}

	## Executes move with [dst], [src], [bytes].
	Function is move(Int is dst, Int is src, Int is bytes){
		base:sysinternal:Mem:move(dst: dst, src: src, bytes: bytes);
	}

	## Executes set with [dst], [byteVal], [bytes].
	Function is set(Int is dst, Int is byteVal, Int is bytes){
		base:sysinternal:Mem:set(dst: dst, byteVal: byteVal, bytes: bytes);
	}

	## Computes/returns cmp (`Int`) from [a], [b], [bytes].
	Function of Int is cmp(Int is a, Int is b, Int is bytes){
		return base:sysinternal:Mem:cmp(a: a, b: b, bytes: bytes);
	}

	## Computes/returns cstr len (`Int`) from [cstrAddr].
	Function of Int is cstrLen(Int is cstrAddr){
		return base:sysinternal:Mem:cstrLen(cstrAddr: cstrAddr);
	}

	## Computes/returns load i64 (`Int`) from [ptr], [byteOffset].
	Function of Int is loadI64(Int is ptr, Int is byteOffset){
		return base:sysinternal:Mem:loadI64(ptr: ptr, byteOffset: byteOffset);
	}

	## Executes store i64 with [ptr], [byteOffset], [val].
	Function is storeI64(Int is ptr, Int is byteOffset, Int is val){
		base:sysinternal:Mem:storeI64(ptr: ptr, byteOffset: byteOffset, val: val);
	}

	## Loads a 32-bit value at [ptr + byteOffset], zero-extended to 64-bit Int (alias for [loadU32]).
	Function of Int is loadI32(Int is ptr, Int is byteOffset){
		return base:sysinternal:Mem:loadI32(ptr: ptr, byteOffset: byteOffset);
	}

	## Loads an unsigned 32-bit integer at [ptr + byteOffset], zero-extended to 64-bit Int.
	Function of Int is loadU32(Int is ptr, Int is byteOffset){
		return base:sysinternal:Mem:loadU32(ptr: ptr, byteOffset: byteOffset);
	}

	## Loads a signed 32-bit integer at [ptr + byteOffset], sign-extended to 64-bit Int.
	Function of Int is loadS32(Int is ptr, Int is byteOffset){
		return base:sysinternal:Mem:loadS32(ptr: ptr, byteOffset: byteOffset);
	}

	## Executes store i32 with [ptr], [byteOffset], [val].
	Function is storeI32(Int is ptr, Int is byteOffset, Int is val){
		base:sysinternal:Mem:storeI32(ptr: ptr, byteOffset: byteOffset, val: val);
	}

	## Computes/returns load byte (`Int`) from [ptr], [byteOffset].
	Function of Int is loadByte(Int is ptr, Int is byteOffset){
		return base:sysinternal:Mem:loadByte(ptr: ptr, byteOffset: byteOffset);
	}

	## Executes store byte with [ptr], [byteOffset], [val].
	Function is storeByte(Int is ptr, Int is byteOffset, Int is val){
		base:sysinternal:Mem:storeByte(ptr: ptr, byteOffset: byteOffset, val: val);
	}

	## Loads a pointer at [ptr + byteOffset] as [Any], returning [default] if [ptr] or the loaded address is 0.
	Function of Any is loadPtr(Int is ptr, Int is byteOffset, Any is default){
		if { ptr == 0 } then { return default; }
		local Any is loaded: base:sysinternal:Mem:loadPtr(ptr: ptr, byteOffset: byteOffset);
		if { objToAddr(obj: loaded) == 0 } then { return default; }
		return loaded;
	}

	## Executes store ptr with [ptr], [byteOffset], [val].
	Function is storePtr(Int is ptr, Int is byteOffset, Any is val){
		base:sysinternal:Mem:storePtr(ptr: ptr, byteOffset: byteOffset, val: val);
	}

	## Computes/returns load f64 (`Float`) from [ptr], [byteOffset].
	Function of Float is loadF64(Int is ptr, Int is byteOffset){
		return base:sysinternal:Mem:loadF64(ptr: ptr, byteOffset: byteOffset);
	}

	## Executes store f64 with [ptr], [byteOffset], [val].
	Function is storeF64(Int is ptr, Int is byteOffset, Float is val){
		base:sysinternal:Mem:storeF64(ptr: ptr, byteOffset: byteOffset, val: val);
	}

	## Computes/returns obj to addr (`Int`) from [obj].
	Function of Int is objToAddr(Any is obj){
		return base:sysinternal:Mem:objToAddr(obj: obj);
	}

	## Converts an object address [addr] to [Any], returning [default] if [addr] is 0.
	Function of Any is addrToObj(Int is addr, Any is default){
		if { addr == 0 } then { return default; }
		return base:sysinternal:Mem:addrToObj(addr: addr);
	}

	## Converts an object address [addr] to [Any], lazily invoking [fallback] only when [addr] is 0.
	Function of Any is addrToObjOr(Int is addr, Function of Any is fallback){
		if { addr == 0 } then { return fallback(); }
		return base:sysinternal:Mem:addrToObj(addr: addr);
	}

	## Returns `true` when raw address [addr] represents a valid heap object pointer.
	Function of Boolean is isValidAddr(Int is addr){
		return addr >= Mem:MIN_OBJ_ADDR;
	}

	## Returns `true` when [obj] holds a valid heap object pointer (neither null nor an unboxed scalar).
	Function of Boolean is isValidObj(Any is obj){
		return objToAddr(obj: obj) >= Mem:MIN_OBJ_ADDR;
	}

	## Boxes a raw unboxed scalar [val] (e.g. Int, Byte, Float bits) into an [Any] slot.
	Function of Any is scalarToAny(Int is val){
		return base:sysinternal:Mem:addrToObj(addr: val);
	}

	## Returns `true` when [cb] holds a non-empty callable closure.
	Function of Boolean is hasClosure(Function is cb){
		local Int is addr: objToAddr(obj: cb);
		if { addr == 0 } then { return false; }
		return loadI64(ptr: addr, byteOffset: 0) != 0;
	}

	## Computes/returns retain addr (`Int`) from [objAddr].
	Function of Int is retainAddr(Int is objAddr){
		return base:sysinternal:Mem:retainAddr(objAddr: objAddr);
	}

	## Executes release addr with [objAddr].
	Function is releaseAddr(Int is objAddr){
		base:sysinternal:Mem:releaseAddr(objAddr: objAddr);
	}

	## Computes/returns claim pool addr (`Int`) from [objAddr].
	Function of Int is claimPoolAddr(Int is objAddr){
		return base:sysinternal:Mem:claimPoolAddr(objAddr: objAddr);
	}

	## Computes/returns str from bytes (`String`) from [srcAddr], [len].
	Function of String is strFromBytes(Int is srcAddr, Int is len){
		return base:sysinternal:Mem:strFromBytes(srcAddr: srcAddr, len: len);
	}

	## Computes/returns intern str (`String`) from [s].
	Function of String is internStr(String is s){
		return base:sysinternal:Mem:internStr(s: s);
	}

	## Executes panic with [msg].
	Function is panic(String is msg){
		base:sysinternal:Mem:panic(msg: msg);
	}

	## Computes/returns float to bits (`Int`) from [val].
	Function of Int is floatToBits(Float is val){
		return base:sysinternal:Mem:floatToBits(val: val);
	}

	## Computes/returns bits to float (`Float`) from [bits].
	Function of Float is bitsToFloat(Int is bits){
		return base:sysinternal:Mem:bitsToFloat(bits: bits);
	}

	## Computes/returns atomic load i32 (`Int`) from [addr].
	Function of Int is atomicLoadI32(Int is addr){
		return base:sysinternal:Mem:atomicLoadI32(addr: addr);
	}

	## Executes atomic store i32 with [addr], [val].
	Function is atomicStoreI32(Int is addr, Int is val){
		base:sysinternal:Mem:atomicStoreI32(addr: addr, val: val);
	}

	## Computes/returns atomic add i32 (`Int`) from [addr], [delta].
	Function of Int is atomicAddI32(Int is addr, Int is delta){
		return base:sysinternal:Mem:atomicAddI32(addr: addr, delta: delta);
	}

	## Computes/returns atomic sub i32 (`Int`) from [addr], [delta].
	Function of Int is atomicSubI32(Int is addr, Int is delta){
		return base:sysinternal:Mem:atomicSubI32(addr: addr, delta: delta);
	}

	## Computes/returns atomic load i64 (`Int`) from [addr].
	Function of Int is atomicLoadI64(Int is addr){
		return base:sysinternal:Mem:atomicLoadI64(addr: addr);
	}

	## Executes atomic store i64 with [addr], [val].
	Function is atomicStoreI64(Int is addr, Int is val){
		base:sysinternal:Mem:atomicStoreI64(addr: addr, val: val);
	}

	## Computes/returns atomic add i64 (`Int`) from [addr], [delta].
	Function of Int is atomicAddI64(Int is addr, Int is delta){
		return base:sysinternal:Mem:atomicAddI64(addr: addr, delta: delta);
	}

	## Performs atomic cas i64 ([addr], [expected], [desired]), returning `true` on success.
	Function of Boolean is atomicCasI64(Int is addr, Int is expected, Int is desired){
		return base:sysinternal:Mem:atomicCasI64(addr: addr, expected: expected, desired: desired);
	}

	## Executes call destroy with [fnPtr], [objPtr].
	Function is callDestroy(Int is fnPtr, Int is objPtr){
		base:sysinternal:Mem:callDestroy(fnPtr: fnPtr, objPtr: objPtr);
	}

	## Executes call visit cb with [cbPtr], [childAddr].
	Function is callVisitCb(Int is cbPtr, Int is childAddr){
		base:sysinternal:Mem:callVisitCb(cbPtr: cbPtr, childAddr: childAddr);
	}

	## Reclaims unreachable ARC reference cycles on demand using trial deletion.
	## Returns the number of cyclic objects reclaimed. Safe to call in multithreaded programs.
	Function of Int is prune(){
		return Arc:prune();
	}

	## Enables or disables stderr warnings when `Mem:prune()` reclaims reference cycles.
	## Overrides the `SPEC_ARC_WARN` environment variable for the current process.
	Function is setCycleWarning(Boolean is enabled){
		Arc:setCycleWarning(enabled: enabled);
	}

	## Configures automatic threshold-driven ARC cycle pruning.
	## When [enabled] is `true`, pruning triggers automatically once pending possible
	## roots reach [threshold] (with automatic backoff on live shared graphs).
	Function is setAutoPrune(Boolean is enabled, Int is threshold: 4096){
		Arc:setAutoPrune(enabled: enabled, threshold: threshold);
	}

	## Returns the approximate number of pending possible ARC cycle roots.
	Function of Int is pendingPossibleRoots(){
		return Arc:pendingPossibleRoots();
	}

	## Computes/returns call construct (`Any`) from [fnAddr].
	Function of Any is callConstruct(Int is fnAddr){
		return base:sysinternal:Mem:callConstruct(fnAddr: fnAddr);
	}

	## Computes/returns class registry addr (`Int`).
	Function of Int is classRegistryAddr(){
		return base:sysinternal:Mem:classRegistryAddr();
	}

	## Computes/returns class registry count (`Int`).
	Function of Int is classRegistryCount(){
		return base:sysinternal:Mem:classRegistryCount();
	}

	## Computes/returns held registry addr (`Int`).
	Function of Int is heldRegistryAddr(){
		return base:sysinternal:Mem:heldRegistryAddr();
	}

	## Computes/returns cstr to str (`String`) from [cstrAddr].
	Function of String is cstrToStr(Int is cstrAddr){
		return base:sysinternal:Mem:cstrToStr(cstrAddr: cstrAddr);
	}

	## Computes/returns type name of (`String`) from [obj].
	Function of String is typeNameOf(Any is obj){
		return base:sysinternal:Mem:typeNameOf(obj: obj);
	}

	## Computes/returns tls get i64 (`Int`) from [slot].
	Function of Int is tlsGetI64(Int is slot){
		return base:sysinternal:Mem:tlsGetI64(slot: slot);
	}

	## Executes tls set i64 with [slot], [val].
	Function is tlsSetI64(Int is slot, Int is val){
		base:sysinternal:Mem:tlsSetI64(slot: slot, val: val);
	}

	## Returns `true` when has pending error.
	Function of Boolean is hasPendingError(){
		return base:sysinternal:Mem:tlsGetI64(slot: 15) != 0;
	}

	## Computes/returns take pending error addr (`Int`).
	Function of Int is takePendingErrorAddr(){
		local Int is addr: base:sysinternal:Mem:tlsGetI64(slot: 15);
		if { addr != 0 } then {
			base:sysinternal:Mem:tlsSetI64(slot: 15, val: 0);
		}
		return addr;
	}

	## Executes raise pending error addr with [addr].
	Function is raisePendingErrorAddr(Int is addr){
		if { addr == 0 } then { return; }
		base:sysinternal:Mem:retainAddr(objAddr: addr);
		local Int is prev: base:sysinternal:Mem:tlsGetI64(slot: 15);
		if { prev != 0 } then {
			base:sysinternal:Mem:releaseAddr(objAddr: prev);
		}
		base:sysinternal:Mem:tlsSetI64(slot: 15, val: addr);
	}

	## Executes raise pending error with [err].
	Function is raisePendingError(Any is err){
		raisePendingErrorAddr(addr: base:sysinternal:Mem:objToAddr(obj: err));
	}

	## Computes/returns call catching (`Int`) from [action].
	Function of Int is callCatching(Function is action){
		return base:sysinternal:Pool:callCatching(action: action);
	}

	## Fills [len] bytes at raw memory address [dstAddr] from the OS CSPRNG.
	## Returns 0 on success, -1 on failure.
	Function of Int is randomBytes(Int is dstAddr, Int is len){
		return base:sysinternal:Mem:randomBytes(dstAddr: dstAddr, len: len);
	}

	## Returns `true` once any background thread has been spawned in this process.
	Function of Boolean is isMultithreaded(){
		return base:sysinternal:Mem:isMultithreaded();
	}

	## Parks the calling thread in the OS kernel for up to [timeoutMs] milliseconds
	## while the 64-bit word at [addr] still equals [expected].
	Function is waitWord(Int is addr, Int is expected, Int is timeoutMs: 10){
		base:sysinternal:Mem:waitWord(addr: addr, expected: expected, timeoutMs: timeoutMs);
	}

	## Wakes threads parked in [waitWord] on [addr].
	Function is wakeWord(Int is addr){
		base:sysinternal:Mem:wakeWord(addr: addr);
	}
}
