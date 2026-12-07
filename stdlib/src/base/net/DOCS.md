# `base:net` Symbol Guides

Detailed examples for `Http`, `HttpServer`, `Socket`, and `Url`.

<!-- @before base:net:Http:get -->
Issues an asynchronous HTTP/HTTPS GET request inside `scope`, invoking `onSuccess` with `HttpResponse` or `onError` with `SpecError of HttpError`.
<!-- @after base:net:Http:get -->
```spec
merge [[String]] is using: [
	['base', 'sys', 'thread', ThreadScope],
	['base', 'net', [Http, HttpResponse, HttpError]],
	['base', 'core', SpecError]
];

ThreadScope:open(body: local Function(ThreadScope is scope){
	Http():get(
		scope: scope,
		url: 'https://example.com',
		onSuccess: local Function(HttpResponse is resp){
			local Int is code: resp:statusCode;
		},
		onError: local Function(SpecError of HttpError is _e){}
	);
});
```

<!-- @before base:net:HttpServer:route -->
Registers a handler for `(method, path)` on an embedded HTTP/HTTPS server.
<!-- @after base:net:HttpServer:route -->
```spec
merge [[String]] is using: [
	['base', 'net', [HttpServer, HttpRequest, HttpResponse]]
];

local HttpServer is srv: HttpServer();
srv:route(method: 'GET', path: '/health', handler: local Function of HttpResponse(HttpRequest is _req){
	return HttpResponse(statusCode: 200, body: '{"status":"ok"}');
});
```

<!-- @before base:net:Socket:connect -->
Opens a TCP client connection to `(host, port)` with an explicit `timeoutMs`.
<!-- @after base:net:Socket:connect -->
```spec
merge [[String]] is using: [
	['base', 'net', Socket]
];

local Socket is sock: Socket():connect(host: '127.0.0.1', port: 8080, timeoutMs: 3000);
if({ sock:isOpen() }, {
	sock:sendString(text: 'PING\n');
	local String is reply: sock:receiveString(maxBytes: 1024);
	sock:close();
});
```

<!-- @before base:net:Url:parse -->
Parses a raw URL string into scheme, host, port, path, and query components.
<!-- @after base:net:Url:parse -->
```spec
merge [[String]] is using: [
	['base', 'net', Url]
];

local Url is u: Url:parse(raw: 'https://example.com:8443/docs?q=spec');
local String is target: u:requestTarget();
```
<!-- @end -->

<!-- @before base:net:Http:post -->
Sends an asynchronous HTTP POST request inside a `ThreadScope` with a JSON or text payload and returns a `Task of HttpResponse`.
<!-- @after base:net:Http:post -->
```spec
ThreadScope:open(
	onError: local Function of Boolean(SpecError is _e){ return false; },
	body: local Function(ThreadScope is scope){
		local Task of HttpResponse is t: Http():post(
			scope: scope,
			url: 'http://127.0.0.1:8080/api/items',
			body: '{"name":"spec"}',
			onSuccess: local Function(HttpResponse is resp){
				if({ resp:isOk() }, {
					# Handle resp:body
				});
			}
		);
	}
);
```

<!-- @before base:net:WebSocket:connect -->
Connects a `WebSocket` client, sends text frames with `sendText`, and receives frames with `receiveText`.
<!-- @after base:net:WebSocket:connect -->
```spec
local WebSocket is ws: WebSocket();
if({ ws:connect(host: '127.0.0.1', port: 8080, path: '/ws') }, {
	ws:sendText(text: 'hello');
	local String is reply: ws:receiveText();
	ws:close();
});
```

<!-- @before base:net:UdpSocket:bind -->
Binds a `UdpSocket` to a local port and sends or receives `UdpPacket` datagrams.
<!-- @after base:net:UdpSocket:bind -->
```spec
local UdpSocket is udp: UdpSocket():bind(host: '127.0.0.1', port: 0);
if({ udp:isOpen() }, {
	udp:sendStringTo(host: '127.0.0.1', port: udp:localPort(), text: 'ping');
	local UdpPacket is pkt: udp:receiveFrom(maxBytes: 1024);
	udp:close();
});
```
<!-- @end -->

<!-- @before base:net:Socket -->
`Socket` wraps TCP client/server sockets (`connect`, `listen`, `accept`, `send`, `sendString`, `receive`, `receiveString`, `poll`, `setTimeout`, `close`). Use `Socket` for raw TCP protocols, or [Http] / [WebSocket] / `TlsClient` for higher-level protocols.
<!-- @after base:net:Socket -->
```spec
local Socket is srv: Socket():listen(host: '127.0.0.1', port: 0);
local Int is boundPort: srv:localPort();
srv:close();
```

