#! Package base:compress
#! IEEE 802.3 CRC-32 (Gzip/PNG/ZIP) and Adler-32 (Zlib) checksums with cached flat lookup table.

Class is Crc32{
	replace [String] is namespace: ['base', 'compress'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Mem()]
	];

	local held Int is TABLE_PTR: Crc32:buildTable();

	local held Function of Int is buildTable(){
		local Int is tbl: Mem:alloc(bytes: 256 * 4);
		if { tbl == 0 } then { return 0; }
		local Int is i: 0;
		while { i < 256 } {
			local Int is c: i;
			local Int is b: 0;
			while { b < 8 } {
				if { (c & 1) != 0 } then {
					c: ((c >> 1) ^ 3988292384) & 4294967295;
				} else {
					c: (c >> 1) & 4294967295;
				}
				b: b + 1;
			}
			Mem:storeI32(ptr: tbl, byteOffset: i * 4, val: c);
			i: i + 1;
		}
		return tbl;
	}

	## Returns the initial running CRC-32 state (`0xFFFFFFFF`).
	held Function of Int is crc32Init(){
		return 4294967295;
	}

	## Updates a running CRC-32 [crc] over [len] raw bytes starting at [dataPtr].
	held Function of Int is crc32UpdatePtr(Int is crc, Int is dataPtr, Int is len){
		if { dataPtr == 0 || len <= 0 } then { return crc; }
		local Int is tbl: Crc32:TABLE_PTR;
		local Int is c: crc & 4294967295;
		local Int is i: 0;
		if { tbl != 0 } then {
			while { i < len } {
				local Int is idx: (c ^ (Mem:loadByte(ptr: dataPtr, byteOffset: i) & 255)) & 255;
				local Int is entry: Mem:loadI32(ptr: tbl, byteOffset: idx * 4) & 4294967295;
				c: ((c >> 8) ^ entry) & 4294967295;
				i: i + 1;
			}
			return c;
		}
		while { i < len } {
			c: (c ^ (Mem:loadByte(ptr: dataPtr, byteOffset: i) & 255)) & 4294967295;
			local Int is b: 0;
			while { b < 8 } {
				if { (c & 1) != 0 } then {
					c: ((c >> 1) ^ 3988292384) & 4294967295;
				} else {
					c: (c >> 1) & 4294967295;
				}
				b: b + 1;
			}
			i: i + 1;
		}
		return c;
	}

	## Updates a running CRC-32 [crc] over raw bytes of [chunk].
	held Function of Int is crc32UpdateString(Int is crc, String is chunk){
		local Int is obj: Mem:objToAddr(obj: chunk);
		if { obj == 0 } then { return crc; }
		local Int is ptr: Mem:loadI64(ptr: obj, byteOffset: 0);
		local Int is len: Mem:loadI64(ptr: obj, byteOffset: 8);
		return Crc32:crc32UpdatePtr(crc: crc, dataPtr: ptr, len: len);
	}

	## Finalizes a running CRC-32 state [crc].
	held Function of Int is crc32Final(Int is crc){
		return (crc ^ 4294967295) & 4294967295;
	}

	## Computes the IEEE 802.3 CRC-32 checksum over byte array [data] (`0..255`).
	Function of Int is crc32(Array of Int is data){
		local Int is tbl: Crc32:TABLE_PTR;
		local Int is crc: 4294967295;
		local Int is n: data:length();
		local Int is i: 0;
		if { tbl != 0 } then {
			while { i < n } {
				local Int is idx: (crc ^ (data:get(index: i, default: 0) & 255)) & 255;
				local Int is entry: Mem:loadI32(ptr: tbl, byteOffset: idx * 4) & 4294967295;
				crc: ((crc >> 8) ^ entry) & 4294967295;
				i: i + 1;
			}
			return (crc ^ 4294967295) & 4294967295;
		}
		while { i < n } {
			crc: (crc ^ (data:get(index: i, default: 0) & 255)) & 4294967295;
			local Int is b: 0;
			while { b < 8 } {
				if { (crc & 1) != 0 } then {
					crc: ((crc >> 1) ^ 3988292384) & 4294967295;
				} else {
					crc: (crc >> 1) & 4294967295;
				}
				b: b + 1;
			}
			i: i + 1;
		}
		return (crc ^ 4294967295) & 4294967295;
	}

	## Computes the RFC 1950 Adler-32 checksum over byte array [data] (`0..255`).
	Function of Int is adler32(Array of Int is data){
		local Int is a: 1;
		local Int is b: 0;
		local Int is n: data:length();
		local Int is i: 0;
		while { i < n } {
			a: (a + (data:get(index: i, default: 0) & 255)) % 65521;
			b: (b + a) % 65521;
			i: i + 1;
		}
		return ((b << 16) | a) & 4294967295;
	}
}
