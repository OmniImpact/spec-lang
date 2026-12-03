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
