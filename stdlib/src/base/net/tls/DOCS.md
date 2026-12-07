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

<!-- @before base:net:tls:TlsServer:listen -->
Loads PEM certificate and Ed25519 private key credentials, listens on a TLS port, and accepts `TlsServerSession` connections.
<!-- @after base:net:tls:TlsServer:listen -->
```spec
local TlsServer is srv: TlsServer();
if({ srv:loadPemCredentials(certPem: certText, keyPem: keyText) && srv:listen(host: '127.0.0.1', port: 8443) }, {
	local TlsServerSession is sess: srv:accept(timeoutMs: 5000);
	if({ sess:isConnected() }, {
		local String is req: sess:recvString();
		sess:sendString(text: 'HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK');
		sess:close();
	});
	srv:close();
});
```

<!-- @before base:net:tls:TlsVerifier:verifyServerChain -->
Verifies a server's DER certificate chain against the system trust store and checks hostname/SAN matching for `host`.
<!-- @after base:net:tls:TlsVerifier:verifyServerChain -->
```spec
local Array of String is errOut: Array();
local Boolean is trusted: TlsVerifier():verifyServerChain(
	certChain: derChain,
	host: 'example.com',
	errOut: errOut
);
```
<!-- @end -->

<!-- @before base:net:tls:TlsClient -->
`TlsClient` implements a pure-Spec TLS 1.3 client (`connect`, `sendString`, `recvAllString`, `close`) with X.509 certificate verification enabled by default (`verifyCert: true`).
<!-- @after base:net:tls:TlsClient -->
```spec
local TlsClient is cli: TlsClient();
if({ cli:connect(host: 'example.com', port: 443) }, {
	cli:sendString(text: 'GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n');
	local String is body: cli:recvAllString();
	cli:close();
});
```

<!-- @before base:net:tls:TlsServer -->
`TlsServer` listens for incoming TLS 1.3 connections (`loadPemCredentials` or `setCredentials`, `listen`, `accept`, `close`) and produces [TlsServerSession] instances.
<!-- @after base:net:tls:TlsServer -->
```spec
local TlsServer is tls: TlsServer();
```

<!-- @before base:net:tls:TlsServerSession -->
`TlsServerSession` represents one accepted TLS 1.3 server connection (`acceptHandshake`, `sendString`, `recvString`, `recvChunk`, `clientSni`, `negotiatedCipher`, `close`).
<!-- @after base:net:tls:TlsServerSession -->
```spec
local TlsServerSession is sess: TlsServerSession();
local String is sni: sess:clientSni();
```

<!-- @before base:net:tls:TlsVerifier -->
`TlsVerifier` validates server certificate chains against system roots (`verifyServerChain`) and checks RFC 6125 wildcard/SAN hostname matching (`matchesHost`, `patternMatchesHost`).
<!-- @after base:net:tls:TlsVerifier -->
```spec
local Boolean is match: TlsVerifier():patternMatchesHost(pattern: '*.example.com', host: 'api.example.com');
```
<!-- @end -->
