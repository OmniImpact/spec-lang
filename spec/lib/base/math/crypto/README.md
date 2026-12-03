# `base:math:crypto`

Pure-Spec cryptographic primitives, key exchange, authenticated encryption, and X.509 certificate parsing.

## Key Types

- **Hashes & KDF**: `Sha256` (SHA-256, HMAC, HKDF, TLS 1.3 key schedule), `Sha512`, `Sha1`.
- **AEAD Ciphers**: `Aes128Gcm`, `ChaCha20Poly1305`.
- **Key Exchange & Signatures**: `X25519`, `Ed25519`.
- **Certificates**: `Pem`, `X509`, `X509Cert`.

## Example

```spec
merge [[String]] is using: [
	['base', 'math', 'crypto', Sha256],
	['base', 'struct', Array]
];

local Sha256 is sha: Sha256();
local Array of Int is digest: sha:digest(data: Array([72, 101, 108, 108, 111]));
local String is hex: sha:toHex(bytes: digest);
```
