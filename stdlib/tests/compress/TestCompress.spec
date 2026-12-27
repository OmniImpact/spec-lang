#! specunit: suite
#! Unit tests for base:compress (Deflate, Gzip, Zlib, Crc32, and CompressError Result APIs).

Class of SpecUnitTest is TestCompress{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compress', [CompressError, Crc32, Deflate, Gzip]],
		['base', 'core', [Result, SpecError]],
		['base', 'struct', [Array, List]],
		['base', 'sys', as File()],
		['base', 'sys', 'thread', [Task, ThreadScope]]
	];

	replace [Str] is testGroup: ['stdlib', 'compress'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testGzipAndZlibRoundTrip(){
		local String is payload: 'Spec compression round-trip payload repeated repeated repeated 1234567890!';
		local Gzip is gz: ();
		local Array of Int is compressed: gz:compressString(text: payload);
		Assert:isTrue(compressed:length() >= 18);

		local Result[String, CompressError] is okRes: gz:decompressStringResult(data: compressed);
		Assert:isTrue(okRes:isOk());
		Assert:areEqualString(payload, okRes:unwrapOr(default: ''));

		local Array of Int is rawBytes: Array([65, 66, 67, 68, 65, 66, 67, 68]);
		local Array of Int is zBytes: gz:zlibCompress(data: rawBytes);
		local Result[Array of Int, CompressError] is zRes: gz:zlibDecompressResult(data: zBytes);
		Assert:isTrue(zRes:isOk());
		Assert:areEqualInt(rawBytes:length(), zRes:unwrapOr(default: Array()):length());
		Assert:areEqualInt(68, zRes:unwrapOr(default: Array()):get(index: 7, default: 0));
	}

	Function is testDeflateAndChecksums(){
		local Array of Int is input: Array([1, 2, 3, 4, 1, 2, 3, 4, 5, 6]);
		local Deflate is def: ();
		local Array of Int is packed: def:compress(data: input);
		local Array of Int is restored: def:decompress(data: packed);
		Assert:areEqualInt(input:length(), restored:length());
		Assert:areEqualInt(6, restored:get(index: 9, default: 0));

		local Crc32 is crc: ();
		Assert:areNotEqualInt(0, crc:crc32(data: input));
		Assert:areNotEqualInt(0, crc:adler32(data: input));
	}

	Function is testCompressErrorResultVariants(){
		local Gzip is gz: ();

		# Truncated input -> TRUNCATED
		local Result[Array of Int, CompressError] is rShort: gz:decompressResult(data: Array([31, 139]));
		Assert:isTrue(rShort:isErr());
		match rShort when [
			Result:Ok: local Function of Void(Array of Int is _v){},
			Result:Err: local Function of Void(SpecError of CompressError is e){
				Assert:isTrue(e:kind == CompressError:TRUNCATED);
			}
		]

		# Bad magic -> INVALID_HEADER
		local Array of Int is badMagic: Array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
		local Result[Array of Int, CompressError] is rHdr: gz:decompressResult(data: badMagic);
		Assert:isTrue(rHdr:isErr());
		match rHdr when [
			Result:Ok: local Function of Void(Array of Int is _v){},
			Result:Err: local Function of Void(SpecError of CompressError is e){
				Assert:isTrue(e:kind == CompressError:INVALID_HEADER);
			}
		]

		# Corrupted CRC trailer -> CHECKSUM_MISMATCH
		local Array of Int is valid: gz:compressString(text: 'checksum check');
		local Int is crcIdx: valid:length() - 8;
		valid:set(index: crcIdx, item: (valid:get(index: crcIdx, default: 0) ^ 255));
		local Result[Array of Int, CompressError] is rCrc: gz:decompressResult(data: valid);
		Assert:isTrue(rCrc:isErr());
		match rCrc when [
			Result:Ok: local Function of Void(Array of Int is _v){},
			Result:Err: local Function of Void(SpecError of CompressError is e){
				Assert:isTrue(e:kind == CompressError:CHECKSUM_MISMATCH);
			}
		]
	}

	Function is testGzipStreamingAsyncToFile(){
		local String is unit: 'The quick brown fox jumps over the lazy dog! 0123456789 ABCDEF.\n';
		local [Byte] is bigBuf;
		local Int is i: 0;
		while { i < 800 } {
			bigBuf:appendString(value: unit);
			i: i + 1;
		}
		local String is big: bigBuf:toString();
		local Gzip is gz: ();
		local String is packed: gz:compressBytes(input: big);
		Assert:isTrue(packed:byteLength() > 18);
		Assert:isTrue(packed:byteLength() < big:byteLength());

		local String is outPath: File:fileTemp(template: '/tmp/spec_gz_stream_XXXXXX.bin');
		local Int is progCalls: 0;
		ThreadScope:open(onError: local Function of Boolean(Any is _e){ return false; }, body: { (ThreadScope is sc)
			local Task of Result[Int, CompressError] is task: gz:decompressBytesToFileAsync(
				scope: sc,
				gzData: packed,
				destPath: outPath,
				onProgress: local Function(Int is _done, Int is _total){
					progCalls: progCalls + 1;
				}
			);
			local Result[Int, CompressError] is res: task:await();
			Assert:isTrue(res:isOk());
			Assert:areEqualInt(big:byteLength(), res:unwrapOr(default: -1));
		});
		Assert:isTrue(progCalls > 0);
		Assert:areEqualString(big, File:fileRead(path: outPath, default: ''));
		File:fileRemove(path: outPath);
	}
}
