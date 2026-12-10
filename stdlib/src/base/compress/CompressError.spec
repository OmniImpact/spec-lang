#! Package base:compress
#! Error kinds for `SpecError of CompressError` returned by [Gzip] and [Deflate] `Result` APIs.

Enum is CompressError{
	replace [String] is namespace: ['base', 'compress'];

	INVALID_HEADER,
	TRUNCATED,
	CHECKSUM_MISMATCH,
	CORRUPT_STREAM
}
