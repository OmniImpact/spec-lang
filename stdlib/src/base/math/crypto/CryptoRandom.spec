#! Package base:math:crypto
#! High-level OS CSPRNG helpers, UUIDv4 generation, and constant-time equality checks.

Class is CryptoRandom{
	replace [String] is namespace: ['base', 'math', 'crypto'];

	merge [[String]] is using: [
		['base', 'math', 'crypto', as Base64Url()],
		['base', 'struct', [Array, List]],
		['base', 'sys', as Mem()]
	];

	local Function of String is hexDigit(Int is nib){
		local String is digits: '0123456789abcdef';
		local Int is d: nib & 15;
		return digits:substring(start: d, end: d + 1);
	}

	## Returns [count] cryptographically secure random bytes (`0..255`) from the OS CSPRNG.
	Function of Array of Int is bytes(Int is count){
		local Array of Int is out: Array();
		if { count <= 0 } then { return out; }
		local Int is buf: Mem:alloc(bytes: count);
		local Int is rc: Mem:randomBytes(dstAddr: buf, len: count);
		local Int is i: 0;
		while { i < count } {
			local Int is b: if({ rc == 0 }, { Mem:loadByte(ptr: buf, byteOffset: i) & 255 }, { 0 });
			out:add(item: b);
			i: i + 1;
		}
		Mem:free(ptr: buf);
		return out;
	}

	## Returns [count] cryptographically secure random bytes as a `List of Byte`.
	Function of List of Byte is byteList(Int is count){
		local [Byte] is out;
		if { count <= 0 } then { return out; }
		local Int is buf: Mem:alloc(bytes: count);
		local Int is rc: Mem:randomBytes(dstAddr: buf, len: count);
		if { rc == 0 } then {
			out:adoptRawBuffer(dataPtr: buf, length: count, capacity: count);
			return out;
		}
		Mem:free(ptr: buf);
		return out;
	}

	## Returns [byteCount] random bytes encoded as lowercase hexadecimal (`2 * byteCount` chars).
	Function of String is hex(Int is byteCount){
		local Array of Int is raw: bytes(count: byteCount);
		local Array of String is parts: Array();
		local Int is i: 0;
		while { i < raw:length() } {
			local Int is b: raw:get(index: i, default: 0) & 255;
			parts:add(item: hexDigit(nib: b >> 4));
			parts:add(item: hexDigit(nib: b));
			i: i + 1;
		}
		return parts:join(separator: '');
	}

	## Returns [byteCount] random bytes encoded as an unpadded Base64URL token.
	Function of String is base64Url(Int is byteCount){
		return Base64Url:encode(data: bytes(count: byteCount));
	}

	## Generates an RFC 4122 version 4 UUID string (`xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx`).
	Function of String is uuidV4(){
		local Array of Int is raw: bytes(count: 16);
		raw:set(index: 6, item: (raw:get(index: 6, default: 0) & 15) | 64);
		raw:set(index: 8, item: (raw:get(index: 8, default: 0) & 63) | 128);
		local Array of String is parts: Array();
		local Int is i: 0;
		while { i < 16 } {
			if { i == 4 || i == 6 || i == 8 || i == 10 } then {
				parts:add(item: '-');
			}
			local Int is b: raw:get(index: i, default: 0) & 255;
			parts:add(item: hexDigit(nib: b >> 4));
			parts:add(item: hexDigit(nib: b));
			i: i + 1;
		}
		return parts:join(separator: '');
	}

	## Compares two byte arrays in constant time to prevent timing side-channels.
	Function of Boolean is constantTimeEquals(Array of Int is a, Array of Int is b){
		local Int is lenA: a:length();
		local Int is lenB: b:length();
		local Int is diff: lenA ^ lenB;
		local Int is n: if({ lenA < lenB }, { lenA }, { lenB });
		local Int is i: 0;
		while { i < n } {
			local Int is ba: a:get(index: i, default: 0) & 255;
			local Int is bb: b:get(index: i, default: 0) & 255;
			diff: diff | (ba ^ bb);
			i: i + 1;
		}
		return diff == 0;
	}

	## Compares two strings byte-for-byte in constant time.
	Function of Boolean is constantTimeEqualsStr(String is a, String is b){
		local Int is lenA: a:byteLength();
		local Int is lenB: b:byteLength();
		local Int is diff: lenA ^ lenB;
		local Int is n: if({ lenA < lenB }, { lenA }, { lenB });
		local Int is i: 0;
		while { i < n } {
			local Int is ba: a:byteAt(index: i, default: 0) & 255;
			local Int is bb: b:byteAt(index: i, default: 0) & 255;
			diff: diff | (ba ^ bb);
			i: i + 1;
		}
		return diff == 0;
	}
}
