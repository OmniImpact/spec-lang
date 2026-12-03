# `base:compress`

Pure-Spec lossless compression (`Gzip`, `Deflate`) and checksum (`Crc32`) utilities.

> Related guides: [Collections (`base:struct`)](../struct/README.md) · [Binary Data (`base:data`)](../data/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Gzip`](Gzip.spec) — Gzip and Zlib compression/decompression (`compress`, `decompress`, `zlibCompress`, `zlibDecompress`, `compressString`, `decompressString`).
- [`Deflate`](Deflate.spec) — Raw DEFLATE bitstream encoder/decoder.
- [`Crc32`](Crc32.spec) — IEEE 802.3 CRC-32 and Adler-32 checksums.
