#! Package base:fabric
#! Pure-Spec PNG encoder (8-bit RGBA, Sub filter + zlib `Deflate` + `Crc32`) and decoder
#! delegating to `base:sys:font:SbixPng`. Zero C or external library dependencies.

Class is PngCodec{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'compress', [Crc32, Deflate]],
		['base', 'fabric', PixelCanvas],
		['base', 'struct', Array],
		['base', 'sys', [File, as Mem()]],
		['base', 'sys', 'font', SbixPng]
	];

	local held Function of Int is clampByte(Int is v){
		if { v < 0 } then { return 0; }
		if { v > 255 } then { return 255; }
		return v;
	}

	local held Function of Int is adler32Ptr(Int is ptr, Int is len){
		local Int is a: 1;
		local Int is b: 0;
		local Int is i: 0;
		while { i < len } {
			local Int is chunkEnd: i + 5552;
			if { chunkEnd > len } then { chunkEnd: len; }
			while { i < chunkEnd } {
				a: a + (Mem:loadByte(ptr: ptr, byteOffset: i) & 255);
				b: b + a;
				i++;
			}
			a: a % 65521;
			b: b % 65521;
		}
		return ((b << 16) | a) & 4294967295;
	}

	local held Function is storeU32Be(Int is ptr, Int is off, Int is val){
		Mem:storeByte(ptr: ptr, byteOffset: off, val: (val >> 24) & 255);
		Mem:storeByte(ptr: ptr, byteOffset: off + 1, val: (val >> 16) & 255);
		Mem:storeByte(ptr: ptr, byteOffset: off + 2, val: (val >> 8) & 255);
		Mem:storeByte(ptr: ptr, byteOffset: off + 3, val: val & 255);
	}

	local held Function is writeChunkRaw(Int is fh, Int is t0, Int is t1, Int is t2, Int is t3, Int is dataPtr, Int is dataLen){
		local Int is hdr: Mem:alloc(bytes: 8);
		if { hdr == 0 } then { return; }
		PngCodec:storeU32Be(ptr: hdr, off: 0, val: dataLen);
		Mem:storeByte(ptr: hdr, byteOffset: 4, val: t0);
		Mem:storeByte(ptr: hdr, byteOffset: 5, val: t1);
		Mem:storeByte(ptr: hdr, byteOffset: 6, val: t2);
		Mem:storeByte(ptr: hdr, byteOffset: 7, val: t3);
		local Int is crc: Crc32:crc32Init();
		crc: Crc32:crc32UpdatePtr(crc: crc, dataPtr: hdr + 4, len: 4);
		if { dataLen > 0 && dataPtr != 0 } then {
			crc: Crc32:crc32UpdatePtr(crc: crc, dataPtr: dataPtr, len: dataLen);
		}
		crc: Crc32:crc32Final(crc: crc);
		File:rawWriteChunk(handle: fh, srcAddr: hdr, len: 8);
		if { dataLen > 0 && dataPtr != 0 } then {
			File:rawWriteChunk(handle: fh, srcAddr: dataPtr, len: dataLen);
		}
		PngCodec:storeU32Be(ptr: hdr, off: 0, val: crc);
		File:rawWriteChunk(handle: fh, srcAddr: hdr, len: 4);
		Mem:free(ptr: hdr);
	}

	local held Function is buildFilteredRgba(Int is pixelsPtr, Int is w, Int is h, Boolean is premultiplied, Int is rawPtr){
		local Int is stride: 1 + w * 4;
		local Int is y: 0;
		while { y < h } {
			local Int is rowOff: y * stride;
			Mem:storeByte(ptr: rawPtr, byteOffset: rowOff, val: 1);
			local Int is prevR: 0;
			local Int is prevG: 0;
			local Int is prevB: 0;
			local Int is prevA: 0;
			local Int is x: 0;
			while { x < w } {
				local Int is argb: Mem:loadI32(ptr: pixelsPtr, byteOffset: ((y * w) + x) * 4);
				local Int is a: (argb >> 24) & 255;
				local Int is r: (argb >> 16) & 255;
				local Int is g: (argb >> 8) & 255;
				local Int is b: argb & 255;
				if { premultiplied && a > 0 && a < 255 } then {
					local Int is half: a / 2;
					r: PngCodec:clampByte(v: (r * 255 + half) / a);
					g: PngCodec:clampByte(v: (g * 255 + half) / a);
					b: PngCodec:clampByte(v: (b * 255 + half) / a);
				} else if { premultiplied && a == 0 } then {
					r: 0; g: 0; b: 0;
				}
				local Int is outOff: rowOff + 1 + x * 4;
				Mem:storeByte(ptr: rawPtr, byteOffset: outOff, val: (r - prevR) & 255);
				Mem:storeByte(ptr: rawPtr, byteOffset: outOff + 1, val: (g - prevG) & 255);
				Mem:storeByte(ptr: rawPtr, byteOffset: outOff + 2, val: (b - prevB) & 255);
				Mem:storeByte(ptr: rawPtr, byteOffset: outOff + 3, val: (a - prevA) & 255);
				prevR: r; prevG: g; prevB: b; prevA: a;
				x++;
			}
			y++;
		}
	}

	local held Function is writeSignature(Int is fh){
		local Int is sig: Mem:alloc(bytes: 8);
		if { sig == 0 } then { return; }
		Mem:storeByte(ptr: sig, byteOffset: 0, val: 137);
		Mem:storeByte(ptr: sig, byteOffset: 1, val: 80);
		Mem:storeByte(ptr: sig, byteOffset: 2, val: 78);
		Mem:storeByte(ptr: sig, byteOffset: 3, val: 71);
		Mem:storeByte(ptr: sig, byteOffset: 4, val: 13);
		Mem:storeByte(ptr: sig, byteOffset: 5, val: 10);
		Mem:storeByte(ptr: sig, byteOffset: 6, val: 26);
		Mem:storeByte(ptr: sig, byteOffset: 7, val: 10);
		File:rawWriteChunk(handle: fh, srcAddr: sig, len: 8);
		Mem:free(ptr: sig);
	}

	local held Function is writeIhdr(Int is fh, Int is w, Int is h){
		local Int is ihdr: Mem:alloc(bytes: 13);
		if { ihdr == 0 } then { return; }
		PngCodec:storeU32Be(ptr: ihdr, off: 0, val: w);
		PngCodec:storeU32Be(ptr: ihdr, off: 4, val: h);
		Mem:storeByte(ptr: ihdr, byteOffset: 8, val: 8);
		Mem:storeByte(ptr: ihdr, byteOffset: 9, val: 6);
		Mem:storeByte(ptr: ihdr, byteOffset: 10, val: 0);
		Mem:storeByte(ptr: ihdr, byteOffset: 11, val: 0);
		Mem:storeByte(ptr: ihdr, byteOffset: 12, val: 0);
		PngCodec:writeChunkRaw(fh: fh, t0: 73, t1: 72, t2: 68, t3: 82, dataPtr: ihdr, dataLen: 13);
		Mem:free(ptr: ihdr);
	}

	## Encodes [canvas] (ARGB8888) as an 8-bit RGBA PNG file written to [path].
	## Returns `true` on success.
	held Function of Boolean is writeCanvas(PixelCanvas is canvas, String is path, Boolean is premultiplied: true){
		local Int is w: canvas:width;
		local Int is h: canvas:height;
		local Int is pxPtr: canvas:pixelsAddr();
		if { w <= 0 || h <= 0 || pxPtr == 0 } then { return false; }

		local Int is pathAddr: Mem:objToAddr(obj: path);
		if { pathAddr == 0 } then { return false; }
		local String is mode: 'wb';
		local Int is modeAddr: Mem:objToAddr(obj: mode);
		local Int is fh: File:rawOpen(
			pathCstr: Mem:loadI64(ptr: pathAddr, byteOffset: 0),
			modeCstr: Mem:loadI64(ptr: modeAddr, byteOffset: 0)
		);
		if { fh == 0 } then { return false; }

		local Int is rawLen: (1 + w * 4) * h;
		local Int is rawPtr: Mem:alloc(bytes: rawLen);
		if { rawPtr == 0 } then {
			File:rawClose(handle: fh);
			return false;
		}
		PngCodec:buildFilteredRgba(pixelsPtr: pxPtr, w: w, h: h, premultiplied: premultiplied, rawPtr: rawPtr);
		local Int is adler: PngCodec:adler32Ptr(ptr: rawPtr, len: rawLen);

		local Array of String is chunks: Array();
		local Deflate is def: ();
		local Boolean is ok: def:compressPtrStream(
			srcPtr: rawPtr,
			len: rawLen,
			onChunk: local Function(String is c){ chunks:add(item: c); }
		);
		Mem:free(ptr: rawPtr);
		if { !ok } then {
			File:rawClose(handle: fh);
			return false;
		}

		local Int is zLen: 2 + 4;
		times chunks:length() { (Int is i)
			local Int is sAddr: Mem:objToAddr(obj: chunks:get(index: i, default: ''));
			if { sAddr != 0 } then { zLen: zLen + Mem:loadI64(ptr: sAddr, byteOffset: 8); }
		}
		local Int is zPtr: Mem:alloc(bytes: zLen);
		if { zPtr == 0 } then {
			File:rawClose(handle: fh);
			return false;
		}
		Mem:storeByte(ptr: zPtr, byteOffset: 0, val: 120);
		Mem:storeByte(ptr: zPtr, byteOffset: 1, val: 156);
		local Int is off: 2;
		times chunks:length() { (Int is i)
			local String is ch: chunks:get(index: i, default: '');
			local Int is sAddr: Mem:objToAddr(obj: ch);
			if { sAddr != 0 } then {
				local Int is cp: Mem:loadI64(ptr: sAddr, byteOffset: 0);
				local Int is cl: Mem:loadI64(ptr: sAddr, byteOffset: 8);
				if { cp != 0 && cl > 0 } then {
					Mem:copy(dst: zPtr + off, src: cp, bytes: cl);
					off: off + cl;
				}
			}
		}
		PngCodec:storeU32Be(ptr: zPtr, off: off, val: adler);

		PngCodec:writeSignature(fh: fh);
		PngCodec:writeIhdr(fh: fh, w: w, h: h);
		PngCodec:writeChunkRaw(fh: fh, t0: 73, t1: 68, t2: 65, t3: 84, dataPtr: zPtr, dataLen: zLen);
		PngCodec:writeChunkRaw(fh: fh, t0: 73, t1: 69, t2: 78, t3: 68, dataPtr: 0, dataLen: 0);
		Mem:free(ptr: zPtr);
		File:rawClose(handle: fh);
		return true;
	}

	## Decodes raw PNG bytes at `[dataPtr .. dataPtr + dataLen)` into a premultiplied ARGB8888 [PixelCanvas].
	held Function of PixelCanvas is decodeToCanvas(Int is dataPtr, Int is dataLen){
		local Array of Int is dec: SbixPng:decodePngToPremulArgb(dataPtr: dataPtr, pngOff: 0, pngLen: dataLen);
		if { dec:length() < 2 } then { return PixelCanvas(width: 0, height: 0); }
		local Int is w: dec:get(index: 0, default: 0);
		local Int is h: dec:get(index: 1, default: 0);
		if { w <= 0 || h <= 0 || dec:length() < 2 + w * h } then { return PixelCanvas(width: 0, height: 0); }
		local PixelCanvas is out: (width: w, height: h);
		local Int is pxPtr: out:pixelsAddr();
		local Int is total: w * h;
		local Int is i: 0;
		while { i < total } {
			Mem:storeI32(ptr: pxPtr, byteOffset: i * 4, val: dec:get(index: 2 + i, default: 0));
			i++;
		}
		return out;
	}

	## Reads a PNG file from [path] and decodes it into a premultiplied ARGB8888 [PixelCanvas].
	held Function of PixelCanvas is readCanvas(String is path){
		local Int is pathAddr: Mem:objToAddr(obj: path);
		if { pathAddr == 0 } then { return PixelCanvas(width: 0, height: 0); }
		local String is mode: 'rb';
		local Int is modeAddr: Mem:objToAddr(obj: mode);
		local Int is fh: File:rawOpen(
			pathCstr: Mem:loadI64(ptr: pathAddr, byteOffset: 0),
			modeCstr: Mem:loadI64(ptr: modeAddr, byteOffset: 0)
		);
		if { fh == 0 } then { return PixelCanvas(width: 0, height: 0); }
		local Int is cap: 65536;
		local Int is buf: Mem:alloc(bytes: cap);
		local Int is len: 0;
		if { buf == 0 } then {
			File:rawClose(handle: fh);
			return PixelCanvas(width: 0, height: 0);
		}
		local Boolean is more: true;
		while { more } {
			if { len + 16384 > cap } then {
				cap: cap * 2;
				buf: Mem:realloc(ptr: buf, bytes: cap);
				if { buf == 0 } then {
					File:rawClose(handle: fh);
					return PixelCanvas(width: 0, height: 0);
				}
			}
			local Int is n: File:rawReadChunk(handle: fh, dstAddr: buf + len, maxBytes: cap - len);
			if { n > 0 } then { len: len + n; } else { more: false; }
		}
		File:rawClose(handle: fh);
		local PixelCanvas is out: PngCodec:decodeToCanvas(dataPtr: buf, dataLen: len);
		Mem:free(ptr: buf);
		return out;
	}
}
