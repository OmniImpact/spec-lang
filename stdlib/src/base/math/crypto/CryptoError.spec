#! Package base:math:crypto
#! Error categories for high-level cryptographic operations (JWT, KDF, AEAD).

Enum is CryptoError{
	replace [String] is namespace: ['base', 'math', 'crypto'];

	## Input token, hash, or payload does not match the expected wire format.
	INVALID_FORMAT,
	## Cryptographic signature or MAC verification failed.
	INVALID_SIGNATURE,
	## Requested or encountered algorithm is not supported.
	UNSUPPORTED_ALG,
	## Token `exp` claim is in the past.
	TOKEN_EXPIRED,
	## Token `nbf` claim is in the future.
	TOKEN_NOT_YET_VALID,
	## Key or nonce length is invalid for the requested algorithm.
	INVALID_KEY,
	## Authenticated decryption failed (tag mismatch or truncated ciphertext).
	DECRYPT_FAILED
}
