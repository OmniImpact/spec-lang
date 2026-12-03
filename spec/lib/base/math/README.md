# `base:math` & `base:math:crypto`

Numerical math, linear algebra, statistics, and pure-Spec cryptography.

## Key Types

- **`base:math`**: `Math` (`round`, `floor`, `ceil`, `sqrt`, `pow`, `log`, `log2`, `sin`, `cos`, `tan`, `atan2`, `random`, `fastRandom`, `abs`, `min`, `max`, `clamp`), `Vector`, `Matrix`, `Stats`.
- **`base:math:crypto`**: `Sha1`, `Sha256` (`digest`, `hmac`, `hkdfExtract`, `hkdfExpand`), `Sha512`, `X25519`, `Ed25519`, `ChaCha20Poly1305`, `Aes128Gcm`, `Pem`, `X509`, `X509Cert`.

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'math', as Math()],
	['base', 'math', 'crypto', Sha256]
];

local Float is clamped: clamp(val: 1.5, minVal: 0.0, maxVal: 1.0);
local List of Byte is hash: Sha256:digest(data: 'payload':toBytes());
```
