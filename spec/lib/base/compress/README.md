# `base:compress`

Pure-Spec checksums and DEFLATE/Gzip compression and decompression.

## Key Types

- `Crc32` — CRC32 checksum calculation.
- `Deflate` — raw DEFLATE compression/decompression.
- `Gzip` — Gzip stream encoding/decoding (used by `base:net:Http` for compressed responses).
