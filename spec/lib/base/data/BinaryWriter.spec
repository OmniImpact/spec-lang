#! Package base:data
#! High-speed binary serializer for Spec primitives, containers, [BinaryCodable] types, and introspected objects.

Class is BinaryWriter{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', as Introspection()],
		['base', 'sys', Buf],
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'data', BinaryCodable]
	];

	held Int is TAG_NULL: 0;
	held Int is TAG_FALSE: 1;
	held Int is TAG_TRUE: 2;
	held Int is TAG_INT: 3;
	held Int is TAG_FLOAT: 4;
	held Int is TAG_STRING: 5;
	held Int is TAG_ARRAY: 6;
	held Int is TAG_MAP: 7;
	held Int is TAG_CODABLE_OBJECT: 8;
	held Int is TAG_INTROSPECT_OBJECT: 9;
	held Int is TAG_OBJECT_REF: 10;
	held Int is TAG_BUF: 11;

	local Int is bufPtr: 0;
	local Int is len: 0;
	local Int is cap: 0;
	Boolean is useRefs: false;
	local Map of Int to Int is refMap: Map(keyKind: 2, valKind: 0);
	local Int is nextRefId: 0;

	## Initializes a new [BinaryWriter] instance with [initialCapacity], [useRefs].
	replace Function is init(Int is initialCapacity: 256, Boolean is useRefs: false){
		local Int is initCap: if({ initialCapacity < 16 }, { 16 }, { initialCapacity });
		:bufPtr: Mem:alloc(bytes: initCap);
		:len: 0;
		:cap: initCap;
		:useRefs: useRefs;
		:refMap: Map(keyKind: 2, valKind: 0);
		:nextRefId: 0;
	}

	local Function is ensureCap(Int is extra){
		if({ :bufPtr == 0 }, {
			:cap: if({ extra < 256 }, { 256 }, { extra });
			:bufPtr: Mem:alloc(bytes: :cap);
			:len: 0;
			return;
		});
		local Int is needed: :len + extra;
		if({ needed <= :cap }, { return; });
		local Int is nextCap: :cap * 2;
		while({ nextCap < needed }, {
			nextCap: nextCap * 2;
		});
		:bufPtr: Mem:realloc(ptr: :bufPtr, bytes: nextCap);
		:cap: nextCap;
	}

	## Resets the write cursor to 0 without freeing the underlying buffer.
	Function is clear(){
		:len: 0;
		:refMap:clear();
		:nextRefId: 0;
	}

	## Frees the underlying native buffer. Safe to call multiple times.
	Function is dispose(){
		if({ :bufPtr != 0 }, {
			Mem:free(ptr: :bufPtr);
			:bufPtr: 0;
		});
		:len: 0;
		:cap: 0;
		:refMap:clear();
		:nextRefId: 0;
	}

	## Number of bytes currently written.
	Function of Int is length(){
		return :len;
	}

	## Writes a single unsigned byte (low 8 bits of [v]).
	Function is writeByte(Int is v){
		:ensureCap(extra: 1);
		Mem:storeByte(ptr: :bufPtr, byteOffset: :len, val: v & 255);
		:len: :len + 1;
	}

	## Writes a boolean as a single byte (0 or 1).
	Function is writeBool(Boolean is v){
		:writeByte(v: if({ v }, { 1 }, { 0 }));
	}

	## Writes a 32-bit little-endian integer.
	Function is writeI32(Int is v){
		:ensureCap(extra: 4);
		Mem:storeI32(ptr: :bufPtr, byteOffset: :len, val: v);
		:len: :len + 4;
	}

	## Writes a 64-bit little-endian integer.
	Function is writeI64(Int is v){
		:ensureCap(extra: 8);
		Mem:storeI64(ptr: :bufPtr, byteOffset: :len, val: v);
		:len: :len + 8;
	}

	## Writes an unsigned LEB128 varint (1-10 bytes).
	Function is writeUVarint(Int is v){
		local Int is u: v;
		:ensureCap(extra: 10);
		while({ true }, {
			local Int is b: u & 127;
			# Logical unsigned shift right by 7
			u: (u >> 7) & 144115188075855871;
			if({ u == 0 }, {
				Mem:storeByte(ptr: :bufPtr, byteOffset: :len, val: b);
				:len: :len + 1;
				return;
			});
			Mem:storeByte(ptr: :bufPtr, byteOffset: :len, val: b | 128);
			:len: :len + 1;
		});
	}

	## Writes a signed ZigZag + LEB128 varint.
	Function is writeVarint(Int is v){
		local Int is zz: (v << 1) ^ (v >> 63);
		:writeUVarint(v: zz);
	}

	## Writes a 64-bit IEEE-754 float.
	Function is writeFloat(Float is v){
		:writeI64(v: Mem:floatToBits(val: v));
	}

	## Writes raw bytes without a length prefix.
	Function is writeRawBytes(String is raw){
		local Int is sAddr: Mem:objToAddr(obj: raw);
		if({ sAddr == 0 }, { return; });
		local Int is sLen: Mem:loadI64(ptr: sAddr, byteOffset: 8);
		if({ sLen <= 0 }, { return; });
		local Int is sData: Mem:loadI64(ptr: sAddr, byteOffset: 0);
		:ensureCap(extra: sLen);
		Mem:copy(dst: :bufPtr + :len, src: sData, bytes: sLen);
		:len: :len + sLen;
	}

	## Writes a length-prefixed UTF-8 string.
	Function is writeString(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		if({ sAddr == 0 }, {
			:writeUVarint(v: 0);
			return;
		});
		local Int is sLen: Mem:loadI64(ptr: sAddr, byteOffset: 8);
		:writeUVarint(v: sLen);
		if({ sLen > 0 }, {
			local Int is sData: Mem:loadI64(ptr: sAddr, byteOffset: 0);
			:ensureCap(extra: sLen);
			Mem:copy(dst: :bufPtr + :len, src: sData, bytes: sLen);
			:len: :len + sLen;
		});
	}

	## Writes a length-prefixed [Buf].
	Function is writeBuf(Buf is buf){
		local Int is bAddr: Mem:objToAddr(obj: buf);
		if({ bAddr == 0 }, {
			:writeUVarint(v: 0);
			return;
		});
		local Int is bLen: Mem:loadI64(ptr: bAddr, byteOffset: 8);
		:writeUVarint(v: bLen);
		if({ bLen > 0 }, {
			local Int is bData: Mem:loadI64(ptr: bAddr, byteOffset: 0);
			:ensureCap(extra: bLen);
			Mem:copy(dst: :bufPtr + :len, src: bData, bytes: bLen);
			:len: :len + bLen;
		});
	}

	## Writes a 4-byte magic signature and format version.
	Function is writeHeader(String is magic: 'SPCB', Int is version: 1){
		:writeRawBytes(raw: magic);
		:writeUVarint(v: version);
	}

	local Function is writeArrayBody(Array of Any is arr){
		local Int is ek: Mem:objToAddr(obj: Introspection:getField(obj: arr, name: 'elemKind'));
		local Int is count: arr:length();
		:writeByte(v: ek);
		:writeUVarint(v: count);
		local Int is i: 0;
		if({ ek == 1 }, {
			while({ i < count }, {
				:writeAny(value: arr:get(index: i, default: Mem:scalarToAny(val: 0)));
				i: i + 1;
			});
		}, {
			while({ i < count }, {
				local Int is rawVal: Mem:objToAddr(obj: arr:get(index: i, default: Mem:scalarToAny(val: 0)));
				:writeVarint(v: rawVal);
				i: i + 1;
			});
		});
	}

	local Function is writeMapBody(Map of Any to Any is m){
		local Int is kk: Mem:objToAddr(obj: Introspection:getField(obj: m, name: 'keyKind'));
		local Int is vk: Mem:objToAddr(obj: Introspection:getField(obj: m, name: 'valKind'));
		local Array of Any is keys: m:keys();
		local Int is count: keys:length();
		:writeByte(v: kk);
		:writeByte(v: vk);
		:writeUVarint(v: count);
		local Int is i: 0;
		while({ i < count }, {
			local Any is k: keys:get(index: i, default: Mem:scalarToAny(val: 0));
			local Any is v: m:get(key: k, default: Mem:scalarToAny(val: 0));
			if({ kk == 0 }, {
				:writeAny(value: k);
			}, {
				:writeVarint(v: Mem:objToAddr(obj: k));
			});
			if({ vk == 1 }, {
				:writeAny(value: v);
			}, {
				:writeVarint(v: Mem:objToAddr(obj: v));
			});
			i: i + 1;
		});
	}

	local Function is writeIntrospectedObject(Any is obj, String is typeName){
		:writeString(s: typeName);
		local Array of String is fnames: Introspection:fieldNames(obj: obj);
		local Int is count: fnames:length();
		:writeUVarint(v: count);
		local Int is i: 0;
		while({ i < count }, {
			local String is fname: fnames:get(index: i, default: '');
			local String is ftype: Introspection:fieldType(obj: obj, name: fname);
			local Any is rawField: Introspection:getField(obj: obj, name: fname);
			:writeString(s: fname);
			if({ ftype == 'Int' }, {
				:writeByte(v: BinaryWriter:TAG_INT);
				:writeVarint(v: Mem:objToAddr(obj: rawField));
			}, {
				if({ ftype == 'Boolean' }, {
					:writeByte(v: if({ Mem:objToAddr(obj: rawField) != 0 }, { BinaryWriter:TAG_TRUE }, { BinaryWriter:TAG_FALSE }));
				}, {
					if({ ftype == 'Float' }, {
						:writeByte(v: BinaryWriter:TAG_FLOAT);
						:writeI64(v: Mem:objToAddr(obj: rawField));
					}, {
						:writeAny(value: rawField);
					});
				});
			});
			i: i + 1;
		});
	}

	## Writes a tagged [Array] (supporting both primitive and object element arrays).
	Function is writeArray(Array of Any is arr){
		:writeByte(v: BinaryWriter:TAG_ARRAY);
		:writeArrayBody(arr: arr);
	}

	## Writes a tagged [Map] (supporting both primitive and object keys/values).
	Function is writeMap(Map of Any to Any is map){
		:writeByte(v: BinaryWriter:TAG_MAP);
		:writeMapBody(m: map);
	}

	## Writes any Spec object: uses [BinaryCodable] when implemented, otherwise serializes fields via [Introspection].
	Function is writeObject(Any is obj){
		local Int is addr: Mem:objToAddr(obj: obj);
		if({ addr == 0 }, {
			:writeByte(v: BinaryWriter:TAG_NULL);
			return;
		});
		if({ :useRefs && :refMap:has(key: addr) }, {
			:writeByte(v: BinaryWriter:TAG_OBJECT_REF);
			:writeUVarint(v: :refMap:get(key: addr, default: 0));
			return;
		});
		if({ :useRefs }, {
			:refMap:set(key: addr, value: :nextRefId);
			:nextRefId: :nextRefId + 1;
		});
		local String is t: Introspection:typeIdentity(obj: obj);
		if({ Introspection:extendsClass(className: t, baseName: 'BinaryCodable') || Introspection:extendsClass(className: t, baseName: 'base:data:BinaryCodable') }, {
			:writeByte(v: BinaryWriter:TAG_CODABLE_OBJECT);
			:writeString(s: t);
			local BinaryCodable is codable: obj as BinaryCodable;
			codable:writeBinary(writer: :);
			return;
		});
		:writeByte(v: BinaryWriter:TAG_INTROSPECT_OBJECT);
		:writeIntrospectedObject(obj: obj, typeName: t);
	}

	## Writes any heap-allocated Spec value ([String], [Buf], [Array], [Map], [BinaryCodable], or plain class instance),
	## as well as null or small unboxed integers.
	Function is writeAny(Any is value){
		local Int is addr: Mem:objToAddr(obj: value);
		if({ addr == 0 }, {
			:writeByte(v: BinaryWriter:TAG_NULL);
			return;
		});
		if({ addr < 4096 }, {
			:writeByte(v: BinaryWriter:TAG_INT);
			:writeVarint(v: addr);
			return;
		});
		local String is t: Introspection:typeIdentity(obj: value);
		if({ t == 'String' }, {
			:writeByte(v: BinaryWriter:TAG_STRING);
			:writeString(s: value as String);
			return;
		});
		if({ t == 'Buf' }, {
			:writeByte(v: BinaryWriter:TAG_BUF);
			:writeBuf(buf: value as Buf);
			return;
		});
		if({ t == 'Array' }, {
			:writeByte(v: BinaryWriter:TAG_ARRAY);
			:writeArrayBody(arr: value as Array);
			return;
		});
		if({ t == 'Map' }, {
			:writeByte(v: BinaryWriter:TAG_MAP);
			:writeMapBody(m: value as Map);
			return;
		});
		if({ t == '' }, {
			:writeByte(v: BinaryWriter:TAG_NULL);
			return;
		});
		:writeObject(obj: value);
	}

	## Exports the written bytes as a binary-safe [String] (compatible with `File:fileWrite`).
	replace Function of String is toString(){
		if({ :bufPtr == 0 || :len <= 0 }, { return ''; });
		return Mem:strFromBytes(srcAddr: :bufPtr, len: :len);
	}

	## Exports the written bytes as an `Array of Int` (0..255), compatible with `base:compress:Gzip` and [Crc32].
	Function of Array of Int is toArray(){
		local Array of Int is out: Array();
		local Int is i: 0;
		while({ i < :len }, {
			out:add(item: Mem:loadByte(ptr: :bufPtr, byteOffset: i));
			i: i + 1;
		});
		return out;
	}
}
