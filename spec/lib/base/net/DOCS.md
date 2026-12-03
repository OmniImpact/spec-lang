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
