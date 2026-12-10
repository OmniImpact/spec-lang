# `base:net` & `base:net:tls`

Cross-platform networking, pure-Spec TLS 1.3, HTTP/1.1 client & server, WebSockets, UDP, and FTP.

> Related guides: [TLS 1.3 (`base:net:tls`)](tls/README.md) · [Cryptography (`base:math:crypto`)](../math/crypto/README.md) · [Structured Concurrency (`base:sys:thread`)](../sys/thread/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

### Sockets, URLs & Protocols (`base:net`)
- [`ITransport`](ITransport.spec) — Uniform byte-stream transport contract implemented by [`Socket`](Socket.spec), [`TlsClient`](tls/TlsClient.spec), and [`TlsServerSession`](tls/TlsServerSession.spec).
- [`Socket`](Socket.spec), [`UdpSocket`](UdpSocket.spec), [`UdpPacket`](UdpPacket.spec) — TCP and UDP socket transport.
- [`Url`](Url.spec) — URL parser (`http`, `https`, `ws`, `wss`), percent-encoding/decoding, and query-string codec.
- [`Http`](Http.spec), [`HttpRequest`](HttpRequest.spec), [`HttpResponse`](HttpResponse.spec), [`HttpRouter`](HttpRouter.spec), [`HttpMiddleware`](HttpMiddleware.spec), [`HttpServer`](HttpServer.spec), [`HttpError`](HttpError.spec), [`SpecServePage`](SpecServePage.spec) — HTTP/1.1 client (HTTPS via [`TlsClient`](tls/TlsClient.spec), transparent gzip decompression, sync `Result` + async `Task` APIs) and embedded server with parameterized routing (`:param`, `*`, `group`), composable middleware (CORS, JWT auth, gzip, body limits), HTTP/1.1 Keep-Alive, cookies, SSE, and `JsonMapper` integration.
- [`WebSocket`](WebSocket.spec), [`WsMessage`](WsMessage.spec), [`WsOpcode`](WsOpcode.spec), [`WsHub`](WsHub.spec) — Full RFC 6455 WebSocket (`ws://` and `wss://` over `ITransport`) with CSPRNG masking/nonces, Ping/Pong heartbeats, fragmentation, close codes, `HttpServer:ws(...)` upgrade handoff, and thread-safe room broadcast hub.
- [`FtpClient`](FtpClient.spec), [`FtpServer`](FtpServer.spec), [`NetError`](NetError.spec) — FTP client/server and typed network errors.

### TLS 1.3 (`base:net:tls`)
- See [`base:net:tls`](tls/README.md) for [`TlsClient`](tls/TlsClient.spec), [`TlsVerifier`](tls/TlsVerifier.spec), [`TlsServer`](tls/TlsServer.spec), [`TlsServerSession`](tls/TlsServerSession.spec), and [`TlsError`](tls/TlsError.spec).

---

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'net', [Http, HttpResponse]],
	['base', 'sys', as Output()]
];

Http:get(
	url: 'https://example.com',
	onSuccess: local Function(HttpResponse is resp){
		line('Status: ' . (resp:statusCode as String));
	},
	onError: local Function(SpecError is err){
		line('Request failed: ' . err:toString());
	}
);
```
