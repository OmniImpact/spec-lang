#! Package base:compress
#! RFC 1952 Gzip and RFC 1950 Zlib compression/decompression wrappers over [Deflate] and [Crc32],
#! with raw-byte streaming and background-thread file extraction helpers.

Class is Gzip{
	replace [String] is namespace: ['base', 'compress'];

	merge [[String]] is using: [
		['base', 'compress', [CompressError, Deflate]],
		['base', 'compress', as Crc32()],
		['base', 'core', [Result, SpecError]],
		['base', 'struct', [Array, List]],
		['base', 'sys', [as File(), as Mem()]],
		['base', 'sys', 'thread', [Task, TaskWorker, ThreadScope]]
	];

	local Function of Array of Int is strToBytes(String is text){
		local Array of Int is out: Array();
		local Int is i: 0;
		while { i < text:byteLength() } {
			out:add(item: text:byteAt(index: i, default: 0));
			i: i + 1;
		}
		return out;
	}

	local Function of String is bytesToStr(Array of Int is bytes){
		local [Byte] is b;
		local Int is i: 0;
		while { i < bytes:length() } {
			b:push((bytes:get(index: i, default: 0) & 255) as Byte);
			i: i + 1;
		}
		return b:toString();
	}

	local held Function of String is makeHeader(){
		local [Byte] is h;
		h:push(31 as Byte);
		h:push(139 as Byte);
		h:push(8 as Byte);
		h:push(0 as Byte);
		h:push(0 as Byte);
		h:push(0 as Byte);
		h:push(0 as Byte);
		h:push(0 as Byte);
		h:push(0 as Byte);
		h:push(255 as Byte);
		return h:toString();
	}

	local held Function of String is makeTrailer(Int is crc, Int is isize){
		local [Byte] is t;
		t:push((crc & 255) as Byte);
		t:push(((crc >> 8) & 255) as Byte);
		t:push(((crc >> 16) & 255) as Byte);
		t:push(((crc >> 24) & 255) as Byte);
		t:push((isize & 255) as Byte);
		t:push(((isize >> 8) & 255) as Byte);
		t:push(((isize >> 16) & 255) as Byte);
		t:push(((isize >> 24) & 255) as Byte);
		return t:toString();
	}

	## Compresses raw bytes of [input] as RFC 1952 Gzip, streaming header, 64 KiB DEFLATE chunks,
	## and CRC-32/ISIZE trailer to [onChunk] while reporting progress to [onProgress]`(bytesIn, totalIn)`.
	Function of Boolean is compressBytesStream(
		String is input,
		Function is onChunk,
		Function is onProgress: local Function(Int is _done, Int is _total){}
	){
		local Int is obj: Mem:objToAddr(obj: input);
		local Int is ptr: if({ obj != 0 }, { Mem:loadI64(ptr: obj, byteOffset: 0) }, { 0 });
		local Int is len: if({ obj != 0 }, { Mem:loadI64(ptr: obj, byteOffset: 8) }, { 0 });
		local Int is crc: Crc32:crc32Final(crc: Crc32:crc32UpdatePtr(crc: Crc32:crc32Init(), dataPtr: ptr, len: len));
		onChunk(Gzip:makeHeader());
		local Deflate is def: ();
		if { !def:compressPtrStream(srcPtr: ptr, len: len, onChunk: onChunk, onProgress: onProgress) } then {
			return false;
		}
		onChunk(Gzip:makeTrailer(crc: crc, isize: len & 4294967295));
		return true;
	}

	## Compresses raw bytes of [input] into an RFC 1952 Gzip binary [String] without `Array of Int` boxing.
	Function of String is compressBytes(String is input){
		local [Byte] is out;
		local Boolean is ok: compressBytesStream(
			input: input,
			onChunk: local Function(String is chunk){
				out:appendString(value: chunk);
			}
		);
		if { !ok } then { return ''; }
		return out:toString();
	}

	## Compresses raw bytes of [input] on a background thread via [scope], streaming chunks to [onChunk].
	Function of Task of Boolean is compressBytesStreamAsync(
		ThreadScope is scope,
		String is input,
		Function is onChunk,
		Function is onProgress: local Function(Int is _done, Int is _total){}
	){
		return scope:spawn(worker: Class of TaskWorker of Boolean {
			(String is wInput: input, Function is wOnChunk: onChunk, Function is wOnProgress: onProgress)
			replace Function of Boolean is run(){
				return Gzip():compressBytesStream(input: wInput, onChunk: wOnChunk, onProgress: wOnProgress);
			}
		});
	}

	## Parses an RFC 1952 Gzip header from raw bytes `[ptr, ptr + n)`.
	## Returns the offset where the DEFLATE payload starts, or `-1` (`TRUNCATED`) / `-2` (`INVALID_HEADER`).
	local held Function of Int is parseHeaderPtr(Int is ptr, Int is n){
		if { ptr == 0 || n < 18 } then { return -1; }
		local Int is b0: Mem:loadByte(ptr: ptr, byteOffset: 0) & 255;
		local Int is b1: Mem:loadByte(ptr: ptr, byteOffset: 1) & 255;
		local Int is b2: Mem:loadByte(ptr: ptr, byteOffset: 2) & 255;
		if { b0 != 31 || b1 != 139 || b2 != 8 } then { return -2; }
		local Int is flg: Mem:loadByte(ptr: ptr, byteOffset: 3) & 255;
		local Int is pos: 10;
		if { (flg & 4) != 0 } then {
			if { pos + 2 > n } then { return -1; }
			local Int is xlen: (Mem:loadByte(ptr: ptr, byteOffset: pos) & 255) | ((Mem:loadByte(ptr: ptr, byteOffset: pos + 1) & 255) << 8);
			pos: pos + 2 + xlen;
		}
		if { (flg & 8) != 0 } then {
			while { pos < n && (Mem:loadByte(ptr: ptr, byteOffset: pos) & 255) != 0 } { pos: pos + 1; }
			pos: pos + 1;
		}
		if { (flg & 16) != 0 } then {
			while { pos < n && (Mem:loadByte(ptr: ptr, byteOffset: pos) & 255) != 0 } { pos: pos + 1; }
			pos: pos + 1;
		}
		if { (flg & 2) != 0 } then { pos: pos + 2; }
		if { pos > n - 8 } then { return -1; }
		return pos;
	}

	## Decompresses an RFC 1952 Gzip byte [String] directly to [destPath] in 32 KiB streaming chunks,
	## verifying CRC-32 and ISIZE trailers and invoking [onProgress]`(bytesIn, totalIn)`.
	Function of Result[Int, CompressError] is decompressBytesToFile(
		String is gzData,
		String is destPath,
		Function is onProgress: local Function(Int is _done, Int is _total){}
	){
		local Int is obj: Mem:objToAddr(obj: gzData);
		local Int is ptr: if({ obj != 0 }, { Mem:loadI64(ptr: obj, byteOffset: 0) }, { 0 });
		local Int is n: if({ obj != 0 }, { Mem:loadI64(ptr: obj, byteOffset: 8) }, { 0 });
		local Int is hdrOff: Gzip:parseHeaderPtr(ptr: ptr, n: n);
		if { hdrOff == -1 } then {
			return Result:Err(error: SpecError(kind: CompressError:TRUNCATED, description: 'gzip stream shorter than minimum header/trailer'));
		}
		if { hdrOff == -2 } then {
			return Result:Err(error: SpecError(kind: CompressError:INVALID_HEADER, description: 'invalid gzip magic or compression method'));
		}
		if { !File:fileWriteResult(path: destPath, content: ''):isOk() } then {
			return Result:Err(error: SpecError(kind: CompressError:CORRUPT_STREAM, description: "failed to create output file {{destPath}}"));
		}

		local Int is crcState: Crc32:crc32Init();
		local Boolean is writeOk: true;
		local Deflate is def: ();
		local Int is totalOut: def:decompressPtrStream(
			srcPtr: ptr,
			startOffset: hdrOff,
			endOffset: n - 8,
			onChunk: local Function(String is chunk){
				if { !writeOk } then { return; }
				crcState: Crc32:crc32UpdateString(crc: crcState, chunk: chunk);
				if { !File:fileAppendResult(path: destPath, content: chunk):isOk() } then {
					writeOk: false;
				}
			},
			onProgress: onProgress
		);
		if { totalOut < 0 || !writeOk } then {
			if { File:fileExists(path: destPath) } then { File:fileRemove(path: destPath); }
			return Result:Err(error: SpecError(kind: CompressError:CORRUPT_STREAM, description: if({ !writeOk }, { 'failed while writing decompressed output' }, { 'corrupt deflate stream' })));
		}

		local Int is wantCrc: (Mem:loadByte(ptr: ptr, byteOffset: n - 8) & 255)
			| ((Mem:loadByte(ptr: ptr, byteOffset: n - 7) & 255) << 8)
			| ((Mem:loadByte(ptr: ptr, byteOffset: n - 6) & 255) << 16)
			| ((Mem:loadByte(ptr: ptr, byteOffset: n - 5) & 255) << 24);
		local Int is gotCrc: Crc32:crc32Final(crc: crcState);
		if { gotCrc != wantCrc } then {
			if { File:fileExists(path: destPath) } then { File:fileRemove(path: destPath); }
			return Result:Err(error: SpecError(kind: CompressError:CHECKSUM_MISMATCH, description: 'gzip CRC32 checksum mismatch'));
		}
		local Int is wantSize: (Mem:loadByte(ptr: ptr, byteOffset: n - 4) & 255)
			| ((Mem:loadByte(ptr: ptr, byteOffset: n - 3) & 255) << 8)
			| ((Mem:loadByte(ptr: ptr, byteOffset: n - 2) & 255) << 16)
			| ((Mem:loadByte(ptr: ptr, byteOffset: n - 1) & 255) << 24);
		if { (totalOut & 4294967295) != wantSize } then {
			if { File:fileExists(path: destPath) } then { File:fileRemove(path: destPath); }
			return Result:Err(error: SpecError(kind: CompressError:CHECKSUM_MISMATCH, description: 'gzip uncompressed size mismatch'));
		}
		return Result:Ok(value: totalOut);
	}

	## Decompresses an RFC 1952 Gzip byte [String] to [destPath] on a background thread via [scope].
	Function of Task of Result[Int, CompressError] is decompressBytesToFileAsync(
		ThreadScope is scope,
		String is gzData,
		String is destPath,
		Function is onProgress: local Function(Int is _done, Int is _total){}
	){
		return scope:spawn(worker: Class of TaskWorker of Result[Int, CompressError] {
			(String is wGz: gzData, String is wDest: destPath, Function is wOnProgress: onProgress)
			replace Function of Result[Int, CompressError] is run(){
				return Gzip():decompressBytesToFile(gzData: wGz, destPath: wDest, onProgress: wOnProgress);
			}
		});
	}

	## Compresses [data] into RFC 1952 Gzip format (compatible with `gzip`, `zlib`, browsers).
	Function of Array of Int is compress(Array of Int is data){
		local Deflate is def: ();
		local Array of Int is body: def:compress(data: data);
		local Int is crc: Crc32:crc32(data: data);
		local Int is isize: data:length() & 4294967295;
		local Array of Int is out: Array([31, 139, 8, 0, 0, 0, 0, 0, 0, 255]);
		local Int is i: 0;
		while { i < body:length() } { out:add(item: body:get(index: i, default: 0)); i: i + 1; }
		out:add(item: crc & 255);
		out:add(item: (crc >> 8) & 255);
		out:add(item: (crc >> 16) & 255);
		out:add(item: (crc >> 24) & 255);
		out:add(item: isize & 255);
		out:add(item: (isize >> 8) & 255);
		out:add(item: (isize >> 16) & 255);
		out:add(item: (isize >> 24) & 255);
		return out;
	}

	## Decompresses an RFC 1952 Gzip stream [data], returning a typed [CompressError] on invalid header, truncation, or CRC mismatch.
	Function of Result[Array of Int, CompressError] is decompressResult(Array of Int is data){
		local Int is n: data:length();
		if { n < 18 } then {
			return Result:Err(error: SpecError(kind: CompressError:TRUNCATED, description: 'gzip stream shorter than 18-byte minimum'));
		}
		if { data:get(index: 0, default: 0) != 31 || data:get(index: 1, default: 0) != 139 || data:get(index: 2, default: 0) != 8 } then {
			return Result:Err(error: SpecError(kind: CompressError:INVALID_HEADER, description: 'invalid gzip magic or compression method'));
		}
		local Int is flg: data:get(index: 3, default: 0);
		local Int is pos: 10;
		if { (flg & 4) != 0 && pos + 2 <= n } then {
			local Int is xlen: data:get(index: pos, default: 0) | (data:get(index: pos + 1, default: 0) << 8);
			pos: pos + 2 + xlen;
		}
		if { (flg & 8) != 0 } then {
			while { pos < n && data:get(index: pos, default: 0) != 0 } { pos: pos + 1; }
			pos: pos + 1;
		}
		if { (flg & 16) != 0 } then {
			while { pos < n && data:get(index: pos, default: 0) != 0 } { pos: pos + 1; }
			pos: pos + 1;
		}
		if { (flg & 2) != 0 } then { pos: pos + 2; }
		if { pos > n - 8 } then {
			return Result:Err(error: SpecError(kind: CompressError:TRUNCATED, description: 'gzip header extends past trailer'));
		}

		local Array of Int is deflatePayload: Array();
		local Int is i: pos;
		while { i < n - 8 } {
			deflatePayload:add(item: data:get(index: i, default: 0));
			i: i + 1;
		}
		local Deflate is def: ();
		local Array of Int is plain: def:decompress(data: deflatePayload);

		local Int is wantCrc: data:get(index: n - 8, default: 0) | (data:get(index: n - 7, default: 0) << 8) | (data:get(index: n - 6, default: 0) << 16) |
			(data:get(index: n - 5, default: 0) << 24);
		if { Crc32:crc32(data: plain) != wantCrc } then {
			return Result:Err(error: SpecError(kind: CompressError:CHECKSUM_MISMATCH, description: 'gzip CRC32 checksum mismatch'));
		}
		return Result:Ok(value: plain);
	}

	## Decompresses an RFC 1952 Gzip stream [data]; returns empty Array on invalid header/CRC.
	Function of Array of Int is decompress(Array of Int is data){
		return decompressResult(data: data):unwrapOr(default: Array());
	}

	## Compresses [data] into RFC 1950 Zlib format (`0x78 0x9C` + DEFLATE + Adler-32).
	Function of Array of Int is zlibCompress(Array of Int is data){
		local Deflate is def: ();
		local Array of Int is body: def:compress(data: data);
		local Int is adler: Crc32:adler32(data: data);
		local Array of Int is out: Array([120, 156]);
		local Int is i: 0;
		while { i < body:length() } { out:add(item: body:get(index: i, default: 0)); i: i + 1; }
		out:add(item: (adler >> 24) & 255);
		out:add(item: (adler >> 16) & 255);
		out:add(item: (adler >> 8) & 255);
		out:add(item: adler & 255);
		return out;
	}

	## Decompresses an RFC 1950 Zlib stream [data], returning a typed [CompressError] on invalid header, truncation, or Adler-32 mismatch.
	Function of Result[Array of Int, CompressError] is zlibDecompressResult(Array of Int is data){
		local Int is n: data:length();
		if { n < 6 } then {
			return Result:Err(error: SpecError(kind: CompressError:TRUNCATED, description: 'zlib stream shorter than 6-byte minimum'));
		}
		local Int is cmf: data:get(index: 0, default: 0);
		local Int is flg: data:get(index: 1, default: 0);
		if { (cmf & 15) != 8 || (((cmf << 8) | flg) % 31) != 0 } then {
			return Result:Err(error: SpecError(kind: CompressError:INVALID_HEADER, description: 'invalid zlib header'));
		}
		local Int is start: if({ (flg & 32) != 0 }, { 6 }, { 2 });
		if { start > n - 4 } then {
			return Result:Err(error: SpecError(kind: CompressError:TRUNCATED, description: 'zlib header extends past checksum'));
		}
		local Array of Int is payload: Array();
		local Int is i: start;
		while { i < n - 4 } { payload:add(item: data:get(index: i, default: 0)); i: i + 1; }
		local Deflate is def: ();
		local Array of Int is plain: def:decompress(data: payload);
		local Int is wantAdler: (data:get(index: n - 4, default: 0) << 24) | (data:get(index: n - 3, default: 0) << 16) |
			(data:get(index: n - 2, default: 0) << 8) | data:get(index: n - 1, default: 0);
		if { Crc32:adler32(data: plain) != wantAdler } then {
			return Result:Err(error: SpecError(kind: CompressError:CHECKSUM_MISMATCH, description: 'zlib Adler-32 checksum mismatch'));
		}
		return Result:Ok(value: plain);
	}

	## Decompresses an RFC 1950 Zlib stream [data]; returns empty Array on invalid header/Adler-32.
	Function of Array of Int is zlibDecompress(Array of Int is data){
		return zlibDecompressResult(data: data):unwrapOr(default: Array());
	}

	## Computes/returns compress string (`Array of Int`) from [text].
	Function of Array of Int is compressString(String is text){
		return compress(data: strToBytes(text: text));
	}

	## Decompresses a Gzip-compressed [data] buffer to a UTF-8 [String], returning [CompressError] on failure.
	Function of Result[String, CompressError] is decompressStringResult(Array of Int is data){
		local Result[Array of Int, CompressError] is res: decompressResult(data: data);
		local String is outStr: '';
		local SpecError of CompressError is errVal: (kind: CompressError:CORRUPT_STREAM, description: '');
		local Boolean is failed: false;
		match res when [
			Result:Ok: local Function of Void(Array of Int is bytes){
				outStr: bytesToStr(bytes: bytes);
			},
			Result:Err: local Function of Void(SpecError of CompressError is e){
				errVal: e;
				failed: true;
			}
		]
		if { failed } then { return Result:Err(error: errVal); }
		return Result:Ok(value: outStr);
	}

	## Computes/returns decompress string (`String`) from [data].
	Function of String is decompressString(Array of Int is data){
		return bytesToStr(bytes: decompress(data: data));
	}
}
