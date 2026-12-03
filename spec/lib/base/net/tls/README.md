# `base:net:tls`

Pure-Spec TLS 1.3 client, server, and X.509 certificate chain verification built on `base:net:Socket` and `base:math:crypto`.

## Key Types

- `TlsClient` — Non-blocking/timeout-guarded TLS 1.3 client (`connect`, `sendString`, `recvAllString`, `close`).
- `TlsServer` & `TlsServerSession` — TLS 1.3 server listener and session state machine.
- `TlsVerifier` — Hostname and CA trust-store verification.
- `TlsError` — Typed TLS handshake and I/O error enum.

## Example

```spec
merge [[String]] is using: [
	['base', 'net', 'tls', TlsClient]
];

local TlsClient is client: TlsClient();
if({ client:connect(host: 'example.com', port: 443) }, {
	client:sendString(text: 'GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n');
	local String is resp: client:recvAllString();
	client:close();
});
```
