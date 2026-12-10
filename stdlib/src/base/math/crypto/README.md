# `base:math:crypto`

Pure-Spec cryptographic primitives powering TLS 1.3, certificate validation, and integrity checks.

## Primitives

- **Hashing & KDF**: [Sha256](Sha256.spec) (`digest`, `hmac`, `hkdfExtract`, `hkdfExpand`, `hkdfExpandLabel`, `deriveSecret`, `toHex`), [Sha512](Sha512.spec) (`hash`, `hmac`, `toHex`), [Sha1](Sha1.spec), and [Pbkdf2](Pbkdf2.spec) (`derive`, `deriveString`, `hashPassword`, `verifyPassword`).
- **AEAD Ciphers**: [Aes128Gcm](Aes128Gcm.spec), [Aes256Gcm](Aes256Gcm.spec) (`seal`, `open`, `sealResult`, `openResult`), and [ChaCha20Poly1305](ChaCha20Poly1305.spec) (`seal`, `open`).
- **Signatures & Key Exchange**: [Ed25519](Ed25519.spec) (`publicKey`, `sign`, `verify`), [P256](P256.spec) (NIST secp256r1 ECDSA `publicKey`, `signRaw`, `signDer`, `verifyRaw`, `verifyDer`), and [X25519](X25519.spec) (`publicKey`, `scalarMult`).
- **Randomness & Constant-Time Helpers**: [CryptoRandom](CryptoRandom.spec) (`bytes`, `byteList`, `hex`, `base64Url`, `uuidV4`, `constantTimeEquals`, `constantTimeEqualsStr`).
- **Tokens & Encoding**: [Jwt](Jwt.spec) (HS256 & EdDSA sign/verify with `exp`/`nbf` validation), [Base64Url](Base64Url.spec), [Pem](Pem.spec) (Base64 & PEM block parsing), [X509](X509.spec) / [X509Cert](X509Cert.spec), and [CryptoError](CryptoError.spec).

## Example

```spec
merge [[String]] is using: [
	['base', 'math', 'crypto', [Sha256, Ed25519]]
];

local Sha256 is sha: Sha256();
local Array of Int is digest: sha:digest(data: Array([83, 112, 101, 99]));
local String is hex: sha:toHex(bytes: digest);
```
