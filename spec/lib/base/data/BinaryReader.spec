#! Package base:data
#! High-speed binary deserializer for Spec primitives, containers, [BinaryCodable] types, and introspected objects.

Class is BinaryReader{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'core', SpecError],
		['base', 'sys', as Mem()],
		['base', 'sys', as Introspection()],
		['base', 'sys', Buf],
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'data', BinaryError],
		['base', 'data', BinaryWriter],
		['base', 'data', BinaryCodecRegistry]
	];

	local String is sourceStr: '';
	local Int is dataPtr: 0;
	local Int is ownedPtr: 0;
	local Int is pos: 0;
	local Int is len: 0;
	local Array of Any is refObjects: Array();
	local Boolean is hasErr: false;
	local SpecError of BinaryError is lastErr: SpecError:init(kind: BinaryError:INVALID_FORMAT, description: '');

	## Creates a [BinaryReader] over a binary-safe [String] (e.g. from `BinaryWriter:toString` or `File:fileRead`).
	held Function of BinaryReader is fromString(String is data){
		local BinaryReader is r: BinaryReader();
		r:initFromString(data: data);
		return r;
	}

	## Creates a [BinaryReader] over a [Buf].
	held Function of BinaryReader is fromBuf(Buf is buf){
		local BinaryReader is r: BinaryReader();
		r:initFromString(data: buf as String);
		return r;
	}

	## Creates a [BinaryReader] from an `Array of Int` (0..255), e.g. from `BinaryWriter:toArray` or `Gzip:decompress`.
	held Function of BinaryReader is fromBytes(Array of Int is bytes){
		local BinaryReader is r: BinaryReader();
		r:initFromBytes(bytes: bytes);
		return r;
	}

	## Executes init from string with [data].
	Function is initFromString(String is data){
		:dispose();
		:sourceStr: data;
		local Int is sAddr: Mem:objToAddr(obj: data);
		if({ sAddr != 0 }, {
			:dataPtr: Mem:loadI64(ptr: sAddr, byteOffset: 0);
			:len: Mem:loadI64(ptr: sAddr, byteOffset: 8);
		}, {
			:dataPtr: 0;
			:len: 0;
		});
		:pos: 0;
	}

	## Executes init from bytes with [bytes].
	Function is initFromBytes(Array of Int is bytes){
		:dispose();
		local Int is count: bytes:length();
		if({ count <= 0 }, {
			:dataPtr: 0;
			:len: 0;
			:pos: 0;
			return;
		});
		:ownedPtr: Mem:alloc(bytes: count);
		:dataPtr: :ownedPtr;
		:len: count;
		:pos: 0;
		local Int is i: 0;
		while({ i < count }, {
			Mem:storeByte(ptr: :ownedPtr, byteOffset: i, val: bytes:get(index: i, default: 0) & 255);
			i: i + 1;
		});
	}

	## Frees any owned native buffer allocated by [fromBytes]. Safe to call multiple times.
	Function is dispose(){
		if({ :ownedPtr != 0 }, {
			Mem:free(ptr: :ownedPtr);
			:ownedPtr: 0;
		});
		:sourceStr: '';
		:dataPtr: 0;
		:pos: 0;
		:len: 0;
		:refObjects:clear();
		:clearError();
	}

	## Current byte read offset.
	Function of Int is position(){
		return :pos;
	}

	## Total byte length of the input buffer.
	Function of Int is length(){
		return :len;
	}

	## Remaining unread bytes.
	Function of Int is remaining(){
		return :len - :pos;
	}

	## True when at least one byte remains to be read.
	Function of Boolean is hasMore(){
		return :pos < :len;
	}

	local Function is clearError(){
		:hasErr: false;
		:lastErr: SpecError:init(kind: BinaryError:INVALID_FORMAT, description: '');
	}

	local Function is setError(BinaryError is kind, String is desc){
		if({ !:hasErr }, {
			:hasErr: true;
			:lastErr: SpecError:init(kind: kind, description: desc);
		});
	}

	local Function of Boolean is need(Int is bytes){
		if({ :pos + bytes > :len || bytes < 0 }, {
			:setError(kind: BinaryError:UNEXPECTED_EOF, desc: 'unexpected end of binary stream at offset ' . (:pos as String));
			return false;
		});
		return true;
	}

	local Function of Int is rawByte(){
		if({ !:need(bytes: 1) }, { return 0; });
		local Int is v: Mem:loadByte(ptr: :dataPtr, byteOffset: :pos);
		:pos: :pos + 1;
		return v;
	}

	local Function of Int is rawI32(){
		if({ !:need(bytes: 4) }, { return 0; });
		local Int is v: Mem:loadS32(ptr: :dataPtr, byteOffset: :pos);
		:pos: :pos + 4;
		return v;
	}

	local Function of Int is rawI64(){
		if({ !:need(bytes: 8) }, { return 0; });
		local Int is v: Mem:loadI64(ptr: :dataPtr, byteOffset: :pos);
		:pos: :pos + 8;
		return v;
	}

	local Function of Int is rawUVarint(){
		local Int is result: 0;
		local Int is shift: 0;
		while({ true }, {
			if({ shift >= 64 }, {
				:setError(kind: BinaryError:INVALID_FORMAT, desc: 'varint overflow at offset ' . (:pos as String));
				return 0;
			});
			local Int is b: :rawByte();
			if({ :hasErr }, { return 0; });
			result: result | ((b & 127) << shift);
			if({ (b & 128) == 0 }, { return result; });
			shift: shift + 7;
		});
		return result;
	}

	local Function of Int is rawVarint(){
		local Int is zz: :rawUVarint();
		if({ :hasErr }, { return 0; });
		local Int is logicalHalf: (zz >> 1) & 9223372036854775807;
		local Int is signMask: 0 - (zz & 1);
		return logicalHalf ^ signMask;
	}

	local Function of String is rawString(){
		local Int is byteLen: :rawUVarint();
		if({ :hasErr }, { return ''; });
		if({ !:need(bytes: byteLen) }, { return ''; });
		if({ byteLen == 0 }, { return ''; });
		local String is out: Mem:strFromBytes(srcAddr: :dataPtr + :pos, len: byteLen);
		:pos: :pos + byteLen;
		return out;
	}

	## Reads one unsigned byte (0..255).
	Function of Result of Int to BinaryError is readByte(){
		:clearError();
		local Int is v: :rawByte();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: v);
	}

	## Reads a boolean byte.
	Function of Result of Boolean to BinaryError is readBool(){
		:clearError();
		local Int is v: :rawByte();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: v != 0);
	}

	## Reads a 32-bit signed little-endian integer.
	Function of Result of Int to BinaryError is readI32(){
		:clearError();
		local Int is v: :rawI32();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: v);
	}

	## Reads a 64-bit signed little-endian integer.
	Function of Result of Int to BinaryError is readI64(){
		:clearError();
		local Int is v: :rawI64();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: v);
	}

	## Reads an unsigned LEB128 varint.
	Function of Result of Int to BinaryError is readUVarint(){
		:clearError();
		local Int is v: :rawUVarint();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: v);
	}

	## Reads a signed ZigZag + LEB128 varint.
	Function of Result of Int to BinaryError is readVarint(){
		:clearError();
		local Int is v: :rawVarint();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: v);
	}

	## Reads a 64-bit IEEE-754 float.
	Function of Result of Float to BinaryError is readFloat(){
		:clearError();
		local Int is bits: :rawI64();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: Mem:bitsToFloat(bits: bits));
	}

	## Reads a length-prefixed UTF-8 string.
	Function of Result of String to BinaryError is readString(){
		:clearError();
		local String is s: :rawString();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: s);
	}

	## Reads a length-prefixed byte blob as a binary-safe [String].
	Function of Result of String to BinaryError is readBytes(){
		return :readString();
	}

	## Reads and validates a magic signature and returns the format version.
	Function of Result of Int to BinaryError is readHeader(String is expectedMagic: 'SPCB'){
		:clearError();
		local Int is mLen: expectedMagic:byteLength();
		if({ !:need(bytes: mLen) }, { return Result:Err(error: :lastErr); });
		local String is got: Mem:strFromBytes(srcAddr: :dataPtr + :pos, len: mLen);
		:pos: :pos + mLen;
		if({ got != expectedMagic }, {
			:setError(kind: BinaryError:INVALID_FORMAT, desc: 'magic header mismatch: expected ' . expectedMagic . ', got ' . got);
			return Result:Err(error: :lastErr);
		});
		local Int is ver: :rawUVarint();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: ver);
	}

	local Function of Array of Any is rawArrayBody(){
		local Int is ek: :rawByte();
		local Int is count: :rawUVarint();
		if({ :hasErr }, { return Array(); });
		local Array of Any is out: Array();
		Introspection:setField(obj: out, name: 'elemKind', value: Mem:addrToObj(addr: ek));
		local Int is i: 0;
		if({ ek == 1 }, {
			while({ i < count && !:hasErr }, {
				out:add(item: :rawAny());
				i: i + 1;
			});
		}, {
			while({ i < count && !:hasErr }, {
				local Int is rawBits: :rawVarint();
				out:add(item: Mem:addrToObj(addr: rawBits));
				i: i + 1;
			});
		});
		return out;
	}

	local Function of Map of Any to Any is rawMapBody(){
		local Int is kk: :rawByte();
		local Int is vk: :rawByte();
		local Int is count: :rawUVarint();
		if({ :hasErr }, { return Map(); });
		local Map of Any to Any is out: Map(keyKind: kk, valKind: vk);
		local Int is i: 0;
		while({ i < count && !:hasErr }, {
			local Any is k: if({ kk == 0 }, { :rawAny() }, { Mem:addrToObj(addr: :rawVarint()) });
			if({ :hasErr }, { return out; });
			local Any is v: if({ vk == 1 }, { :rawAny() }, { Mem:addrToObj(addr: :rawVarint()) });
			if({ :hasErr }, { return out; });
			out:set(key: k, value: v);
			i: i + 1;
		});
		return out;
	}

	local Function of Any is rawCodableObject(){
		local String is typeName: :rawString();
		if({ :hasErr }, { return Mem:addrToObj(addr: 0); });
		if({ !BinaryCodecRegistry:has(typeName: typeName) }, {
			:setError(kind: BinaryError:UNKNOWN_TYPE, desc: 'no BinaryCodecRegistry decoder registered for ' . typeName);
			return Mem:addrToObj(addr: 0);
		});
		local Int is refSlot: :refObjects:length();
		:refObjects:add(item: Mem:addrToObj(addr: 0));
		local Function is decoder: BinaryCodecRegistry:get(typeName: typeName);
		local Any is obj: decoder(:);
		if({ !:hasErr }, {
			:refObjects:set(index: refSlot, item: obj);
		});
		return obj;
	}

	local Function of Any is rawIntrospectedObject(){
		local String is typeName: :rawString();
		local Int is fieldCount: :rawUVarint();
		if({ :hasErr }, { return Mem:addrToObj(addr: 0); });
		local Any is obj: Introspection:instantiate(className: typeName);
		if({ Mem:objToAddr(obj: obj) == 0 }, {
			:setError(kind: BinaryError:UNKNOWN_TYPE, desc: 'cannot instantiate class ' . typeName);
			return Mem:addrToObj(addr: 0);
		});
		:refObjects:add(item: obj);
		local Int is i: 0;
		while({ i < fieldCount && !:hasErr }, {
			local String is fname: :rawString();
			local Any is fval: :rawAny();
			if({ :hasErr }, { return obj; });
			if({ Introspection:hasField(obj: obj, name: fname) }, {
				Introspection:setField(obj: obj, name: fname, value: fval);
			});
			i: i + 1;
		});
		return obj;
	}

	local Function of Any is rawAny(){
		local Int is tag: :rawByte();
		if({ :hasErr }, { return Mem:addrToObj(addr: 0); });
		if({ tag == BinaryWriter:TAG_NULL }, { return Mem:addrToObj(addr: 0); });
		if({ tag == BinaryWriter:TAG_FALSE }, { return Mem:addrToObj(addr: 0); });
		if({ tag == BinaryWriter:TAG_TRUE }, { return Mem:addrToObj(addr: 1); });
		if({ tag == BinaryWriter:TAG_INT }, { return Mem:addrToObj(addr: :rawVarint()); });
		if({ tag == BinaryWriter:TAG_FLOAT }, { return Mem:addrToObj(addr: :rawI64()); });
		if({ tag == BinaryWriter:TAG_STRING || tag == BinaryWriter:TAG_BUF }, { return Mem:addrToObj(addr: Mem:objToAddr(obj: :rawString())); });
		if({ tag == BinaryWriter:TAG_ARRAY }, { return Mem:addrToObj(addr: Mem:objToAddr(obj: :rawArrayBody())); });
		if({ tag == BinaryWriter:TAG_MAP }, { return Mem:addrToObj(addr: Mem:objToAddr(obj: :rawMapBody())); });
		if({ tag == BinaryWriter:TAG_CODABLE_OBJECT }, { return :rawCodableObject(); });
		if({ tag == BinaryWriter:TAG_INTROSPECT_OBJECT }, { return :rawIntrospectedObject(); });
		if({ tag == BinaryWriter:TAG_OBJECT_REF }, {
			local Int is refId: :rawUVarint();
			if({ :hasErr }, { return Mem:addrToObj(addr: 0); });
			if({ refId < 0 || refId >= :refObjects:length() }, {
				:setError(kind: BinaryError:INVALID_FORMAT, desc: 'invalid object ref id ' . (refId as String));
				return Mem:addrToObj(addr: 0);
			});
			return :refObjects:get(index: refId, default: Mem:addrToObj(addr: 0));
		});
		:setError(kind: BinaryError:INVALID_FORMAT, desc: 'unknown binary wire tag ' . (tag as String));
		return Mem:addrToObj(addr: 0);
	}

	## Reads a tagged [Array].
	Function of Result of Array of Any to BinaryError is readArray(){
		:clearError();
		local Int is tag: :rawByte();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		if({ tag != BinaryWriter:TAG_ARRAY }, {
			:setError(kind: BinaryError:TYPE_MISMATCH, desc: 'expected TAG_ARRAY (6), got ' . (tag as String));
			return Result:Err(error: :lastErr);
		});
		local Array of Any is arr: :rawArrayBody();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: arr);
	}

	## Reads a tagged [Map].
	Function of Result of Map of Any to Any to BinaryError is readMap(){
		:clearError();
		local Int is tag: :rawByte();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		if({ tag != BinaryWriter:TAG_MAP }, {
			:setError(kind: BinaryError:TYPE_MISMATCH, desc: 'expected TAG_MAP (7), got ' . (tag as String));
			return Result:Err(error: :lastErr);
		});
		local Map of Any to Any is m: :rawMapBody();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: m);
	}

	## Reads any tagged Spec value (`null`, `Boolean`, `Int`, `Float`, [String], [Array], [Map], [BinaryCodable], or introspected class).
	Function of Result of Any to BinaryError is readAny(){
		:clearError();
		local Any is val: :rawAny();
		if({ :hasErr }, { return Result:Err(error: :lastErr); });
		return Result:Ok(value: val);
	}

	## True if the most recent read operation failed.
	Function of Boolean is hasError(){
		return :hasErr;
	}

	## Error from the most recent failed read operation.
	Function of SpecError of BinaryError is lastError(){
		return :lastErr;
	}

	## Convenience typed readers returning [default] on error (inspect [hasError] / [lastError] if needed).
	Function of Int is readByteOr(Int is default: 0){
		:clearError();
		local Int is v: :rawByte();
		return if({ :hasErr }, { default }, { v });
	}

	## Performs read bool or ([default]), returning `true` on success.
	Function of Boolean is readBoolOr(Boolean is default: false){
		:clearError();
		local Int is v: :rawByte();
		return if({ :hasErr }, { default }, { v != 0 });
	}

	## Computes/returns read i32 or (`Int`) from [default].
	Function of Int is readI32Or(Int is default: 0){
		:clearError();
		local Int is v: :rawI32();
		return if({ :hasErr }, { default }, { v });
	}

	## Computes/returns read i64 or (`Int`) from [default].
	Function of Int is readI64Or(Int is default: 0){
		:clearError();
		local Int is v: :rawI64();
		return if({ :hasErr }, { default }, { v });
	}

	## Computes/returns read u varint or (`Int`) from [default].
	Function of Int is readUVarintOr(Int is default: 0){
		:clearError();
		local Int is v: :rawUVarint();
		return if({ :hasErr }, { default }, { v });
	}

	## Computes/returns read varint or (`Int`) from [default].
	Function of Int is readVarintOr(Int is default: 0){
		:clearError();
		local Int is v: :rawVarint();
		return if({ :hasErr }, { default }, { v });
	}

	## Computes/returns read float or (`Float`) from [default].
	Function of Float is readFloatOr(Float is default: 0.0){
		:clearError();
		local Int is bits: :rawI64();
		return if({ :hasErr }, { default }, { Mem:bitsToFloat(bits: bits) });
	}

	## Computes/returns read string or (`String`) from [default].
	Function of String is readStringOr(String is default: ''){
		:clearError();
		local String is s: :rawString();
		return if({ :hasErr }, { default }, { s });
	}

	## Computes/returns read header or (`Int`) from [expectedMagic], [default].
	Function of Int is readHeaderOr(String is expectedMagic: 'SPCB', Int is default: 0){
		:clearError();
		local Int is mLen: expectedMagic:byteLength();
		if({ !:need(bytes: mLen) }, { return default; });
		local String is got: Mem:strFromBytes(srcAddr: :dataPtr + :pos, len: mLen);
		:pos: :pos + mLen;
		if({ got != expectedMagic }, {
			:setError(kind: BinaryError:INVALID_FORMAT, desc: 'magic header mismatch: expected ' . expectedMagic . ', got ' . got);
			return default;
		});
		local Int is ver: :rawUVarint();
		return if({ :hasErr }, { default }, { ver });
	}

	## Computes/returns read array or (`Array of Any`).
	Function of Array of Any is readArrayOr(){
		:clearError();
		local Int is tag: :rawByte();
		if({ :hasErr }, { return Array(); });
		if({ tag != BinaryWriter:TAG_ARRAY }, {
			:setError(kind: BinaryError:TYPE_MISMATCH, desc: 'expected TAG_ARRAY (6), got ' . (tag as String));
			return Array();
		});
		local Array of Any is arr: :rawArrayBody();
		return if({ :hasErr }, { Array() }, { arr });
	}

	## Computes/returns read map or (`Map of Any to Any`).
	Function of Map of Any to Any is readMapOr(){
		:clearError();
		local Int is tag: :rawByte();
		if({ :hasErr }, { return Map(); });
		if({ tag != BinaryWriter:TAG_MAP }, {
			:setError(kind: BinaryError:TYPE_MISMATCH, desc: 'expected TAG_MAP (7), got ' . (tag as String));
			return Map();
		});
		local Map of Any to Any is m: :rawMapBody();
		return if({ :hasErr }, { Map() }, { m });
	}

	## Computes/returns read any or (`Any`).
	Function of Any is readAnyOr(){
		:clearError();
		local Any is val: :rawAny();
		return if({ :hasErr }, { Mem:addrToObj(addr: 0) }, { val });
	}
}
