#! Package base:struct
#! Lean growable sequence declared with [T] syntax. [Byte] is a compact byte buffer
#! (the string-builder floor); other element types use a pointer vector.

## A lean growable sequence declared with [T] syntax (e.g. [Byte], [String]).
##
## Fallible reads take a mandatory default: value used whenever there is no
## successful answer, plus an optional error: callback invoked in addition when
## a problem occurs. Bracket indexing is not provided on List; use get.
Class of Mergeable is List of T{
	replace [String] is namespace: ['base', 'struct'];

	replace [[String]] is using: [
		['base', 'core', Mergeable],
		['base', 'sys', as Mem()],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	## Inline atomic spinlock state (must remain first field, byte offset 16).
	local Int is lockState: 0;
	local Int is data: 0;
	local Int is len: 0;
	local Int is cap: 0;
	local Int is elemKind: 0;
	local Boolean is byteMode: false;

	local Function is lockSelf(){
		if { !Mem:isMultithreaded() } then { return; }
		local Int is slotAddr: Mem:objToAddr(obj: :) + 16;
		while { !Mem:atomicCasI64(addr: slotAddr, expected: 0, desired: 1) } {
		}
	}

	local Function is unlockSelf(){
		if { !Mem:isMultithreaded() } then { return; }
		Mem:atomicStoreI64(addr: Mem:objToAddr(obj: :) + 16, val: 0);
	}

	## Initializes a new [List] instance with [byteMode], [elemKind].
	replace Function is init(Boolean is byteMode: false, Int is elemKind: 0){
		:byteMode: byteMode;
		:elemKind: elemKind;
	}

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		if { data != 0 } then {
			if { !byteMode && elemKind == 1 } then {
				local Int is i: 0;
				while { i < len } {
					local Int is it: Mem:loadI64(ptr: data, byteOffset: i * 8);
					if { it != 0 } then { Mem:releaseAddr(objAddr: it); }
					i: i + 1;
				}
			}
			local Int is oldData: data;
			data: 0;
			if { byteMode } then {
				Mem:free(ptr: oldData);
			} else {
				Mem:freeDeferred(ptr: oldData - 8);
			}
		}
	}

	local Function is growObjectBuf(Int is newCap){
		local Int is raw: Mem:alloc(bytes: 8 + newCap * 8);
		Mem:storeI64(ptr: raw, byteOffset: 0, val: newCap);
		local Int is grown: raw + 8;
		local Int is oldData: data;
		if { oldData != 0 && len > 0 } then {
			Mem:copy(dst: grown, src: oldData, bytes: len * 8);
		}
		data: grown;
		cap: newCap;
		if { oldData != 0 } then {
			Mem:freeDeferred(ptr: oldData - 8);
		}
	}

	## Executes visit arc with [cb].
	Function is visitArc(Int is cb){
		:lockSelf();
		local Int is buf: data;
		if { buf != 0 && !byteMode && elemKind == 1 } then {
			local Int is bufCap: Mem:loadI64(ptr: buf, byteOffset: -8);
			local Int is n: len;
			if { n > bufCap } then { n: bufCap; }
			local Int is i: 0;
			while { i < n } {
				local Int is it: Mem:loadI64(ptr: buf, byteOffset: i * 8);
				if { it != 0 } then { Mem:callVisitCb(cbPtr: cb, childAddr: it); }
				i: i + 1;
			}
		}
		:unlockSelf();
	}

	## Returns the raw backing buffer address (for low-level I/O bridges).
	Function of Int is rawDataAddr(){
		return data;
	}

	## Returns whether this list stores packed 1-byte elements ([Byte]).
	Function of Boolean is isByteMode(){
		return byteMode;
	}

	## Adopts a newly allocated raw byte buffer into this [List of Byte].
	Function is adoptRawBuffer(Int is dataPtr, Int is length, Int is capacity){
		if { data != 0 } then {
			Mem:free(ptr: data);
		}
		data: dataPtr;
		len: length;
		cap: capacity;
	}

	local Function is appendRawBytes(Int is srcAddr, Int is count){
		if { count <= 0 || srcAddr == 0 } then { return; }
		if { len + count > cap } then {
			local Int is ncap: if({ cap == 0 }, { 16 }, { cap });
			while { ncap < len + count } { ncap: ncap * 2; }
			data: Mem:realloc(ptr: data, bytes: ncap);
			cap: ncap;
		}
		Mem:copy(dst: data + len, src: srcAddr, bytes: count);
		len: len + count;
	}

	## Appends [item] to this list. Infallible: the backing buffer grows.
	Function is push(T is item){
		local Int is itemBits: Mem:objToAddr(obj: item);
		if { byteMode } then {
			if { len >= cap } then {
				local Int is ncap: if({ cap == 0 }, { 16 }, { cap * 2 });
				data: Mem:realloc(ptr: data, bytes: ncap);
				cap: ncap;
			}
			Mem:storeByte(ptr: data, byteOffset: len, val: itemBits);
			len: len + 1;
			return;
		}
		:lockSelf();
		if { len >= cap } then {
			local Int is ncap2: if({ cap == 0 }, { 8 }, { cap * 2 });
			:growObjectBuf(newCap: ncap2);
		}
		if { elemKind == 1 && itemBits != 0 } then {
			Mem:retainAddr(objAddr: itemBits);
		}
		Mem:storeI64(ptr: data, byteOffset: len * 8, val: itemBits);
		len: len + 1;
		:unlockSelf();
	}

	## Appends the bytes of [value] to a [Byte] buffer. Infallible: the buffer grows.
	Function is appendString(String is value){
		local Int is sAddr: Mem:objToAddr(obj: value);
		if { sAddr == 0 } then { return; }
		local Int is n: Mem:loadI64(ptr: sAddr, byteOffset: 8);
		if { n <= 0 } then { return; }
		local Int is sData: Mem:loadI64(ptr: sAddr, byteOffset: 0);
		appendRawBytes(srcAddr: sData, count: n);
	}

	local Function is panicOob(String is op, Int is index){
		Mem:panic(msg: "{{op}} index out of bounds: index {{index}} for length {{len}}");
	}

	## Returns the element at [index], panicking if out of bounds.
	##
	## @param index: Zero-based position.
	Function of T is get(Int is index){
		if { index < 0 || index >= len } then {
			:panicOob(op: 'List', index: index);
			return Mem:scalarToAny(val: 0);
		}
		if { byteMode } then {
			return Mem:scalarToAny(val: Mem:loadByte(ptr: data, byteOffset: index));
		}
		local Int is valAddr: Mem:loadI64(ptr: data, byteOffset: index * 8);
		if { elemKind == 1 && valAddr != 0 } then {
			Mem:retainAddr(objAddr: valAddr);
			Mem:claimPoolAddr(objAddr: valAddr);
		}
		return Mem:scalarToAny(val: valAddr);
	}

	## Returns the element at [index], or [default] if out of bounds.
	##
	## @param index: Zero-based position.
	## @param default: Fallback value returned if [index] is out of bounds.
	Function of T is get(Int is index, T is default){
		if { index < 0 || index >= len } then {
			return default;
		}
		if { byteMode } then {
			return Mem:scalarToAny(val: Mem:loadByte(ptr: data, byteOffset: index));
		}
		local Int is valAddr: Mem:loadI64(ptr: data, byteOffset: index * 8);
		if { elemKind == 1 && valAddr != 0 } then {
			Mem:retainAddr(objAddr: valAddr);
			Mem:claimPoolAddr(objAddr: valAddr);
		}
		return Mem:scalarToAny(val: valAddr);
	}

	## Overwrites the element at [index], panicking if out of bounds.
	Function is set(Int is index, T is item){
		:lockSelf();
		if { index < 0 || index >= len } then {
			:unlockSelf();
			:panicOob(op: 'List assignment', index: index);
			return;
		}
		local Int is itemBits: Mem:objToAddr(obj: item);
		if { byteMode } then {
			Mem:storeByte(ptr: data, byteOffset: index, val: itemBits);
			:unlockSelf();
			return;
		}
		local Int is oldAddr: 0;
		if { elemKind == 1 } then {
			if { itemBits != 0 } then { Mem:retainAddr(objAddr: itemBits); }
			oldAddr: Mem:loadI64(ptr: data, byteOffset: index * 8);
		}
		Mem:storeI64(ptr: data, byteOffset: index * 8, val: itemBits);
		:unlockSelf();
		if { elemKind == 1 && oldAddr != 0 } then { Mem:releaseAddr(objAddr: oldAddr); }
	}

	## Removes and returns the last element, panicking if empty.
	Function of T is pop(){
		:lockSelf();
		if { len == 0 } then {
			:unlockSelf();
			Mem:panic(msg: 'List pop on empty list');
			return Mem:scalarToAny(val: 0);
		}
		len: len - 1;
		if { byteMode } then {
			local Int is bVal: Mem:loadByte(ptr: data, byteOffset: len);
			:unlockSelf();
			return Mem:scalarToAny(val: bVal);
		}
		local Int is valAddr: Mem:loadI64(ptr: data, byteOffset: len * 8);
		Mem:storeI64(ptr: data, byteOffset: len * 8, val: 0);
		if { elemKind == 1 && valAddr != 0 } then {
			Mem:claimPoolAddr(objAddr: valAddr);
		}
		:unlockSelf();
		return Mem:scalarToAny(val: valAddr);
	}

	## Returns the number of elements.
	Function of Int is length(){
		return len;
	}

	## Returns whether the list contains zero elements.
	Function of Boolean is isEmpty(){
		return len == 0;
	}

	## Removes all elements. Capacity is retained for byte buffers.
	Function is clear(){
		if { byteMode } then {
			len: 0;
			return;
		}
		:lockSelf();
		local Int is oldData: data;
		local Int is oldLen: len;
		data: 0;
		len: 0;
		cap: 0;
		:unlockSelf();
		if { oldData != 0 } then {
			if { elemKind == 1 } then {
				local Int is i: 0;
				while { i < oldLen } {
					local Int is elem: Mem:loadI64(ptr: oldData, byteOffset: i * 8);
					if { elem != 0 } then { Mem:releaseAddr(objAddr: elem); }
					i: i + 1;
				}
			}
			Mem:freeDeferred(ptr: oldData - 8);
		}
	}

	## Returns the buffered bytes as a string ([Byte] buffers only).
	replace Function of String is toString(){
		if { len <= 0 || data == 0 } then { return ''; }
		return Mem:strFromBytes(srcAddr: data, len: len);
	}

	## Appends all bytes of [other] into this [Byte] buffer.
	Function is appendBytes(List of Byte is other){
		local Int is n: other:length();
		if { n <= 0 } then { return; }
		local Int is oAddr: Mem:objToAddr(obj: other);
		if { Mem:objToAddr(obj: :) == oAddr } then {
			if { len + n > cap } then {
				local Int is ncap: if({ cap == 0 }, { 16 }, { cap });
				while { ncap < len + n } { ncap: ncap * 2; }
				data: Mem:realloc(ptr: data, bytes: ncap);
				cap: ncap;
			}
			Mem:move(dst: data + len, src: data, bytes: n);
			len: len + n;
			return;
		}
		appendRawBytes(srcAddr: other:rawDataAddr(), count: n);
	}

	## Appends [count] bytes starting at [start] from [other] into this [Byte] buffer.
	Function is appendRange(List of Byte is other, Int is start, Int is count){
		if { count <= 0 } then { return; }
		local Int is oLen: other:length();
		local Int is s: if({ start < 0 }, { 0 }, { start });
		if { s >= oLen } then { return; }
		local Int is n: if({ s + count > oLen }, { oLen - s }, { count });
		if { n <= 0 } then { return; }
		local Int is oAddr: Mem:objToAddr(obj: other);
		if { Mem:objToAddr(obj: :) == oAddr } then {
			if { len + n > cap } then {
				local Int is ncap: if({ cap == 0 }, { 16 }, { cap });
				while { ncap < len + n } { ncap: ncap * 2; }
				data: Mem:realloc(ptr: data, bytes: ncap);
				cap: ncap;
			}
			Mem:move(dst: data + len, src: data + s, bytes: n);
			len: len + n;
			return;
		}
		appendRawBytes(srcAddr: other:rawDataAddr() + s, count: n);
	}

	## Returns a new [List of Byte] containing bytes [start..end).
	Function of List of Byte is slice(Int is start, Int is end){
		local [Byte] is out;
		local Int is s: if({ start < 0 }, { 0 }, { start });
		local Int is e: if({ end > len }, { len }, { end });
		if { e > s && data != 0 } then {
			out:appendRawBytes(srcAddr: data + s, count: e - s);
		}
		return out;
	}

	## Appends a 16-bit big-endian unsigned integer.
	Function is pushU16BE(Int is v){
		push(item: Mem:scalarToAny(val: (v >> 8) & 255));
		push(item: Mem:scalarToAny(val: v & 255));
	}

	## Appends a 32-bit big-endian unsigned integer.
	Function is pushU32BE(Int is v){
		push(item: Mem:scalarToAny(val: (v >> 24) & 255));
		push(item: Mem:scalarToAny(val: (v >> 16) & 255));
		push(item: Mem:scalarToAny(val: (v >> 8) & 255));
		push(item: Mem:scalarToAny(val: v & 255));
	}

	## Appends a 32-bit little-endian unsigned integer.
	Function is pushU32LE(Int is v){
		push(item: Mem:scalarToAny(val: v & 255));
		push(item: Mem:scalarToAny(val: (v >> 8) & 255));
		push(item: Mem:scalarToAny(val: (v >> 16) & 255));
		push(item: Mem:scalarToAny(val: (v >> 24) & 255));
	}

	## Reads a 16-bit big-endian unsigned integer at [offset], or [default] if out of bounds.
	Function of Int is readU16BE(Int is offset, Int is default: 0){
		if { offset < 0 || offset + 2 > len || data == 0 } then { return default; }
		local Int is b0: Mem:loadByte(ptr: data, byteOffset: offset);
		local Int is b1: Mem:loadByte(ptr: data, byteOffset: offset + 1);
		return (b0 << 8) | b1;
	}

	## Reads a 32-bit big-endian unsigned integer at [offset], or [default] if out of bounds.
	Function of Int is readU32BE(Int is offset, Int is default: 0){
		if { offset < 0 || offset + 4 > len || data == 0 } then { return default; }
		local Int is b0: Mem:loadByte(ptr: data, byteOffset: offset);
		local Int is b1: Mem:loadByte(ptr: data, byteOffset: offset + 1);
		local Int is b2: Mem:loadByte(ptr: data, byteOffset: offset + 2);
		local Int is b3: Mem:loadByte(ptr: data, byteOffset: offset + 3);
		return ((b0 << 24) | (b1 << 16) | (b2 << 8) | b3) & 4294967295;
	}

	## Reads a 32-bit little-endian unsigned integer at [offset], or [default] if out of bounds.
	Function of Int is readU32LE(Int is offset, Int is default: 0){
		if { offset < 0 || offset + 4 > len || data == 0 } then { return default; }
		local Int is b0: Mem:loadByte(ptr: data, byteOffset: offset);
		local Int is b1: Mem:loadByte(ptr: data, byteOffset: offset + 1);
		local Int is b2: Mem:loadByte(ptr: data, byteOffset: offset + 2);
		local Int is b3: Mem:loadByte(ptr: data, byteOffset: offset + 3);
		return (b0 | (b1 << 8) | (b2 << 16) | (b3 << 24)) & 4294967295;
	}

	## Overwrites a 32-bit little-endian unsigned integer at [offset] if in bounds.
	Function is setU32LE(Int is offset, Int is v){
		if { offset < 0 || offset + 4 > len || data == 0 } then { return; }
		Mem:storeByte(ptr: data, byteOffset: offset, val: v & 255);
		Mem:storeByte(ptr: data, byteOffset: offset + 1, val: (v >> 8) & 255);
		Mem:storeByte(ptr: data, byteOffset: offset + 2, val: (v >> 16) & 255);
		Mem:storeByte(ptr: data, byteOffset: offset + 3, val: (v >> 24) & 255);
	}

	## Appends three 8-bit RGB channel bytes ([r], [g], [b]) to a [Byte] list.
	Function is pushRgb(Int is r, Int is g, Int is b){
		push(item: Mem:scalarToAny(val: r & 255));
		push(item: Mem:scalarToAny(val: g & 255));
		push(item: Mem:scalarToAny(val: b & 255));
	}

	## Merges all elements of [other] into this list (appending in order).
	##
	## @param other: Source list to append.
	replace Function is merge(List of T is other){
		local Int is n: other:length();
		if { n <= 0 } then { return; }
		if { byteMode } then {
			local Int is oAddr: Mem:objToAddr(obj: other);
			if { Mem:objToAddr(obj: :) == oAddr } then {
				if { len + n > cap } then {
					local Int is ncap: if({ cap == 0 }, { 16 }, { cap });
					while { ncap < len + n } { ncap: ncap * 2; }
					data: Mem:realloc(ptr: data, bytes: ncap);
					cap: ncap;
				}
				Mem:move(dst: data + len, src: data, bytes: n);
				len: len + n;
				return;
			}
			appendRawBytes(srcAddr: other:rawDataAddr(), count: n);
			return;
		}
		local Int is i: 0;
		while { i < n } {
			local Int is bits: Mem:loadI64(ptr: other:rawDataAddr(), byteOffset: i * 8);
			push(item: Mem:scalarToAny(val: bits));
			i: i + 1;
		}
	}

}