<!-- @before base:net:UdpSocket -->
`UdpSocket` provides connectionless UDP datagram sockets (`bind`, `sendTo`, `sendStringTo`, `receiveFrom`, `poll`, `setTimeout`, `close`).
<!-- @after base:net:UdpSocket -->
```spec
local UdpSocket is u: UdpSocket():bind(host: '127.0.0.1', port: 0);
u:close();
```

<!-- @before base:net:UdpPacket -->
`UdpPacket` represents a datagram received by [UdpSocket]`::receiveFrom`, containing `data`, `host`, `port`, `length`, and `text()`.
<!-- @after base:net:UdpPacket -->
```spec
local UdpPacket is pkt: UdpPacket(data: [], host: '127.0.0.1', port: 9000, length: 0);
```

<!-- @before base:net:Url -->
`Url` parses HTTP/HTTPS/WS URLs (`Url:parse(raw:)`) into `scheme`, `host`, `port`, `path`, and `query`, and resolves relative redirect locations (`resolve(location:)`).
<!-- @after base:net:Url -->
```spec
local Url is u: Url:parse(raw: 'https://example.com:8443/docs?q=1');
local Boolean is tls: u:isHttps();
```

<!-- @before base:net:Http -->
`Http` performs asynchronous HTTP/1.1 and HTTPS requests (`get`, `post`, `send`) inside a [ThreadScope], returning a `Task of HttpResponse` with automatic redirect handling.
<!-- @after base:net:Http -->
```spec
# Http():get(scope: scope, url: 'https://example.com', onSuccess: local Function(HttpResponse is r){});
```

<!-- @before base:net:HttpRequest -->
`HttpRequest` configures an outgoing HTTP request (`method`, `url`, `body`, `timeoutMs`, `maxRedirects`) with builder helpers `setHeader`, `withBody`, and `withTimeout`.
<!-- @after base:net:HttpRequest -->
```spec
local HttpRequest is req: HttpRequest(method: 'GET', url: 'http://127.0.0.1:8080/health')
	:setHeader(name: 'Accept', value: 'application/json');
```

<!-- @before base:net:HttpResponse -->
`HttpResponse` holds an HTTP status code, status text, headers, and response body, with `isOk()`, `isRedirect()`, and case-insensitive `header(name:, default:)`.
<!-- @after base:net:HttpResponse -->
```spec
local HttpResponse is resp: HttpResponse(status: 200, statusText: 'OK', body: '{"ok":true}');
local Boolean is ok: resp:isOk();
```

<!-- @before base:net:HttpServer -->
`HttpServer` is an embeddable HTTP/1.1 & HTTPS server (`route`, `setHandler`, `listen`, `listenTls`, `staticFileResponse`, `serveOne`, `serve`).
<!-- @after base:net:HttpServer -->
```spec
local HttpServer is srv: HttpServer();
srv:route(method: 'GET', path: '/ping', handler: local Function of HttpResponse(HttpRequest is _req){
	return HttpResponse(status: 200, statusText: 'OK', body: 'pong');
});
```

<!-- @before base:net:WebSocket -->
`WebSocket` implements RFC 6455 client/server upgrade handshakes (`connect`, `acceptHandshake`) and text framing (`sendText`, `receiveText`, `close`).
<!-- @after base:net:WebSocket -->
```spec
local String is acceptKey: WebSocket():computeAcceptKey(clientKey: 'dGhlIHNhbXBsZSBub25jZQ==');
```

<!-- @before base:net:FtpClient -->
`FtpClient` connects to FTP servers (`connect`, `login`, `pwd`, `cwd`, `list`, `upload`, `download`, `delete`, `quit`).
<!-- @after base:net:FtpClient -->
```spec
local FtpClient is ftp: FtpClient(timeoutMs: 5000);
```

<!-- @before base:net:FtpServer -->
`FtpServer` implements an embeddable FTP server (`setCredentials`, `listen`, `serveOne`, `serve`, `stop`) jailed to `rootDir`.
<!-- @after base:net:FtpServer -->
```spec
local FtpServer is ftpd: FtpServer(rootDir: '.', pasvHost: '127.0.0.1');
ftpd:setCredentials(username: 'user', password: 'pass');
```

<!-- @before base:net:SpecServePage -->
`SpecServePage` is the base request/response page handler used by `specserve` dynamic routes, exposing `getArgs`, `postArgs`, `statusCode()`, `contentType()`, `headers()`, and `body()`.
<!-- @after base:net:SpecServePage -->
```spec
local SpecServePage is page: SpecServePage();
local Int is code: page:statusCode();
```
<!-- @end -->
