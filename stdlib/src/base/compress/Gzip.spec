#! Package base:compress
#! RFC 1952 Gzip and RFC 1950 Zlib compression/decompression wrappers over [Deflate] and [Crc32].

Class is Gzip{
	replace [String] is namespace: ['base', 'compress'];

	merge [[String]] is using: [
		['base', 'compress', [CompressError, Deflate]],
		['base', 'compress', as Crc32()],
		['base', 'core', [Result, SpecError]],
		['base', 'struct', [Array, List]]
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
