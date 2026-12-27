#! Package base:compress
#! RFC 1951 DEFLATE compressor (LZ77 + Fixed Huffman BTYPE=01 with Stored BTYPE=00 fallback)
#! and full RFC 1951 INFLATE decompressor (BTYPE 00, 01, 10) with flat `Mem` streaming APIs.

Class is Deflate{
	replace [String] is namespace: ['base', 'compress'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Mem()]
	];

	local held Int is HASH_SIZE: 65536;
	local held Int is HASH_MASK: 65535;
	local held Int is OUT_BUF_SIZE: 65536;
	local held Int is RING_SIZE: 65536;
	local held Int is RING_HALF: 32768;
	local held Int is RING_MASK: 65535;
	local held Int is PROGRESS_STEP: 65536;

	# Flat immutable RFC 1951 lookup tables (allocated once):
	#   0..28:    LEN_BASE (29)
	#   32..60:   LEN_EXTRA (29)
	#   64..93:   DIST_BASE (30)
	#   96..125:  DIST_EXTRA (30)
	#   128..146: CL_ORDER (19)
	#   160..447: FIXED_LIT_CODE (288, already bit-reversed)
	#   448..735: FIXED_LIT_BITS (288)
	#   736..767: FIXED_DIST_CODE (32, already bit-reversed)
	local held Int is OFF_LEN_BASE: 0;
	local held Int is OFF_LEN_EXTRA: 32;
	local held Int is OFF_DIST_BASE: 64;
	local held Int is OFF_DIST_EXTRA: 96;
	local held Int is OFF_CL_ORDER: 128;
	local held Int is OFF_FIX_LIT_CODE: 160;
	local held Int is OFF_FIX_LIT_BITS: 448;
	local held Int is OFF_FIX_DIST_CODE: 736;
	local held Int is TABLES_SLOTS: 768;
	local held Int is TABLES_PTR: Deflate:buildTables();

	local held Function of Int is revBits(Int is val, Int is nBits){
		local Int is rev: 0;
		local Int is i: 0;
		while { i < nBits } {
			rev: (rev << 1) | ((val >> i) & 1);
			i: i + 1;
		}
		return rev;
	}

	local held Function is putT(Int is tbl, Int is idx, Int is val){
		Mem:storeI32(ptr: tbl, byteOffset: idx * 4, val: val);
	}

	local held Function of Int is getT(Int is idx){
		return Mem:loadI32(ptr: Deflate:TABLES_PTR, byteOffset: idx * 4);
	}

	local held Function of Int is buildTables(){
		local Int is t: Mem:alloc(bytes: Deflate:TABLES_SLOTS * 4);
		if { t == 0 } then { return 0; }
		Mem:set(dst: t, byteVal: 0, bytes: Deflate:TABLES_SLOTS * 4);

		local Array of Int is lb: Array([3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258]);
		local Array of Int is le: Array([0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0]);
		local Int is i: 0;
		while { i < 29 } {
			Deflate:putT(tbl: t, idx: Deflate:OFF_LEN_BASE + i, val: lb:get(index: i, default: 0));
			Deflate:putT(tbl: t, idx: Deflate:OFF_LEN_EXTRA + i, val: le:get(index: i, default: 0));
			i: i + 1;
		}
		local Array of Int is db: Array([
			1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385,
			513, 769, 1025, 1537, 2049, 3073, 4097, 6145, 8193, 12289, 16385, 24577
		]);
		local Array of Int is de: Array([0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13]);
		i: 0;
		while { i < 30 } {
			Deflate:putT(tbl: t, idx: Deflate:OFF_DIST_BASE + i, val: db:get(index: i, default: 0));
			Deflate:putT(tbl: t, idx: Deflate:OFF_DIST_EXTRA + i, val: de:get(index: i, default: 0));
			i: i + 1;
		}
		local Array of Int is co: Array([16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15]);
		i: 0;
		while { i < 19 } {
			Deflate:putT(tbl: t, idx: Deflate:OFF_CL_ORDER + i, val: co:get(index: i, default: 0));
			i: i + 1;
		}
		i: 0;
		while { i < 288 } {
			local Int is code: 0;
			local Int is bits: 8;
			if { i <= 143 } then {
				code: 48 + i;
				bits: 8;
			} else if { i <= 255 } then {
				code: 400 + (i - 144);
				bits: 9;
			} else if { i <= 279 } then {
				code: i - 256;
				bits: 7;
			} else {
				code: 192 + (i - 280);
				bits: 8;
			}
			Deflate:putT(tbl: t, idx: Deflate:OFF_FIX_LIT_CODE + i, val: Deflate:revBits(val: code, nBits: bits));
			Deflate:putT(tbl: t, idx: Deflate:OFF_FIX_LIT_BITS + i, val: bits);
			i: i + 1;
		}
		i: 0;
		while { i < 32 } {
			Deflate:putT(tbl: t, idx: Deflate:OFF_FIX_DIST_CODE + i, val: Deflate:revBits(val: i, nBits: 5));
			i: i + 1;
		}
		return t;
	}

	# Bit-writer state (for flat streaming compress; buffer allocated/freed inside compressPtrStream)
	local Int is wBufPtr: 0;
	local Int is wPos: 0;
	local Int is wBitBuf: 0;
	local Int is wBitCount: 0;
	local Function is wEmitChunk: local Function(String is _c){};

	# Bit-reader & ring-buffer state (for flat streaming decompress)
	local Int is rSrcPtr: 0;
	local Int is rStart: 0;
	local Int is rPos: 0;
	local Int is rEnd: 0;
	local Int is rBitBuf: 0;
	local Int is rBitCount: 0;
	local Boolean is rFailed: false;
	local Int is ringPtr: 0;
	local Int is ringPos: 0;
	local Int is totalOut: 0;
	local Function is rEmitChunk: local Function(String is _c){};
	local Function is rEmitProg: local Function(Int is _d, Int is _t){};

	local Function is flushWBuf(){
		if { wPos <= 0 } then { return; }
		local String is chunk: Mem:strFromBytes(srcAddr: wBufPtr, len: wPos);
		wPos: 0;
		local Function is cb: wEmitChunk;
		cb(chunk);
	}

	local Function is putWByte(Int is b){
		Mem:storeByte(ptr: wBufPtr, byteOffset: wPos, val: b & 255);
		wPos: wPos + 1;
		if { wPos >= Deflate:OUT_BUF_SIZE } then {
			flushWBuf();
		}
	}

	local Function is writeBits(Int is val, Int is nBits){
		wBitBuf: wBitBuf | ((val & ((1 << nBits) - 1)) << wBitCount);
		wBitCount: wBitCount + nBits;
		while { wBitCount >= 8 } {
			putWByte(b: wBitBuf);
			wBitBuf: wBitBuf >> 8;
			wBitCount: wBitCount - 8;
		}
	}

	local Function is flushWriterBits(){
		if { wBitCount > 0 } then {
			putWByte(b: wBitBuf);
			wBitBuf: 0;
			wBitCount: 0;
		}
		flushWBuf();
	}

	local Function is writeFixedLitLen(Int is sym){
		writeBits(
			val: Deflate:getT(idx: Deflate:OFF_FIX_LIT_CODE + sym),
			nBits: Deflate:getT(idx: Deflate:OFF_FIX_LIT_BITS + sym)
		);
	}

	local Function is writeMatch(Int is matchLen, Int is dist){
		local Int is li: 0;
		while { li < 28 && matchLen >= Deflate:getT(idx: Deflate:OFF_LEN_BASE + li + 1) } {
			li: li + 1;
		}
		writeFixedLitLen(sym: 257 + li);
		local Int is le: Deflate:getT(idx: Deflate:OFF_LEN_EXTRA + li);
		if { le > 0 } then {
			writeBits(val: matchLen - Deflate:getT(idx: Deflate:OFF_LEN_BASE + li), nBits: le);
		}
		local Int is di: 0;
		while { di < 29 && dist >= Deflate:getT(idx: Deflate:OFF_DIST_BASE + di + 1) } {
			di: di + 1;
		}
		writeBits(val: Deflate:getT(idx: Deflate:OFF_FIX_DIST_CODE + di), nBits: 5);
		local Int is de: Deflate:getT(idx: Deflate:OFF_DIST_EXTRA + di);
		if { de > 0 } then {
			writeBits(val: dist - Deflate:getT(idx: Deflate:OFF_DIST_BASE + di), nBits: de);
		}
	}

	local Function of Int is hash3(Int is ptr, Int is i){
		local Int is b0: Mem:loadByte(ptr: ptr, byteOffset: i) & 255;
		local Int is b1: Mem:loadByte(ptr: ptr, byteOffset: i + 1) & 255;
		local Int is b2: Mem:loadByte(ptr: ptr, byteOffset: i + 2) & 255;
		local Int is v: (b0 << 16) | (b1 << 8) | b2;
		return ((v * 2654435761) >> 16) & Deflate:HASH_MASK;
	}

	local Function of Int is matchAt(Int is srcPtr, Int is len, Int is prev, Int is i){
		local Int is b0: Mem:loadByte(ptr: srcPtr, byteOffset: i) & 255;
		local Int is b1: Mem:loadByte(ptr: srcPtr, byteOffset: i + 1) & 255;
		local Int is b2: Mem:loadByte(ptr: srcPtr, byteOffset: i + 2) & 255;
		if { (Mem:loadByte(ptr: srcPtr, byteOffset: prev) & 255) != b0 } then { return 0; }
		if { (Mem:loadByte(ptr: srcPtr, byteOffset: prev + 1) & 255) != b1 } then { return 0; }
		if { (Mem:loadByte(ptr: srcPtr, byteOffset: prev + 2) & 255) != b2 } then { return 0; }
		local Int is maxL: len - i;
		if { maxL > 258 } then { maxL: 258; }
		local Int is mLen: 3;
		while { mLen < maxL
			&& (Mem:loadByte(ptr: srcPtr, byteOffset: prev + mLen) & 255) == (Mem:loadByte(ptr: srcPtr, byteOffset: i + mLen) & 255)
		} {
			mLen: mLen + 1;
		}
		return mLen;
	}

	## Compresses [len] raw bytes at [srcPtr] as an RFC 1951 Fixed Huffman stream, invoking
	## [onChunk] with 64 KiB binary chunks and [onProgress]`(bytesIn, totalIn)`.
	Function of Boolean is compressPtrStream(
		Int is srcPtr,
		Int is len,
		Function is onChunk,
		Function is onProgress: local Function(Int is _done, Int is _total){}
	){
		if { len < 0 || (len > 0 && srcPtr == 0) || Deflate:TABLES_PTR == 0 } then { return false; }
		local Int is wb: Mem:alloc(bytes: Deflate:OUT_BUF_SIZE);
		if { wb == 0 } then { return false; }
		wBufPtr: wb;
		wPos: 0;
		wBitBuf: 0;
		wBitCount: 0;
		wEmitChunk: onChunk;

		if { len == 0 } then {
			putWByte(b: 1); putWByte(b: 0); putWByte(b: 0); putWByte(b: 255); putWByte(b: 255);
			flushWBuf();
			wBufPtr: 0;
			Mem:free(ptr: wb);
			onProgress(0, 0);
			return true;
		}

		local Int is hashPtr: Mem:alloc(bytes: Deflate:HASH_SIZE * 4);
		if { hashPtr == 0 } then {
			wBufPtr: 0;
			Mem:free(ptr: wb);
			return false;
		}
		Mem:set(dst: hashPtr, byteVal: 0, bytes: Deflate:HASH_SIZE * 4);
		writeBits(val: 1, nBits: 1);
		writeBits(val: 1, nBits: 2);

		local Int is i: 0;
		local Int is nextProg: Deflate:PROGRESS_STEP;
		while { i < len } {
			local Int is bestLen: 0;
			local Int is bestDist: 0;
			if { i + 3 <= len } then {
				local Int is h: hash3(ptr: srcPtr, i: i);
				local Int is prevPlus1: Mem:loadI32(ptr: hashPtr, byteOffset: h * 4);
				Mem:storeI32(ptr: hashPtr, byteOffset: h * 4, val: i + 1);
				local Int is prev: prevPlus1 - 1;
				local Int is dist: i - prev;
				if { prevPlus1 > 0 && dist > 0 && dist <= 32768 } then {
					bestLen: matchAt(srcPtr: srcPtr, len: len, prev: prev, i: i);
					if { bestLen >= 3 } then { bestDist: dist; }
				}
			}
			if { bestLen >= 3 } then {
				writeMatch(matchLen: bestLen, dist: bestDist);
				local Int is k: 1;
				while { k < bestLen && (i + k + 3) <= len } {
					Mem:storeI32(ptr: hashPtr, byteOffset: hash3(ptr: srcPtr, i: i + k) * 4, val: i + k + 1);
					k: k + 1;
				}
				i: i + bestLen;
			} else {
				writeFixedLitLen(sym: Mem:loadByte(ptr: srcPtr, byteOffset: i) & 255);
				i: i + 1;
			}
			if { i >= nextProg } then {
				onProgress(i, len);
				nextProg: i + Deflate:PROGRESS_STEP;
			}
		}
		writeFixedLitLen(sym: 256);
		flushWriterBits();
		onProgress(len, len);

		Mem:free(ptr: hashPtr);
		wBufPtr: 0;
		Mem:free(ptr: wb);
		return true;
	}

	## Compresses raw bytes of [input] as an RFC 1951 DEFLATE stream, emitting 64 KiB chunks to [onChunk].
	Function of Boolean is compressBytesStream(
		String is input,
		Function is onChunk,
		Function is onProgress: local Function(Int is _done, Int is _total){}
	){
		local Int is obj: Mem:objToAddr(obj: input);
		local Int is ptr: if({ obj != 0 }, { Mem:loadI64(ptr: obj, byteOffset: 0) }, { 0 });
		local Int is len: if({ obj != 0 }, { Mem:loadI64(ptr: obj, byteOffset: 8) }, { 0 });
		return compressPtrStream(srcPtr: ptr, len: len, onChunk: onChunk, onProgress: onProgress);
	}

	local Function of Int is readBits(Int is nBits){
		while { rBitCount < nBits } {
			if { rPos >= rEnd } then {
				rFailed: true;
				return 0;
			}
			local Int is b: Mem:loadByte(ptr: rSrcPtr, byteOffset: rPos) & 255;
			rPos: rPos + 1;
			rBitBuf: rBitBuf | (b << rBitCount);
			rBitCount: rBitCount + 8;
		}
		local Int is val: rBitBuf & ((1 << nBits) - 1);
		rBitBuf: rBitBuf >> nBits;
		rBitCount: rBitCount - nBits;
		return val;
	}

	local Function is alignByte(){
		local Int is drop: rBitCount & 7;
		if { drop > 0 } then {
			rBitBuf: rBitBuf >> drop;
			rBitCount: rBitCount - drop;
		}
	}

	local Function is emitRingByte(Int is b){
		Mem:storeByte(ptr: ringPtr, byteOffset: ringPos, val: b);
		ringPos: ringPos + 1;
		totalOut: totalOut + 1;
		if { ringPos == Deflate:RING_HALF } then {
			local Function is cb1: rEmitChunk;
			local Function is pr1: rEmitProg;
			cb1(Mem:strFromBytes(srcAddr: ringPtr, len: Deflate:RING_HALF));
			pr1(rPos - rStart, rEnd - rStart);
		} else if { ringPos == Deflate:RING_SIZE } then {
			local Function is cb2: rEmitChunk;
			local Function is pr2: rEmitProg;
			cb2(Mem:strFromBytes(srcAddr: ringPtr + Deflate:RING_HALF, len: Deflate:RING_HALF));
			pr2(rPos - rStart, rEnd - rStart);
			ringPos: 0;
		}
	}

	local Function is buildHuffFlat(Int is lensPtr, Int is lensCount, Int is countsPtr, Int is symsPtr, Int is offsPtr){
		Mem:set(dst: countsPtr, byteVal: 0, bytes: 16 * 4);
		local Int is i: 0;
		while { i < lensCount } {
			local Int is l: Mem:loadI32(ptr: lensPtr, byteOffset: i * 4);
			if { l > 0 && l < 16 } then {
				local Int is c: Mem:loadI32(ptr: countsPtr, byteOffset: l * 4);
				Mem:storeI32(ptr: countsPtr, byteOffset: l * 4, val: c + 1);
			}
			i: i + 1;
		}
		local Int is total: 0;
		i: 1;
		while { i < 16 } {
			Mem:storeI32(ptr: offsPtr, byteOffset: i * 4, val: total);
			total: total + Mem:loadI32(ptr: countsPtr, byteOffset: i * 4);
			i: i + 1;
		}
		i: 0;
		while { i < lensCount } {
			local Int is l2: Mem:loadI32(ptr: lensPtr, byteOffset: i * 4);
			if { l2 > 0 && l2 < 16 } then {
				local Int is p: Mem:loadI32(ptr: offsPtr, byteOffset: l2 * 4);
				Mem:storeI32(ptr: symsPtr, byteOffset: p * 4, val: i);
				Mem:storeI32(ptr: offsPtr, byteOffset: l2 * 4, val: p + 1);
			}
			i: i + 1;
		}
	}

	local Function of Int is decodeSymFlat(Int is countsPtr, Int is symsPtr){
		local Int is code: 0;
		local Int is first: 0;
		local Int is index: 0;
		local Int is len: 1;
		while { len < 16 } {
			code: (code << 1) | readBits(nBits: 1);
			if { rFailed } then { return -1; }
			local Int is c: Mem:loadI32(ptr: countsPtr, byteOffset: len * 4);
			if { code - c < first } then {
				return Mem:loadI32(ptr: symsPtr, byteOffset: (index + (code - first)) * 4);
			}
			index: index + c;
			first: (first + c) << 1;
			len: len + 1;
		}
		return -1;
	}

	local Function of Boolean is readDynamicTablesFlat(Int is scratch, Int is litLens, Int is distLens){
		local Int is clLens: scratch;
		local Int is clCounts: scratch + 80;
		local Int is clSyms: scratch + 144;
		local Int is offs: scratch + 224;
		local Int is allLens: scratch + 288;

		local Int is hlit: readBits(nBits: 5) + 257;
		local Int is hdist: readBits(nBits: 5) + 1;
		local Int is hclen: readBits(nBits: 4) + 4;
		if { rFailed || hlit > 286 || hdist > 30 } then { return false; }
		Mem:set(dst: clLens, byteVal: 0, bytes: 19 * 4);
		local Int is ci: 0;
		while { ci < hclen } {
			local Int is slot: Deflate:getT(idx: Deflate:OFF_CL_ORDER + ci);
			Mem:storeI32(ptr: clLens, byteOffset: slot * 4, val: readBits(nBits: 3));
			ci: ci + 1;
		}
		if { rFailed } then { return false; }
		buildHuffFlat(lensPtr: clLens, lensCount: 19, countsPtr: clCounts, symsPtr: clSyms, offsPtr: offs);

		local Int is totalCodes: hlit + hdist;
		local Int is alLen: 0;
		while { alLen < totalCodes } {
			local Int is sym: decodeSymFlat(countsPtr: clCounts, symsPtr: clSyms);
			if { sym < 0 } then { return false; }
			if { sym < 16 } then {
				Mem:storeI32(ptr: allLens, byteOffset: alLen * 4, val: sym);
				alLen: alLen + 1;
			} else {
				local Int is rep: 0;
				local Int is fillVal: 0;
				if { sym == 16 } then {
					rep: readBits(nBits: 2) + 3;
					if { alLen > 0 } then { fillVal: Mem:loadI32(ptr: allLens, byteOffset: (alLen - 1) * 4); }
				} else if { sym == 17 } then {
					rep: readBits(nBits: 3) + 3;
				} else {
					rep: readBits(nBits: 7) + 11;
				}
				if { rFailed } then { return false; }
				local Int is ri: 0;
				while { ri < rep && alLen < totalCodes } {
					Mem:storeI32(ptr: allLens, byteOffset: alLen * 4, val: fillVal);
					alLen: alLen + 1;
					ri: ri + 1;
				}
			}
		}
		Mem:set(dst: litLens, byteVal: 0, bytes: 288 * 4);
		Mem:set(dst: distLens, byteVal: 0, bytes: 32 * 4);
		local Int is ai: 0;
		while { ai < hlit } {
			Mem:storeI32(ptr: litLens, byteOffset: ai * 4, val: Mem:loadI32(ptr: allLens, byteOffset: ai * 4));
			ai: ai + 1;
		}
		ai: 0;
		while { ai < hdist } {
			Mem:storeI32(ptr: distLens, byteOffset: ai * 4, val: Mem:loadI32(ptr: allLens, byteOffset: (hlit + ai) * 4));
			ai: ai + 1;
		}
		return true;
	}

	local Function of Boolean is readStoredBlock(){
		alignByte();
		local Int is slen: readBits(nBits: 16);
		local Int is _nlen: readBits(nBits: 16);
		if { rFailed } then { return false; }
		local Int is si: 0;
		while { si < slen } {
			local Int is sb: readBits(nBits: 8);
			if { rFailed } then { return false; }
			emitRingByte(b: sb);
			si: si + 1;
		}
		return true;
	}

	local Function of Boolean is copyMatchFlat(Int is lIdx, Int is distCounts, Int is distSyms){
		if { lIdx < 0 || lIdx >= 29 } then { return false; }
		local Int is mLen: Deflate:getT(idx: Deflate:OFF_LEN_BASE + lIdx) + readBits(nBits: Deflate:getT(idx: Deflate:OFF_LEN_EXTRA + lIdx));
		local Int is dSym: decodeSymFlat(countsPtr: distCounts, symsPtr: distSyms);
		if { rFailed || dSym < 0 || dSym >= 30 } then { return false; }
		local Int is dist: Deflate:getT(idx: Deflate:OFF_DIST_BASE + dSym) + readBits(nBits: Deflate:getT(idx: Deflate:OFF_DIST_EXTRA + dSym));
		if { rFailed || dist <= 0 || dist > totalOut } then { return false; }
		local Int is mi: 0;
		while { mi < mLen } {
			local Int is srcIdx: (ringPos - dist) & Deflate:RING_MASK;
			emitRingByte(b: Mem:loadByte(ptr: ringPtr, byteOffset: srcIdx) & 255);
			mi: mi + 1;
		}
		return true;
	}

	local Function of Boolean is decodeHuffmanBlockFlat(
		Int is btype, Int is scratch, Int is litLens, Int is distLens,
		Int is litCounts, Int is litSyms, Int is distCounts, Int is distSyms, Int is offs
	){
		if { btype == 1 } then {
			local Int is k: 0;
			while { k <= 143 } { Mem:storeI32(ptr: litLens, byteOffset: k * 4, val: 8); k: k + 1; }
			while { k <= 255 } { Mem:storeI32(ptr: litLens, byteOffset: k * 4, val: 9); k: k + 1; }
			while { k <= 279 } { Mem:storeI32(ptr: litLens, byteOffset: k * 4, val: 7); k: k + 1; }
			while { k <= 287 } { Mem:storeI32(ptr: litLens, byteOffset: k * 4, val: 8); k: k + 1; }
			k: 0;
			while { k < 32 } { Mem:storeI32(ptr: distLens, byteOffset: k * 4, val: 5); k: k + 1; }
		} else if { btype == 2 } then {
			if { !readDynamicTablesFlat(scratch: scratch, litLens: litLens, distLens: distLens) } then { return false; }
		} else {
			return false;
		}
		buildHuffFlat(lensPtr: litLens, lensCount: 288, countsPtr: litCounts, symsPtr: litSyms, offsPtr: offs);
		buildHuffFlat(lensPtr: distLens, lensCount: 32, countsPtr: distCounts, symsPtr: distSyms, offsPtr: offs);
		while { true } {
			local Int is s: decodeSymFlat(countsPtr: litCounts, symsPtr: litSyms);
			if { s < 0 } then { return false; }
			if { s == 256 } then { return true; }
			if { s < 256 } then {
				emitRingByte(b: s);
			} else if { !copyMatchFlat(lIdx: s - 257, distCounts: distCounts, distSyms: distSyms) } then {
				return false;
			}
		}
		return true;
	}

	## Decompresses an RFC 1951 DEFLATE byte slice `[startOffset, endOffset)` at [srcPtr], streaming
	## contiguous 32 KiB chunks from a 64 KiB ring buffer to [onChunk] and reporting compressed
	## input progress to [onProgress]`(bytesIn, totalIn)`.
	## Returns total decompressed byte count on success, or `-1` on error.
	Function of Int is decompressPtrStream(
		Int is srcPtr,
		Int is startOffset,
		Int is endOffset,
		Function is onChunk,
		Function is onProgress: local Function(Int is _done, Int is _total){}
	){
		if { srcPtr == 0 || startOffset < 0 || endOffset < startOffset || Deflate:TABLES_PTR == 0 } then { return -1; }

		# Allocate one contiguous work slab:
		#   ring(65536) + litLens(1152) + distLens(128) + litCounts(64) + litSyms(1152)
		#   + distCounts(64) + distSyms(128) + offs(64) + scratch(1600) = 69888 bytes
		local Int is slab: Mem:alloc(bytes: 69888);
		if { slab == 0 } then { return -1; }
		ringPtr: slab;
		local Int is litLens: slab + 65536;
		local Int is distLens: slab + 66688;
		local Int is litCounts: slab + 66816;
		local Int is litSyms: slab + 66880;
		local Int is distCounts: slab + 68032;
		local Int is distSyms: slab + 68096;
		local Int is offs: slab + 68224;
		local Int is scratch: slab + 68288;

		rSrcPtr: srcPtr;
		rStart: startOffset;
		rPos: startOffset;
		rEnd: endOffset;
		rBitBuf: 0;
		rBitCount: 0;
		rFailed: false;
		ringPos: 0;
		totalOut: 0;
		rEmitChunk: onChunk;
		rEmitProg: onProgress;

		local Boolean is ok: true;
		local Boolean is done: false;
		while { !done && ok } {
			local Int is bfinal: readBits(nBits: 1);
			local Int is btype: readBits(nBits: 2);
			if { rFailed } then {
				ok: false;
			} else if { btype == 0 } then {
				ok: readStoredBlock();
			} else {
				ok: decodeHuffmanBlockFlat(
					btype: btype, scratch: scratch, litLens: litLens, distLens: distLens,
					litCounts: litCounts, litSyms: litSyms, distCounts: distCounts, distSyms: distSyms, offs: offs
				);
			}
			if { bfinal != 0 } then { done: true; }
		}
		if { ok } then {
			if { ringPos > Deflate:RING_HALF } then {
				onChunk(Mem:strFromBytes(srcAddr: ringPtr + Deflate:RING_HALF, len: ringPos - Deflate:RING_HALF));
			} else if { ringPos > 0 && ringPos < Deflate:RING_HALF } then {
				onChunk(Mem:strFromBytes(srcAddr: ringPtr, len: ringPos));
			}
			onProgress(endOffset - startOffset, endOffset - startOffset);
		}
		ringPtr: 0;
		Mem:free(ptr: slab);
		return if({ ok }, { totalOut }, { -1 });
	}

	## Compresses [data] using RFC 1951 LZ77 + Fixed Huffman (falling back to Stored if smaller).
	Function of Array of Int is compress(Array of Int is data){
		local Int is n: data:length();
		local Int is srcPtr: if({ n > 0 }, { Mem:alloc(bytes: n) }, { 0 });
		if { n > 0 && srcPtr == 0 } then { return Array(); }
		local Int is i: 0;
		while { i < n } {
			Mem:storeByte(ptr: srcPtr, byteOffset: i, val: data:get(index: i, default: 0) & 255);
			i: i + 1;
		}
		local Array of Int is out: Array();
		compressPtrStream(srcPtr: srcPtr, len: n, onChunk: local Function(String is chunk){
			local Int is cObj: Mem:objToAddr(obj: chunk);
			local Int is cPtr: if({ cObj != 0 }, { Mem:loadI64(ptr: cObj, byteOffset: 0) }, { 0 });
			local Int is cLen: if({ cObj != 0 }, { Mem:loadI64(ptr: cObj, byteOffset: 8) }, { 0 });
			local Int is ci: 0;
			while { ci < cLen } {
				out:add(item: Mem:loadByte(ptr: cPtr, byteOffset: ci) & 255);
				ci: ci + 1;
			}
		});
		if { srcPtr != 0 } then { Mem:free(ptr: srcPtr); }
		local Int is storedEst: n + 5 * ((n / 65535) + 1);
		if { out:length() > storedEst } then {
			local Array of Int is st: Array();
			local Int is off: 0;
			if { n == 0 } then {
				st:add(item: 1); st:add(item: 0); st:add(item: 0); st:add(item: 255); st:add(item: 255);
				return st;
			}
			while { off < n } {
				local Int is chunk: n - off;
				if { chunk > 65535 } then { chunk: 65535; }
				st:add(item: if({ off + chunk >= n }, { 1 }, { 0 }));
				st:add(item: chunk & 255);
				st:add(item: (chunk >> 8) & 255);
				local Int is nlen: (~chunk) & 65535;
				st:add(item: nlen & 255);
				st:add(item: (nlen >> 8) & 255);
				local Int is j: 0;
				while { j < chunk } {
					st:add(item: data:get(index: off + j, default: 0) & 255);
					j: j + 1;
				}
				off: off + chunk;
			}
			return st;
		}
		return out;
	}

	## Decompresses an RFC 1951 DEFLATE stream [data] (supports BTYPE 00, 01, and 10).
	Function of Array of Int is decompress(Array of Int is data){
		local Int is n: data:length();
		if { n == 0 } then { return Array(); }
		local Int is srcPtr: Mem:alloc(bytes: n);
		if { srcPtr == 0 } then { return Array(); }
		local Int is i: 0;
		while { i < n } {
			Mem:storeByte(ptr: srcPtr, byteOffset: i, val: data:get(index: i, default: 0) & 255);
			i: i + 1;
		}
		local Array of Int is out: Array();
		decompressPtrStream(srcPtr: srcPtr, startOffset: 0, endOffset: n, onChunk: local Function(String is chunk){
			local Int is cObj: Mem:objToAddr(obj: chunk);
			local Int is cPtr: if({ cObj != 0 }, { Mem:loadI64(ptr: cObj, byteOffset: 0) }, { 0 });
			local Int is cLen: if({ cObj != 0 }, { Mem:loadI64(ptr: cObj, byteOffset: 8) }, { 0 });
			local Int is ci: 0;
			while { ci < cLen } {
				out:add(item: Mem:loadByte(ptr: cPtr, byteOffset: ci) & 255);
				ci: ci + 1;
			}
		});
		Mem:free(ptr: srcPtr);
		return out;
	}
}
