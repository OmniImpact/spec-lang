#! Package base:sys
#! Explicit byte-offset C-ABI struct buffer for zero-overhead interop across
#! `base:sys:DynLib` calls (Vulkan, ALSA, FreeType, Media, OS structs).

Class is CStructBuf{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	Int is ptr: 0;
	Int is sizeBytes: 0;

	## Allocates a zero-initialized native buffer of [bytes] bytes.
	replace Function is init(Int is bytes: 0){
		if { bytes > 0 } then {
			ptr: Mem:alloc(bytes: bytes);
			if { ptr != 0 } then {
				sizeBytes: bytes;
				Mem:set(dst: ptr, byteVal: 0, bytes: bytes);
			}
		}
	}

	## Returns the raw native address of the buffer.
	Function of Int is addr(){
		return ptr;
	}

	## Zeroes the entire buffer in place.
	Function is zero(){
		if { ptr != 0 && sizeBytes > 0 } then {
			Mem:set(dst: ptr, byteVal: 0, bytes: sizeBytes);
		}
	}

	## Writes a 64-bit integer or pointer at [offset].
	Function is setI64(Int is offset, Int is val){
		if { ptr != 0 } then { Mem:storeI64(ptr: ptr, byteOffset: offset, val: val); }
	}

	## Reads a 64-bit integer or pointer at [offset].
	Function of Int is getI64(Int is offset){
		return if({ ptr != 0 }, { Mem:loadI64(ptr: ptr, byteOffset: offset) }, { 0 });
	}

	## Writes a 32-bit integer at [offset].
	Function is setI32(Int is offset, Int is val){
		if { ptr != 0 } then { Mem:storeI32(ptr: ptr, byteOffset: offset, val: val); }
	}

	## Reads an unsigned 32-bit integer at [offset].
	Function of Int is getU32(Int is offset){
		return if({ ptr != 0 }, { Mem:loadU32(ptr: ptr, byteOffset: offset) }, { 0 });
	}

	## Reads a signed 32-bit integer at [offset].
	Function of Int is getS32(Int is offset){
		return if({ ptr != 0 }, { Mem:loadS32(ptr: ptr, byteOffset: offset) }, { 0 });
	}

	## Converts a Spec `Float` (`f64`) to IEEE-754 `f32` and stores 4 bytes at [dstAddr] + [byteOffset].
	held Function is packF32At(Int is dstAddr, Int is byteOffset, Float is val){
		if { dstAddr == 0 } then { return; }
		local Int is bits64: Mem:floatToBits(val: val);
		local Int is sign: (bits64 >> 63) & 1;
		local Int is exp64: (bits64 >> 52) & 2047;
		local Int is frac64: bits64 & 4503599627370495;
		local Int is f32: match [
			{ exp64 == 2047 }: { (sign << 31) | (255 << 23) | if({ frac64 != 0 }, { (frac64 >> 29) | 1 }, { 0 }) },
			{ exp64 == 0 }:    { sign << 31 },
			else: {
				local Int is exp32: exp64 - 1023 + 127;
				match [
					{ exp32 >= 255 }: { (sign << 31) | (255 << 23) },
					{ exp32 <= 0 }:   { sign << 31 },
					else:             { (sign << 31) | (exp32 << 23) | (frac64 >> 29) }
				]
			}
		];
		Mem:storeI32(ptr: dstAddr, byteOffset: byteOffset, val: f32);
	}

	## Writes an IEEE-754 32-bit float converted from [val] at [offset].
	Function is setF32(Int is offset, Float is val){
		CStructBuf:packF32At(dstAddr: ptr, byteOffset: offset, val: val);
	}

	## Writes a 64-bit float at [offset].
	Function is setF64(Int is offset, Float is val){
		if { ptr != 0 } then { Mem:storeF64(ptr: ptr, byteOffset: offset, val: val); }
	}

	## Reads a 64-bit float at [offset].
	Function of Float is getF64(Int is offset){
		return if({ ptr != 0 }, { Mem:loadF64(ptr: ptr, byteOffset: offset) }, { 0.0 });
	}

	## Allocates a NUL-terminated UTF-8 C string copy of [s]. Caller must free via `Mem:free`.
	held Function of Int is allocCStr(String is s){
		local Int is len: s:byteLength();
		local Int is p: Mem:alloc(bytes: len + 1);
		if { p == 0 } then { return 0; }
		times len { (Int is i)
			Mem:storeByte(ptr: p, byteOffset: i, val: s:byteAt(index: i, default: 0));
		}
		Mem:storeByte(ptr: p, byteOffset: len, val: 0);
		return p;
	}

	## Frees the underlying native buffer.
	Function is free(){
		if { ptr != 0 } then {
			Mem:free(ptr: ptr);
			ptr: 0;
			sizeBytes: 0;
		}
	}
}
