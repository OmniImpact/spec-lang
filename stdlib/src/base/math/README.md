# `base:math` & `base:math:crypto`

Numerical mathematics, vectors/matrices, descriptive statistics, and pure-Spec cryptography.

> Related guides: [Cryptography (`base:math:crypto`)](crypto/README.md) · [3D Math (`base:mold`)](../mold/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### `base:math`
- [`Math`](Math.spec) — Rounding (`round`, `floor`, `ceil`), roots & powers (`sqrt`, `cbrt`, `pow`, `exp`, `log`, `log2`, `log10`), trigonometry (`sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`), RNG (`random`, `fastRandom`), and scalar helpers (`abs`, `min`, `max`, `clamp`, `clamp01`, `lerp`, `degToRad`, `radToDeg`, `hypot`).
- [`Vector`](Vector.spec) — Fixed/dynamic numeric vector operations.
- [`Matrix`](Matrix.spec) — General 2D matrix arithmetic and transforms.
- [`Stats`](Stats.spec) — Mean, variance, standard deviation, and quantiles.

### `base:math:crypto`
- See [`base:math:crypto`](crypto/README.md) for [`Sha256`](crypto/Sha256.spec), [`Sha512`](crypto/Sha512.spec), [`X25519`](crypto/X25519.spec), [`Ed25519`](crypto/Ed25519.spec), [`ChaCha20Poly1305`](crypto/ChaCha20Poly1305.spec), [`Aes128Gcm`](crypto/Aes128Gcm.spec), [`Pem`](crypto/Pem.spec), [`X509`](crypto/X509.spec), and [`X509Cert`](crypto/X509Cert.spec).

---

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'math', as Math()],
	['base', 'math', 'crypto', Sha256],
	['base', 'struct', Array]
];

local Float is clamped: clamp(val: 1.5, minVal: 0.0, maxVal: 1.0);
local Array of Int is digest: Sha256():digest(data: Array([115, 112, 101, 99]));
```
