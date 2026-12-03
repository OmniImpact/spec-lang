# `base:net:tls` Symbol Guides

<!-- @before base:net:tls:TlsClient:connect -->
Establishes a TCP connection and completes a TLS 1.3 handshake with optional X.509 certificate verification.
<!-- @after base:net:tls:TlsClient:connect -->
```spec
merge [[String]] is using: [
	['base', 'net', 'tls', TlsClient]
];

local TlsClient is tls: TlsClient();
local Boolean is ok: tls:connect(host: 'example.com', port: 443, timeoutMs: 5000, verifyCert: true);
if({ ok }, {
	tls:close();
});
```
<!-- @end -->
