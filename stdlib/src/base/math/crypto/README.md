# `base:math:crypto`

Pure-Spec cryptographic primitives powering TLS 1.3, certificate validation, and integrity checks.

## Primitives

- **Hashing & KDF**: [Sha256](Sha256.spec) (`digest`, `hmac`, `hkdfExtract`, `hkdfExpand`, `hkdfExpandLabel`, `deriveSecret`, `toHex`), [Sha512](Sha512.spec), and [Sha1](Sha1.spec).
- **AEAD Ciphers**: [Aes128Gcm](Aes128Gcm.spec) and [ChaCha20Poly1305](ChaCha20Poly1305.spec) (`seal`, `open`).
- **Signatures & Key Exchange**: [Ed25519](Ed25519.spec) (`publicKey`, `sign`, `verify`) and [X25519](X25519.spec) (`publicKey`, `scalarMult`).
- **Certificates & Encoding**: [Pem](Pem.spec) (Base64 & PEM block parsing) and [X509](X509.spec) / [X509Cert](X509Cert.spec) (DER parsing and system trust-store chain verification).

## Example

```spec
merge [[String]] is using: [
	['base', 'math', 'crypto', [Sha256, Ed25519]]
];

local Sha256 is sha: Sha256();
local Array of Int is digest: sha:digest(data: Array([83, 112, 101, 99]));
local String is hex: sha:toHex(bytes: digest);
```
