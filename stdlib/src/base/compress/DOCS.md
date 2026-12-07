# `base:compress` Symbol Guides

<!-- @before base:compress:Gzip:compressString -->
Compresses a UTF-8 string into a Gzip byte array (`Array of Int`), paired with `Gzip:decompressString`.
<!-- @after base:compress:Gzip:compressString -->
```spec
merge [[String]] is using: [
	['base', 'compress', Gzip],
	['base', 'struct', Array]
];

local Gzip is gz: Gzip();
local Array of Int is packed: gz:compressString(text: 'Hello, Spec compression!');
local String is restored: gz:decompressString(data: packed);
```

<!-- @before base:compress:Crc32:crc32 -->
Computes the standard IEEE 802.3 CRC-32 checksum over an `Array of Int` byte buffer.
<!-- @end -->

<!-- @before base:compress:Gzip:zlibCompress -->
Compresses and decompresses raw byte arrays (`Array of Int`) in standard zlib format (useful for PNG `IDAT` chunks and network framing).
<!-- @after base:compress:Gzip:zlibCompress -->
```spec
local Gzip is gz: Gzip();
local Array of Int is raw: Array([83, 112, 101, 99]);
local Array of Int is z: gz:zlibCompress(data: raw);
local Array of Int is back: gz:zlibDecompress(data: z);
```

<!-- @before base:compress:Deflate:compress -->
Performs raw RFC 1951 DEFLATE compression and decompression without gzip or zlib framing headers.
<!-- @after base:compress:Deflate:compress -->
```spec
local Deflate is df: Deflate();
local Array of Int is payload: Array([1, 2, 3, 4, 1, 2, 3, 4]);
local Array of Int is packed: df:compress(data: payload);
local Array of Int is unpacked: df:decompress(data: packed);
```
<!-- @end -->

<!-- @before base:compress:Gzip -->
`Gzip` provides RFC 1952 gzip (`compress`, `decompress`, `compressString`, `decompressString`) and RFC 1950 zlib (`zlibCompress`, `zlibDecompress`) compression over [Deflate] and [Crc32].
<!-- @after base:compress:Gzip -->
```spec
local Gzip is gz: Gzip();
local Array of Int is packed: gz:compressString(text: 'Hello Spec!');
local String is restored: gz:decompressString(data: packed);
```

<!-- @before base:compress:Deflate -->
`Deflate` implements raw RFC 1951 DEFLATE compression and decompression (`compress(data:)`, `decompress(data:)`) on `Array of Int` byte arrays without wrapper headers.
<!-- @after base:compress:Deflate -->
```spec
local Deflate is d: Deflate();
local Array of Int is out: d:compress(data: Array([65, 65, 65, 65]));
```

<!-- @before base:compress:Crc32 -->
`Crc32` computes standard IEEE 802.3 CRC-32 (`crc32(data:)`) and zlib Adler-32 (`adler32(data:)`) checksums over `Array of Int` byte arrays.
<!-- @after base:compress:Crc32 -->
```spec
local Int is sum: Crc32():crc32(data: Array([1, 2, 3, 4]));
```
<!-- @end -->
