#! Package base:plugin:specnative
#! Binary codec (`.specnc`, magic `SPNC`) for serializing and deserializing
#! position-independent [LoweredChunk] native machine-code cache files.

Class is NativeChunkCodec{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'data', [BinaryReader, BinaryWriter]],
		['base', 'plugin', 'specnative', [ByteBuf, LoweredChunk, SymDataReloc, SymReloc]]
	];

	held String is MAGIC: 'SPNC';
	held Int is FORMAT_VERSION: 1;

	## Serializes [chunk] tagged with [optLevel] and [cpuTier] into a `.specnc` binary string.
	held Function of String is encodeChunk(LoweredChunk is chunk, Int is optLevel, Int is cpuTier){
		local BinaryWriter is w: ();
		w:writeHeader(magic: NativeChunkCodec:MAGIC, version: NativeChunkCodec:FORMAT_VERSION);
		w:writeUVarint(v: optLevel);
		w:writeUVarint(v: cpuTier);

		local String is codeStr: chunk:code:toRawString();
		w:writeString(s: codeStr);

		local Int is nFns: chunk:fnNames:length();
		w:writeUVarint(v: nFns);
		times nFns { (Int is i)
			w:writeString(s: chunk:fnNames:get(index: i, default: ''));
			w:writeUVarint(v: chunk:fnRelOffsets:get(index: i, default: 0));
		}

		local Int is nStrs: chunk:stringPool:length();
		w:writeUVarint(v: nStrs);
		times nStrs { (Int is i)
			w:writeString(s: chunk:stringPool:get(index: i, default: ''));
		}

		local Int is nCalls: chunk:callRelocs:length();
		w:writeUVarint(v: nCalls);
		times nCalls { (Int is i)
			local SymReloc is r: chunk:callRelocs:get(index: i);
			w:writeUVarint(v: r:patchPos);
			w:writeString(s: r:name);
		}

		local Int is nFnAddrs: chunk:fnAddrRelocs:length();
		w:writeUVarint(v: nFnAddrs);
		times nFnAddrs { (Int is i)
			local SymReloc is r: chunk:fnAddrRelocs:get(index: i);
			w:writeUVarint(v: r:patchPos);
			w:writeString(s: r:name);
		}

		local Int is nData: chunk:symDataRelocs:length();
		w:writeUVarint(v: nData);
		times nData { (Int is i)
			local SymDataReloc is r: chunk:symDataRelocs:get(index: i);
			w:writeUVarint(v: r:patchPos);
			w:writeByte(v: r:kind);
			if { r:kind == SymDataReloc:SYM } then {
				w:writeString(s: r:name);
			} else if { r:kind == SymDataReloc:F64_CONST } then {
				w:writeI64(v: r:bits);
			} else if { r:kind != SymDataReloc:F64_ABS_MASK } then {
				w:writeUVarint(v: r:bits);
			}
		}

		local String is out: w:toString();
		w:dispose();
		return out;
	}

	## Decodes a `.specnc` binary payload into a [LoweredChunk], returning an empty chunk on
	## header, version, or [expectedOptLevel]/[expectedCpuTier] mismatch.
	held Function of LoweredChunk is decodeChunk(String is data, Int is expectedOptLevel, Int is expectedCpuTier){
		local LoweredChunk is empty: ();
		if { data:byteLength() < 8 } then { return empty; }
		local BinaryReader is r: BinaryReader:fromString(data: data);
		local Int is ver: r:readHeaderOr(expectedMagic: NativeChunkCodec:MAGIC, default: -1);
		if { r:hasError() || ver != NativeChunkCodec:FORMAT_VERSION } then {
			r:dispose();
			return empty;
		}
		local Int is optLvl: r:readUVarintOr(default: -1);
		local Int is cpuT: r:readUVarintOr(default: -1);
		if { r:hasError() || optLvl != expectedOptLevel || cpuT != expectedCpuTier } then {
			r:dispose();
			return empty;
		}

		local String is codeStr: r:readStringOr(default: '');
		if { r:hasError() } then { r:dispose(); return empty; }
		local ByteBuf is code: ();
		code:writeString(text: codeStr, nulTerminate: false);

		local LoweredChunk is chunk: (code: code);
		local Int is nFns: r:readUVarintOr(default: 0);
		times nFns { (Int is _i)
			chunk:fnNames:add(item: r:readStringOr(default: ''));
			chunk:fnRelOffsets:add(item: r:readUVarintOr(default: 0));
		}

		local Int is nStrs: r:readUVarintOr(default: 0);
		times nStrs { (Int is _i)
			chunk:stringPool:add(item: r:readStringOr(default: ''));
		}

		local Int is nCalls: r:readUVarintOr(default: 0);
		times nCalls { (Int is _i)
			local Int is p: r:readUVarintOr(default: 0);
			local String is nm: r:readStringOr(default: '');
			chunk:callRelocs:add(item: SymReloc(patchPos: p, name: nm));
		}

		local Int is nFnAddrs: r:readUVarintOr(default: 0);
		times nFnAddrs { (Int is _i)
			local Int is p: r:readUVarintOr(default: 0);
			local String is nm: r:readStringOr(default: '');
			chunk:fnAddrRelocs:add(item: SymReloc(patchPos: p, name: nm));
		}

		local Int is nData: r:readUVarintOr(default: 0);
		times nData { (Int is _i)
			local Int is p: r:readUVarintOr(default: 0);
			local Int is k: r:readByteOr(default: 0);
			local String is nm: '';
			local Int is bits: 0;
			if { k == SymDataReloc:SYM } then {
				nm: r:readStringOr(default: '');
			} else if { k == SymDataReloc:F64_CONST } then {
				bits: r:readI64Or(default: 0);
			} else if { k != SymDataReloc:F64_ABS_MASK } then {
				bits: r:readUVarintOr(default: 0);
			}
			chunk:symDataRelocs:add(item: SymDataReloc(patchPos: p, kind: k, name: nm, bits: bits));
		}

		local Boolean is err: r:hasError();
		r:dispose();
		if { err } then { return empty; }
		return chunk;
	}
}
