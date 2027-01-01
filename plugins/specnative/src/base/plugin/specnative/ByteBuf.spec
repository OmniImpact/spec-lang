#! Package base:plugin:specnative
#! Growable byte buffer used by [X64Encoder] and [Elf64Writer].

Class is ByteBuf{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Mem()]
	];

	Array of Int is data: Array();

	## Current byte length.
	Function of Int is length(){
		return data:length();
	}

	## Appends a single byte ([v] masked to `0..255`).
	Function is writeU8(Int is v){
		data:add(item: v & 255);
	}

	## Appends a little-endian 16-bit unsigned integer.
	Function is writeU16(Int is v){
		writeU8(v: v);
		writeU8(v: v >> 8);
	}

	## Appends a little-endian 32-bit integer.
	Function is writeI32(Int is v){
		writeU8(v: v);
		writeU8(v: v >> 8);
		writeU8(v: v >> 16);
		writeU8(v: v >> 24);
	}

	## Appends a little-endian 64-bit integer.
	Function is writeU64(Int is v){
		writeU8(v: v);
		writeU8(v: v >> 8);
		writeU8(v: v >> 16);
		writeU8(v: v >> 24);
		writeU8(v: v >> 32);
		writeU8(v: v >> 40);
		writeU8(v: v >> 48);
		writeU8(v: v >> 56);
	}

	## Overwrites a little-endian 16-bit unsigned integer at byte [offset].
	Function is patchU16(Int is offset, Int is v){
		data:set(index: offset, item: v & 255);
		data:set(index: offset + 1, item: (v >> 8) & 255);
	}

	## Overwrites a little-endian 32-bit integer at byte [offset].
	Function is patchI32(Int is offset, Int is v){
		data:set(index: offset, item: v & 255);
		data:set(index: offset + 1, item: (v >> 8) & 255);
		data:set(index: offset + 2, item: (v >> 16) & 255);
		data:set(index: offset + 3, item: (v >> 24) & 255);
	}

	## Overwrites a little-endian 64-bit integer at byte [offset].
	Function is patchU64(Int is offset, Int is v){
		times 8 { (Int is i)
			data:set(index: offset + i, item: (v >> (i * 8)) & 255);
		}
	}

	## Appends all bytes of [other].
	Function is writeBuf(ByteBuf is other){
		times other:data:length() { (Int is i)
			data:add(item: other:data:get(index: i));
		}
	}

	## Appends raw UTF-8 bytes of [text], optionally followed by a NUL terminator.
	Function is writeString(String is text, Boolean is nulTerminate: false){
		times text:byteLength() { (Int is i)
			writeU8(v: text:byteAt(index: i));
		}
		if { nulTerminate } then { writeU8(v: 0); }
	}

	## Pads with zero bytes until `length()` is a multiple of [alignment].
	Function is alignTo(Int is alignment){
		if { alignment <= 1 } then { return; }
		local Int is rem: data:length() % alignment;
		if { rem != 0 } then {
			times (alignment - rem) { (Int is _i)
				writeU8(v: 0);
			}
		}
	}

	## Appends [count] zero bytes.
	Function is writeZeros(Int is count){
		times count { (Int is _i)
			writeU8(v: 0);
		}
	}

	## Returns the byte value at [index].
	Function of Int is byteAt(Int is index){
		return data:get(index: index, default: 0);
	}

	## Materializes this buffer as a raw binary [String] suitable for writing to disk.
	Function of String is toRawString(){
		local Int is n: data:length();
		if { n == 0 } then { return ''; }
		local Int is mem: Mem:alloc(bytes: n);
		if { mem == 0 } then { return ''; }
		times n { (Int is i)
			Mem:storeByte(ptr: mem, byteOffset: i, val: data:get(index: i));
		}
		local String is out: Mem:strFromBytes(srcAddr: mem, len: n);
		Mem:free(ptr: mem);
		return out;
	}
}
