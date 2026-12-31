#! Package base:sys
#! ARC-managed growable native byte buffer for zero-boilerplate GPU/media/interop staging.

## Reusable growable native byte buffer with automatic ARC cleanup on destruction.
Class is NativeBuffer{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as Mem()]]
	];

	Int is ptr: 0;
	Int is capBytes: 0;
	Int is usedBytes: 0;

	## Allocates an initial native buffer when [bytes] > 0.
	replace Function is init(Int is bytes: 0){
		if { bytes > 0 } then {
			ensure(bytes: bytes);
		}
	}

	## Ensures capacity for at least [bytes] bytes, reallocating only when growing, and sets [usedBytes].
	Function of Boolean is ensure(Int is bytes){
		if { bytes <= 0 } then {
			usedBytes: 0;
			return true;
		}
		if { bytes > capBytes || ptr == 0 } then {
			if { ptr != 0 } then {
				Mem:free(ptr: ptr);
				ptr: 0;
				capBytes: 0;
			}
			ptr: Mem:alloc(bytes: bytes);
			if { ptr == 0 } then {
				usedBytes: 0;
				return false;
			}
			capBytes: bytes;
		}
		usedBytes: bytes;
		return true;
	}

	## Returns the raw native address of the buffer (`0` when unallocated).
	Function of Int is addr(){ return ptr; }

	## Returns the current capacity in bytes.
	Function of Int is capacity(){ return capBytes; }

	## Returns the active byte count set by the last [ensure] call.
	Function of Int is size(){ return usedBytes; }

	## Returns `true` when the buffer owns a non-null native allocation.
	Function of Boolean is isValid(){ return ptr != 0; }

	## Resets [usedBytes] to `0` while keeping the underlying allocation for reuse.
	Function is reset(){ usedBytes: 0; }

	## Zeroes the allocated buffer contents in place.
	Function is zero(){
		if { ptr != 0 && capBytes > 0 } then {
			Mem:set(dst: ptr, byteVal: 0, bytes: capBytes);
		}
	}

	## Packs a Spec `Float` (`f64`) as IEEE-754 `f32` at [byteOffset].
	Function is packF32At(Int is byteOffset, Float is val){
		CStructBuf:packF32At(dstAddr: ptr, byteOffset: byteOffset, val: val);
	}

	## Stores an unsigned 16-bit integer at [byteOffset] (little-endian).
	Function is packU16At(Int is byteOffset, Int is val){
		if { ptr == 0 } then { return; }
		Mem:storeByte(ptr: ptr, byteOffset: byteOffset, val: val & 255);
		Mem:storeByte(ptr: ptr, byteOffset: byteOffset + 1, val: (val >> 8) & 255);
	}

	## Stores a 32-bit integer at [byteOffset].
	Function is packI32At(Int is byteOffset, Int is val){
		if { ptr == 0 } then { return; }
		Mem:storeI32(ptr: ptr, byteOffset: byteOffset, val: val);
	}

	## Releases the underlying native memory immediately.
	Function is free(){
		if { ptr != 0 } then {
			Mem:free(ptr: ptr);
			ptr: 0;
		}
		capBytes: 0;
		usedBytes: 0;
	}

	## ARC failsafe: frees native memory if still allocated.
	Function is destroy(){
		:free();
	}
}
