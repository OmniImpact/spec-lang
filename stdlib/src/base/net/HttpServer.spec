#! Package base:net
#! Reusable HTTP/1.1 & HTTPS (TLS 1.3) server over [Socket], [TlsServer], and [ThreadScope].

Class is HttpServer{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'math', 'crypto', as Sha256()],
		['base', 'net', [HttpRequest, HttpResponse, HttpRouter, ITransport, Socket, WebSocket]],
		['base', 'net', 'tls', TlsServer],
		['base', 'net', 'tls', TlsServerSession],
		['base', 'struct', [Array, List]],
		['base', 'sys', as File()],
		['base', 'sys', as Mem()],
		['base', 'sys', 'thread', ThreadScope]
	];

	local Socket is tcpListener: ();
	local TlsServer is tlsListener: ();
	local Boolean is useTls: false;
	local Boolean is running: false;
	local Int is clientTimeoutMs: 15000;
	local Int is maxBodySize: 10485760;
	local Int is maxKeepAliveRequests: 100;
	local HttpRouter is router: ();
	local Array of Function is middlewares: Array();
	local Map of Function is wsRoutes: Map();
	local Function is fallbackHandler: local Function of HttpResponse(HttpRequest is _req){
		return HttpResponse(status: 404, statusText: 'Not Found', body: 'Not Found');
	};

	## Initializes a new [HttpServer] instance with [timeoutMs].
	replace Function is init(Int is timeoutMs: 15000){
		tcpListener: Socket();
		tlsListener: TlsServer();
		useTls: false;
		running: false;
		clientTimeoutMs: timeoutMs;
		maxBodySize: 10485760;
		maxKeepAliveRequests: 100;
		router: HttpRouter();
		middlewares: Array();
		wsRoutes: Map();
	}

	## Configures the maximum allowed request body size in bytes (default 10 MB).
	Function is setMaxBodyBytes(Int is bytes){
		maxBodySize: bytes;
	}

	## Registers a composable middleware `Function of HttpResponse(HttpRequest is req, Function of HttpResponse(HttpRequest) is next)`.
	Function is use(Function of HttpResponse(HttpRequest, Function) is middleware){
		middlewares:add(item: middleware);
	}

	## Registers a handler closure `Function of HttpResponse(HttpRequest is req)` for [method] and [path]
	## (supports `:param` segments and `*` wildcards).
	Function is route(String is method, String is path, Function of HttpResponse(HttpRequest) is handler){
		router:route(method: method, pattern: path, handler: handler);
	}

	## Registers a `GET` route for [path].
	Function is get(String is path, Function of HttpResponse(HttpRequest) is handler){
		router:get(pattern: path, handler: handler);
	}

	## Registers a `POST` route for [path].
	Function is post(String is path, Function of HttpResponse(HttpRequest) is handler){
		router:post(pattern: path, handler: handler);
	}

	## Registers a `PUT` route for [path].
	Function is put(String is path, Function of HttpResponse(HttpRequest) is handler){
		router:put(pattern: path, handler: handler);
	}

	## Registers a `PATCH` route for [path].
	Function is patch(String is path, Function of HttpResponse(HttpRequest) is handler){
		router:patch(pattern: path, handler: handler);
	}

	## Registers a `DELETE` route for [path].
	Function is delete(String is path, Function of HttpResponse(HttpRequest) is handler){
		router:delete(pattern: path, handler: handler);
	}

	## Registers a group of routes under [prefix] via [build]`(HttpRouter is sub)`.
	Function is group(String is prefix, Function(HttpRouter) is build){
		router:group(prefix: prefix, build: build);
	}

	## Mounts all routes from [sub] under [prefix].
	Function is mount(String is prefix, HttpRouter is sub){
		router:mount(prefix: prefix, sub: sub);
	}

	## Registers a WebSocket upgrade handler `Function(WebSocket is ws, HttpRequest is req)` for [path].
	Function is ws(String is path, Function(WebSocket, HttpRequest) is handler){
		wsRoutes:set(key: path, value: handler);
	}

	## Sets the fallback handler invoked when no exact route matches.
	Function is setHandler(Function is handler){
		fallbackHandler: handler;
	}

	## Starts listening for plain HTTP/1.1 on [host]:[port] (`port: 0` selects an ephemeral port).
	Function of Boolean is listen(String is host: '0.0.0.0', Int is port: 8080, Int is backlog: 128){
		useTls: false;
		tcpListener: Socket():listen(host: host, port: port, backlog: backlog);
		if { !tcpListener:isOpen() } then { return false; }
		running: true;
		return true;
	}

	## Starts listening for HTTPS (TLS 1.3) on [host]:[port] with DER [certChain] and 32-byte [ed25519Seed].
	Function of Boolean is listenTls(
		String is host: '0.0.0.0',
		Int is port: 8443,
		Array of Array of Int is certChain,
		Array of Int is ed25519Seed,
		Int is backlog: 128
	){
		useTls: true;
		tlsListener: TlsServer();
		tlsListener:setCredentials(certChain: certChain, ed25519Seed: ed25519Seed);
		if { !tlsListener:listen(host: host, port: port, backlog: backlog) } then { return false; }
		running: true;
		return true;
	}

	## Starts listening for HTTPS (TLS 1.3) on [host]:[port] using PEM-encoded [certPem] and [keyPem]
	## (supports both Ed25519 and ECDSA P-256 private keys).
	Function of Boolean is listenTlsPem(
		String is host: '0.0.0.0',
		Int is port: 8443,
		String is certPem,
		String is keyPem,
		Int is backlog: 128
	){
		useTls: true;
		tlsListener: TlsServer();
		if { !tlsListener:loadPemCredentials(certPem: certPem, keyPem: keyPem) } then { return false; }
		if { !tlsListener:listen(host: host, port: port, backlog: backlog) } then { return false; }
		running: true;
		return true;
	}

	## Starts listening for HTTPS (TLS 1.3) on [host]:[port] by loading PEM files [certPath] and [keyPath].
	Function of Boolean is listenTlsFiles(
		String is host: '0.0.0.0',
		Int is port: 8443,
		String is certPath,
		String is keyPath,
		Int is backlog: 128
	){
		useTls: true;
		tlsListener: TlsServer();
		if { !tlsListener:loadPemFiles(certPath: certPath, keyPath: keyPath) } then { return false; }
		if { !tlsListener:listen(host: host, port: port, backlog: backlog) } then { return false; }
		running: true;
		return true;
	}

	## Computes/returns local port (`Int`).
	Function of Int is localPort(){
		if { useTls } then { return tlsListener:localPort(); }
		return tcpListener:localPort();
	}

	## Executes stop.
	Function is stop(){
		running: false;
		if { useTls } then {
			tlsListener:close();
		} else {
			tcpListener:close();
		}
	}

	local Function of String is defaultStatusText(Int is code){
		return match(when: [
			{ code == 201 }: { 'Created' },
			{ code == 204 }: { 'No Content' },
			{ code == 301 }: { 'Moved Permanently' },
			{ code == 302 }: { 'Found' },
			{ code == 304 }: { 'Not Modified' },
			{ code == 400 }: { 'Bad Request' },
			{ code == 401 }: { 'Unauthorized' },
			{ code == 403 }: { 'Forbidden' },
			{ code == 404 }: { 'Not Found' },
			{ code == 405 }: { 'Method Not Allowed' },
			{ code == 413 }: { 'Payload Too Large' },
			{ code == 429 }: { 'Too Many Requests' },
			{ code == 500 }: { 'Internal Server Error' },
			else: { 'OK' }
		]);
	}

	local Function of HttpRequest is parseRawRequest(String is raw){
		local HttpRequest is req: ();
		local Int is sep: raw:indexOf(search: "\r\n\r\n", default: -1);
		local String is head: if({ sep >= 0 }, { raw:substring(start: 0, end: sep) }, { raw });
		local String is body: if({ sep >= 0 }, { raw:substring(start: sep + 4, end: raw:length()) }, { '' });
		req:body: body;

		local Int is firstNl: head:indexOf(search: "\r\n", default: -1);
		local String is reqLine: if({ firstNl >= 0 }, { head:substring(start: 0, end: firstNl) }, { head });
		local Int is sp1: reqLine:indexOf(search: ' ', default: -1);
		if { sp1 > 0 } then {
			req:method: reqLine:substring(start: 0, end: sp1):trim():toUpper();
			local Int is sp2: reqLine:indexOfFrom(search: ' ', from: sp1 + 1, default: -1);
			if { sp2 > sp1 } then {
				req:url: reqLine:substring(start: sp1 + 1, end: sp2):trim();
			} else {
				req:url: reqLine:substring(start: sp1 + 1, end: reqLine:length()):trim();
			}
		}

		if { firstNl >= 0 } then {
			local Int is pos: firstNl + 2;
			local Int is hLen: head:length();
			while { pos < hLen } {
				local Int is nl: head:indexOfFrom(search: "\r\n", from: pos, default: -1);
				local Int is lineEnd: if({ nl >= 0 }, { nl }, { hLen });
				local String is line: head:substring(start: pos, end: lineEnd);
				local Int is colon: line:indexOf(search: ':', default: -1);
				if { colon > 0 } then {
					local String is k: line:substring(start: 0, end: colon):trim():toLower();
					local String is v: line:substring(start: colon + 1, end: line:length()):trim();
					req:headers:set(key: k, value: v);
				}
				pos: if({ nl >= 0 }, { nl + 2 }, { hLen });
			}
		}
		return req;
	}

	local Function of String is serializeResponse(HttpResponse is resp, Boolean is keepAlive: false){
		local Int is code: if({ resp:status > 0 }, { resp:status }, { 200 });
		local String is stText: if({ resp:statusText != '' }, { resp:statusText }, { defaultStatusText(code: code) });
		local String is out: "HTTP/1.1 {{code}} {{stText}}\r\n";
		local Boolean is hasLen: false;
		local Boolean is hasConn: false;
		local Array of String is outParts: Array([out]);
		local Array of String is ks: resp:headers:keys();
		local Int is i: 0;
		while { i < ks:length() } {
			local String is k: ks:get(index: i, default: '');
			local String is kl: k:toLower();
			if { kl == 'content-length' } then { hasLen: true; }
			if { kl == 'connection' } then { hasConn: true; }
			outParts:add(item: "{{k}}: {{resp:headers:getString(key: k)}}\r\n");
			i: i + 1;
		}
		local Int is ci: 0;
		while { ci < resp:setCookies:length() } {
			outParts:add(item: "Set-Cookie: {{resp:setCookies:get(index: ci, default: '')}}\r\n");
			ci: ci + 1;
		}
		if { !hasLen } then {
			outParts:add(item: "Content-Length: {{resp:body:byteLength()}}\r\n");
		}
		if { !hasConn } then {
			local String is connVal: if({ keepAlive }, { 'keep-alive' }, { 'close' });
			outParts:add(item: "Connection: {{connVal}}\r\n");
		}
		outParts:add(item: "\r\n");
		outParts:add(item: resp:body);
		return outParts:join(separator: '');
	}

	local Function of HttpResponse is runMiddlewareChain(HttpRequest is req, Int is idx){
		if { idx >= middlewares:length() } then {
			return router:dispatch(req: req, fallback: fallbackHandler);
		}
		local Function is mw: middlewares:get(index: idx);
		local Function is nextFn: local Function of HttpResponse(HttpRequest is nextReq){
			return runMiddlewareChain(req: nextReq, idx: idx + 1);
		};
		if { Mem:hasClosure(cb: mw) } then {
			return mw(req, nextFn) as HttpResponse;
		}
		return nextFn(req) as HttpResponse;
	}

	local Function of HttpResponse is dispatchRequest(HttpRequest is req){
		return runMiddlewareChain(req: req, idx: 0);
	}

	## Serves a static file under [rootDir] for [reqPath], rejecting `..` path traversal
	## and supporting `ETag` / `If-None-Match` (`304 Not Modified`).
	Function of HttpResponse is staticFileResponse(String is rootDir, String is reqPath, String is ifNoneMatch: ''){
		local String is p: reqPath;
		local Int is qIdx: p:indexOf(search: '?', default: -1);
		if { qIdx >= 0 } then { p: p:substring(start: 0, end: qIdx); }
		if { p:contains(needle: '..') || p:contains(needle: "\\") } then {
			return HttpResponse(status: 403, statusText: 'Forbidden', body: 'Forbidden');
		}
		if { p == '' || p == '/' } then { p: '/index.html'; }
		local String is fullPath: rootDir . p;
		if { !File:fileExists(path: fullPath) } then {
			return HttpResponse(status: 404, statusText: 'Not Found', body: 'Not Found');
		}
		local String is content: File:fileReadResult(path: fullPath):unwrapOr(default: '');
		local Array of Int is contentBytes: Array();
		local Int is ci: 0;
		while { ci < content:byteLength() } {
			contentBytes:add(item: content:byteAt(index: ci, default: 0) & 255);
			ci: ci + 1;
		}
		local String is etag: "\"" . Sha256:toHex(bytes: Sha256:digest(data: contentBytes)):substring(start: 0, end: 16) . "\"";
		if { ifNoneMatch != '' && ifNoneMatch:trim() == etag } then {
			local HttpResponse is r304: (status: 304, statusText: 'Not Modified', body: '');
			r304:headers:set(key: 'ETag', value: etag);
			return r304;
		}
		local HttpResponse is resp: (status: 200, statusText: 'OK', body: content);
		resp:headers:set(key: 'Content-Type', value: 'application/octet-stream');
		resp:headers:set(key: 'ETag', value: etag);
		if { fullPath:endsWith(suffix: '.html') } then { resp:headers:set(key: 'Content-Type', value: 'text/html; charset=utf-8'); }
		if { fullPath:endsWith(suffix: '.txt') } then { resp:headers:set(key: 'Content-Type', value: 'text/plain; charset=utf-8'); }
		if { fullPath:endsWith(suffix: '.json') } then { resp:headers:set(key: 'Content-Type', value: 'application/json; charset=utf-8'); }
		if { fullPath:endsWith(suffix: '.css') } then { resp:headers:set(key: 'Content-Type', value: 'text/css; charset=utf-8'); }
		if { fullPath:endsWith(suffix: '.js') } then { resp:headers:set(key: 'Content-Type', value: 'application/javascript; charset=utf-8'); }
		if { fullPath:endsWith(suffix: '.svg') } then { resp:headers:set(key: 'Content-Type', value: 'image/svg+xml'); }
		if { fullPath:endsWith(suffix: '.png') } then { resp:headers:set(key: 'Content-Type', value: 'image/png'); }
		if { fullPath:endsWith(suffix: '.jpg') || fullPath:endsWith(suffix: '.jpeg') } then { resp:headers:set(key: 'Content-Type', value: 'image/jpeg'); }
		if { fullPath:endsWith(suffix: '.webp') } then { resp:headers:set(key: 'Content-Type', value: 'image/webp'); }
		if { fullPath:endsWith(suffix: '.ico') } then { resp:headers:set(key: 'Content-Type', value: 'image/x-icon'); }
		if { fullPath:endsWith(suffix: '.wasm') } then { resp:headers:set(key: 'Content-Type', value: 'application/wasm'); }
		return resp;
	}

	local Function of Int is computeExpectedLength(String is raw, Array of Boolean is tooLargeOut){
		local Int is sep: raw:indexOf(search: "\r\n\r\n", default: -1);
		if { sep < 0 } then { return -1; }
		local HttpRequest is tmpReq: parseRawRequest(raw: raw);
		local Int is cl: tmpReq:headers:getString(key: 'content-length', default: '0'):parseInt(default: 0);
		if { cl > maxBodySize } then {
			tooLargeOut:add(item: true);
			return -2;
		}
		return sep + 4 + cl;
	}

	local Function of String is readOneRequest(
		ITransport is transport,
		String is initialRaw,
		Array of String is carryOut,
		Array of Boolean is tooLargeOut
	){
		local [Byte] is rawBuf;
		if { initialRaw:byteLength() > 0 } then {
			rawBuf:appendString(initialRaw);
		}
		local String is raw: rawBuf:toString();
		local Int is expectedTotal: computeExpectedLength(raw: raw, tooLargeOut: tooLargeOut);
		while { expectedTotal != -2 && (expectedTotal < 0 || rawBuf:length() < expectedTotal) } {
			local List of Byte is chunkBytes: transport:recvBytes(maxBytes: 8192);
			if { chunkBytes:length() == 0 } then {
				return rawBuf:toString();
			}
			rawBuf:appendBytes(chunkBytes);
			if { expectedTotal < 0 } then {
				expectedTotal: computeExpectedLength(raw: rawBuf:toString(), tooLargeOut: tooLargeOut);
			}
		}
		raw: rawBuf:toString();
		if { expectedTotal >= 0 && raw:byteLength() > expectedTotal } then {
			carryOut:add(item: raw:substring(start: expectedTotal, end: raw:length()));
			return raw:substring(start: 0, end: expectedTotal);
		}
		return raw;
	}

	local Function is handleTransport(ITransport is transport){
		transport:setReadTimeout(timeoutMs: clientTimeoutMs);
		local String is carry: '';
		local Int is reqCount: 0;
		local Boolean is keepGoing: true;

		while { keepGoing && reqCount < maxKeepAliveRequests } {
			local Array of String is nextCarry: Array();
			local Array of Boolean is tooLarge: Array();
			local String is raw: readOneRequest(transport: transport, initialRaw: carry, carryOut: nextCarry, tooLargeOut: tooLarge);
			carry: nextCarry:get(index: 0, default: '');

			if { tooLarge:length() > 0 } then {
				transport:sendText(text: serializeResponse(resp: HttpResponse:errorJson(status: 413, message: 'Payload Too Large'), keepAlive: false));
				transport:close();
				return;
			}
			if { raw:byteLength() == 0 } then {
				keepGoing: false;
			} else {
				local HttpRequest is req: parseRawRequest(raw: raw);
				local String is upgradeHdr: req:headers:getString(key: 'upgrade'):toLower();
				if { upgradeHdr == 'websocket' && wsRoutes:has(key: req:path()) } then {
					local Function is wsH: wsRoutes:get(key: req:path(), default: fallbackHandler);
					local WebSocket is wsConn: ();
					if { wsConn:upgradeFromHttp(transport: transport, req: req) } then {
						if { Mem:hasClosure(cb: wsH) } then { wsH(wsConn, req); }
						wsConn:close();
						return;
					}
				}
				local Boolean is wantKeepAlive: req:headers:getString(key: 'connection'):toLower() == 'keep-alive';
				local HttpResponse is resp: dispatchRequest(req: req);
				if { transport:sendText(text: serializeResponse(resp: resp, keepAlive: wantKeepAlive)) < 0 } then {
					keepGoing: false;
				} else {
					reqCount: reqCount + 1;
					if { !wantKeepAlive } then { keepGoing: false; }
				}
			}
		}
		transport:close();
	}

	local Function is handlePlainClient(Socket is client){
		handleTransport(transport: client);
	}

	local Function is handleTlsClient(TlsServerSession is sess){
		if { !sess:isConnected() } then {
			sess:close();
			return;
		}
		handleTransport(transport: sess);
	}

	## Accepts and serves a single HTTP or HTTPS connection synchronously.
	Function of Boolean is serveOne(){
		if { !running } then { return false; }
		if { useTls } then {
			local TlsServerSession is sess: tlsListener:accept(timeoutMs: clientTimeoutMs);
			if { !sess:isConnected() } then {
				sess:close();
				return false;
			}
			handleTlsClient(sess: sess);
			return true;
		}
		local Socket is client: tcpListener:accept();
		if { !client:isOpen() } then { return false; }
		handlePlainClient(client: client);
		return true;
	}

	## Runs a concurrent accept loop inside [scope] until `stop()` is called.
	Function is serve(ThreadScope is scope){
		local >>HttpServer<< is srvQ: ();
		local >>TlsServerSession<< is sessQ: ();
		local >>Socket<< is clientQ: ();
		while { running } {
			if { useTls } then {
				if { tlsListener:poll(timeoutMs: 100) } then {
					local TlsServerSession is sess: tlsListener:accept(timeoutMs: clientTimeoutMs);
					if { sess:isConnected() } then {
						srvQ:push(item: :);
						sessQ:push(item: sess);
						scope:spawn(task: local Function(){
							local HttpServer is srv: srvQ:pop(default: HttpServer());
							local TlsServerSession is s: sessQ:pop(default: TlsServerSession());
							srv:handleTlsClient(sess: s);
						});
					}
				}
			} else {
				if { tcpListener:poll(mode: 1, timeoutMs: 100) } then {
					local Socket is client: tcpListener:accept();
					if { client:isOpen() } then {
						srvQ:push(item: :);
						clientQ:push(item: client);
						scope:spawn(task: local Function(){
							local HttpServer is srv: srvQ:pop(default: HttpServer());
							local Socket is c: clientQ:pop(default: Socket());
							srv:handlePlainClient(client: c);
						});
					}
				}
			}
		}
	}
}
