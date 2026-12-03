# `base:net` & `base:net:tls`

Cross-platform networking, pure-Spec TLS 1.3, HTTP/1.1 client/server, WebSockets, UDP, and FTP.

## Key Types

- **`base:net`**: `Socket`, `UdpSocket`, `UdpPacket`, `Url`, `Http`, `HttpRequest`, `HttpResponse`, `HttpServer`, `WebSocket`, `FtpClient`, `FtpServer`, `SpecServePage`, `HttpError`, `NetError`.
- **`base:net:tls`**: `TlsClient`, `TlsVerifier` (X.509 + RFC 6125 hostname verification), `TlsServer`, `TlsServerSession`, `TlsError`.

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
