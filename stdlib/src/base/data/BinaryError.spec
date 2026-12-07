#! Package base:data
#! Error kinds returned by [BinaryReader] and binary codec operations.

Enum is BinaryError{
	replace [String] is namespace: ['base', 'data'];

	UNEXPECTED_EOF,
	INVALID_FORMAT,
	TYPE_MISMATCH,
	UNKNOWN_TYPE,
	CRC_MISMATCH
}
