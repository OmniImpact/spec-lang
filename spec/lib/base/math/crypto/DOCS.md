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
