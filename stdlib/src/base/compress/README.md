# `base:compress`

Pure-Spec DEFLATE, Zlib, and Gzip compression, plus CRC-32 and Adler-32 checksums.

## Components

- [Gzip](Gzip.spec): High-level `compress` / `decompress`, `compressString` / `decompressString`, and `zlibCompress` / `zlibDecompress`.
- [Deflate](Deflate.spec): Raw DEFLATE `compress` / `decompress` without container headers.
- [Crc32](Crc32.spec): `crc32(data:)` and `adler32(data:)` checksums over `Array of Int` byte arrays.

## Example

```spec
merge [[String]] is using: [
	['base', 'compress', [Gzip, Crc32]]
];

local Gzip is gz: Gzip();
local Array of Int is packed: gz:compressString(text: 'Hello Spec compression!');
local String is unpacked: gz:decompressString(data: packed);
local Int is crc: Crc32():crc32(data: packed);
```
