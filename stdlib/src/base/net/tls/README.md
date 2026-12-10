# `base:net:tls`

Pure-Spec TLS 1.3 client, server, and X.509 hostname/trust-chain verification built on `base:net:Socket` and `base:math:crypto`.

## Components

- [TlsClient](TlsClient.spec): TLS 1.3 client implementing `ITransport` (`connect`, `sendBytes`, `recvBytes`, `sendString`, `recvAllString`, `close`) with system trust-store verification enabled by default (`verifyCert: true`).
- [TlsServer](TlsServer.spec) & [TlsServerSession](TlsServerSession.spec): Embeddable TLS 1.3 server implementing `ITransport`, supporting both **Ed25519** (`0x0807`) and **ECDSA P-256** (`0x0403`, standard Let's Encrypt / CA certs) via PEM strings (`loadPemCredentials`), PEM files (`loadPemFiles`), or raw DER credentials (`setCredentials`, `setP256Credentials`).
- [TlsVerifier](TlsVerifier.spec): Certificate chain and RFC 6125 wildcard/SAN hostname verification (`verifyServerChain`, `matchesHost`).

## Example

```spec
merge [[String]] is using: [
	['base', 'net', 'tls', TlsClient]
];

local TlsClient is tls: TlsClient();
if({ tls:connect(host: 'example.com', port: 443) }, {
	tls:sendString(text: 'GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n');
	local String is resp: tls:recvAllString();
	tls:close();
});
```
