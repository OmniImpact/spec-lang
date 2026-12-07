# `base:math:crypto` Symbol Guides

<!-- @before base:math:crypto:Sha256:digest -->
Computes the 32-byte SHA-256 digest of an `Array of Int` byte sequence.
<!-- @after base:math:crypto:Sha256:digest -->
```spec
merge [[String]] is using: [
	['base', 'math', 'crypto', Sha256],
	['base', 'struct', Array]
];

local Sha256 is sha: Sha256();
local Array of Int is mac: sha:hmac(key: Array([1, 2, 3]), msg: Array([4, 5, 6]));
local String is hex: sha:toHex(bytes: mac);
```
<!-- @end -->

<!-- @before base:math:crypto:Sha256:hmac -->
Computes HMAC-SHA256 authentication tags and HKDF key derivation (`hkdfExtract`, `hkdfExpand`) over byte arrays (`Array of Int`).
<!-- @after base:math:crypto:Sha256:hmac -->
```spec
local Sha256 is sha: Sha256();
local Array of Int is tag: sha:hmac(key: Array([1, 2, 3, 4]), msg: Array([65, 66, 67]));
local String is hex: sha:toHex(bytes: tag);
```

<!-- @before base:math:crypto:Ed25519:sign -->
Derives an Ed25519 public key from a 32-byte seed, signs a message, and verifies the signature.
<!-- @after base:math:crypto:Ed25519:sign -->
```spec
local Ed25519 is ed: Ed25519();
local Array of Int is pub: ed:publicKey(seed: seedBytes);
local Array of Int is sig: ed:sign(seed: seedBytes, msg: msgBytes);
local Boolean is valid: ed:verify(pubKey: pub, msg: msgBytes, sig: sig);
```

<!-- @before base:math:crypto:ChaCha20Poly1305:seal -->
Encrypts and authenticates `plaintext` with associated data `aad` using ChaCha20-Poly1305 AEAD (`seal` / `open`).
<!-- @after base:math:crypto:ChaCha20Poly1305:seal -->
```spec
local ChaCha20Poly1305 is aead: ChaCha20Poly1305();
local Array of Int is sealed: aead:seal(key: key32, nonce: nonce12, aad: Array(), plaintext: ptBytes);
local Array of Boolean is okOut: Array([false]);
local Array of Int is plain: aead:open(key: key32, nonce: nonce12, aad: Array(), ctWithTag: sealed, okOut: okOut);
```

<!-- @before base:math:crypto:X25519:scalarMult -->
Performs X25519 Elliptic-Curve Diffie-Hellman key agreement from a 32-byte private key and peer public key.
<!-- @after base:math:crypto:X25519:scalarMult -->
```spec
local X25519 is kx: X25519();
local Array of Int is myPub: kx:publicKey(privateKey: myPriv);
local Array of Int is sharedSecret: kx:scalarMult(scalar: myPriv, uCoord: peerPub);
```
<!-- @end -->

<!-- @before base:math:crypto:Sha256 -->
`Sha256` implements SHA-256 hashing (`digest`), HMAC-SHA256 (`hmac`), HKDF (`hkdfExtract`, `hkdfExpand`, `hkdfExpandLabel`, `deriveSecret`), and hex formatting (`toHex`) for TLS 1.3 and integrity verification.
<!-- @after base:math:crypto:Sha256 -->
```spec
local String is hex: Sha256():toHex(bytes: Sha256():digest(data: Array([65, 66, 67])));
```

<!-- @before base:math:crypto:Sha512 -->
`Sha512` computes 64-byte SHA-512 digests (`hash(msg:)`) used internally by [Ed25519] signatures and high-security hashing.
<!-- @after base:math:crypto:Sha512 -->
```spec
local Array of Int is h: Sha512():hash(msg: Array([1, 2, 3]));
```

<!-- @before base:math:crypto:Sha1 -->
`Sha1` computes 20-byte SHA-1 digests (`digest`, `digestString`), primarily used for legacy protocol handshakes such as RFC 6455 `WebSocket` `Sec-WebSocket-Accept` keys.
<!-- @after base:math:crypto:Sha1 -->
```spec
local Array of Int is d: Sha1():digestString(text: '258EAFA5-E914-47DA-95CA-C5AB0DC85B11');
```

<!-- @before base:math:crypto:Aes128Gcm -->
`Aes128Gcm` provides AES-128-GCM authenticated encryption (`seal`, `open`) with 16-byte keys, 12-byte nonces, associated data (`aad`), and 16-byte authentication tags.
<!-- @after base:math:crypto:Aes128Gcm -->
```spec
local Array of Int is ct: Aes128Gcm():seal(key: key16, nonce: nonce12, aad: Array(), plaintext: pt);
```

<!-- @before base:math:crypto:ChaCha20Poly1305 -->
`ChaCha20Poly1305` provides constant-time ChaCha20-Poly1305 AEAD (`seal`, `open`) plus standalone `chacha20Xor` and `poly1305Mac` primitives.
<!-- @after base:math:crypto:ChaCha20Poly1305 -->
```spec
local Array of Int is out: ChaCha20Poly1305():chacha20Xor(key: key32, counter: 1, nonce: nonce12, data: pt);
```

<!-- @before base:math:crypto:Ed25519 -->
`Ed25519` implements Ed25519 public-key signatures (`publicKey`, `sign`, `verify`) over 32-byte seeds and 64-byte signatures.
<!-- @after base:math:crypto:Ed25519 -->
```spec
local Ed25519 is ed: Ed25519();
local Array of Int is pub: ed:publicKey(seed: seed32);
```

<!-- @before base:math:crypto:X25519 -->
`X25519` implements Curve25519 Elliptic-Curve Diffie-Hellman (`publicKey`, `scalarMult`) for TLS 1.3 ephemeral key exchange.
<!-- @after base:math:crypto:X25519 -->
```spec
local Array of Int is pub: X25519():publicKey(privateKey: priv32);
```

<!-- @before base:math:crypto:Pem -->
`Pem` encodes/decodes Base64 (`base64Encode`, `base64Decode`), extracts labeled PEM blocks (`decodeBlocks`), and parses PKCS#8 [Ed25519] private seeds (`extractEd25519Seed`).
<!-- @after base:math:crypto:Pem -->
```spec
local String is b64: Pem():base64Encode(data: Array([72, 105]));
```

<!-- @before base:math:crypto:X509 -->
`X509` parses DER-encoded X.509 certificates (`parseCert`), loads the OS trust store (`ensureSystemTrustStore`), and verifies certificate chains (`verifyTrustChain`).
<!-- @after base:math:crypto:X509 -->
```spec
local X509Cert is cert: X509():parseCert(der: derBytes);
```

<!-- @before base:math:crypto:X509Cert -->
`X509Cert` holds parsed X.509 certificate fields (subject, issuer, SANs, validity window, public key) produced by [X509]`::parseCert`.
<!-- @after base:math:crypto:X509Cert -->
```spec
local X509Cert is c: X509Cert();
```
<!-- @end -->
