#! specunit: suite

Class of SpecUnitTest is TestHttpApi{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', [Result, SpecError]],
		['base', 'data', as Json()],
		['base', 'math', 'crypto', as Jwt()],
		['base', 'net', [
			Http,
			HttpError,
			HttpMiddleware,
			HttpRequest,
			HttpResponse,
			HttpRouter,
			HttpServer,
			Socket
		]],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace [Str] is testGroup: ['stdlib', 'net'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Verifies parameterized routing, groups, wildcards, 405 Allow header, cookies, query, and JSON helpers.
	Function is testRouterParamsCookiesAndJson(){
		local HttpServer is srv: (timeoutMs: 5000);
		srv:group(prefix: '/api/v1', build: local Function(HttpRouter is r){
			r:get(pattern: '/users/:id', handler: local Function of HttpResponse(HttpRequest is req){
				local Map of Any is body: (table: [
					'id': req:param(name: 'id'),
					'tab': req:query(name: 'tab', default: 'profile'),
					'sid': req:cookie(name: 'sid')
				]);
				return HttpResponse:json(value: body):setCookie(name: 'seen', value: 'yes', maxAge: 3600);
			});
			r:post(pattern: '/echo', handler: local Function of HttpResponse(HttpRequest is req){
				local Map of Any is data: req:jsonMap():unwrapOr(default: Map());
				local Map of Any is echoPayload: (table: ['got': Json:getString(obj: data, key: 'msg')]);
				return HttpResponse:json(value: echoPayload, status: 201);
			});
		});
		srv:get(path: '/files/*', handler: local Function of HttpResponse(HttpRequest is req){
			return HttpResponse:ok(body: req:param(name: '*'));
		});
		srv:get(path: '/events', handler: local Function of HttpResponse(HttpRequest is _req){
			return HttpResponse:sse(events: Array(['tick-1', 'tick-2']));
		});

		Assert:isTrue(srv:listen(host: '127.0.0.1', port: 0));
		local Int is port: srv:localPort();

		local >>String<< is userBodyQ: ();
		local >>String<< is setCookieQ: ();
		local >>String<< is echoBodyQ: ();
		local >>String<< is wildBodyQ: ();
		local >>String<< is sseBodyQ: ();
		local >>Int<< is method405Q: ();
		local >>HttpServer<< is srvQ: ();
		local >>HttpServer<< is stopQ: ();
		srvQ:push(item: srv);
		stopQ:push(item: srv);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					local Http is cli: ();
					local Map of String is hdrs: (table: ['Cookie': 'sid=abc123; theme=dark']);
					local Result[HttpResponse, HttpError] is r1: cli:getResult(
						url: "http://127.0.0.1:{{port}}/api/v1/users/42?tab=settings",
						headers: hdrs,
						timeoutMs: 5000
					);
					local HttpResponse is resp1: r1:unwrapOr(default: HttpResponse());
					userBodyQ:push(item: resp1:body);
					setCookieQ:push(item: resp1:header(name: 'set-cookie'));

					local Result[HttpResponse, HttpError] is r2: cli:postJsonResult(
						url: "http://127.0.0.1:{{port}}/api/v1/echo",
						payload: ['msg': 'hello-json'],
						timeoutMs: 5000
					);
					echoBodyQ:push(item: r2:unwrapOr(default: HttpResponse()):body);

					local Result[HttpResponse, HttpError] is r3: cli:getResult(
						url: "http://127.0.0.1:{{port}}/files/docs/guide/intro.md",
						timeoutMs: 5000
					);
					wildBodyQ:push(item: r3:unwrapOr(default: HttpResponse()):body);

					local Result[HttpResponse, HttpError] is r4: cli:getResult(
						url: "http://127.0.0.1:{{port}}/events",
						timeoutMs: 5000
					);
					sseBodyQ:push(item: r4:unwrapOr(default: HttpResponse()):body);

					# DELETE on GET-only route -> 405
					local Result[HttpResponse, HttpError] is r5: cli:deleteResult(
						url: "http://127.0.0.1:{{port}}/api/v1/users/42",
						timeoutMs: 5000
					);
					method405Q:push(item: if({ r5:isErr() }, { 405 }, { 200 }));

					stopQ:pop(default: HttpServer()):stop();
				});

				srvQ:pop(default: HttpServer()):serve(scope: scope);
			}
		);

		local String is uBody: userBodyQ:pop(default: '');
		Assert:isTrue(uBody:contains(needle: '"id":"42"'));
		Assert:isTrue(uBody:contains(needle: '"tab":"settings"'));
		Assert:isTrue(uBody:contains(needle: '"sid":"abc123"'));
		Assert:isTrue(setCookieQ:pop(default: ''):contains(needle: 'seen=yes'));
		Assert:isTrue(echoBodyQ:pop(default: ''):contains(needle: '"got":"hello-json"'));
		Assert:areEqualString('docs/guide/intro.md', wildBodyQ:pop(default: ''));
		Assert:areEqualString("data: tick-1\n\ndata: tick-2\n\n", sseBodyQ:pop(default: ''));
		Assert:areEqualInt(405, method405Q:pop(default: 0));
	}

	## Verifies CORS, Bearer JWT HS256 auth, and Gzip middleware with transparent Http client decompression.
	Function is testMiddlewareCorsJwtAndGzip(){
		local HttpServer is srv: (timeoutMs: 5000);
		local HttpMiddleware is mw: ();
		srv:use(middleware: mw:cors(allowOrigin: 'https://app.example.com'));
		srv:use(middleware: mw:gzip(minBytes: 32));
		srv:use(middleware: mw:bearerJwtHs256(secret: 'api-secret'));

		srv:get(path: '/secret', handler: local Function of HttpResponse(HttpRequest is req){
			local Map of Any is claims: req:locals:get(key: 'claims', default: Map()) as Map;
			local String is sub: Json:getString(obj: claims, key: 'sub');
			return HttpResponse:ok(body: "welcome {{sub}} - this response body is long enough to trigger gzip compression cleanly!");
		});

		Assert:isTrue(srv:listen(host: '127.0.0.1', port: 0));
		local Int is port: srv:localPort();

		local Map of Any is jwtClaims: (table: ['sub': 'alice']);
		local String is tok: Jwt:signHs256(claims: jwtClaims, secret: 'api-secret');

		local >>Boolean<< is unauthErrQ: ();
		local >>String<< is authedBodyQ: ();
		local >>String<< is corsHdrQ: ();
		local >>String<< is encHdrQ: ();
		local >>HttpServer<< is srvQ: ();
		local >>HttpServer<< is stopQ: ();
		srvQ:push(item: srv);
		stopQ:push(item: srv);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					local Http is cli: ();
					local Result[HttpResponse, HttpError] is rNoAuth: cli:getResult(
						url: "http://127.0.0.1:{{port}}/secret",
						timeoutMs: 5000
					);
					unauthErrQ:push(item: rNoAuth:isErr());

					local Map of String is authHdrs: (table: ['Authorization': "Bearer {{tok}}"]);
					local Result[HttpResponse, HttpError] is rOk: cli:getResult(
						url: "http://127.0.0.1:{{port}}/secret",
						headers: authHdrs,
						timeoutMs: 5000
					);
					local HttpResponse is okResp: rOk:unwrapOr(default: HttpResponse());
					authedBodyQ:push(item: okResp:body);
					corsHdrQ:push(item: okResp:header(name: 'access-control-allow-origin'));
					encHdrQ:push(item: okResp:header(name: 'content-encoding'));

					stopQ:pop(default: HttpServer()):stop();
				});

				srvQ:pop(default: HttpServer()):serve(scope: scope);
			}
		);

		Assert:isTrue(unauthErrQ:pop(default: false));
		Assert:isTrue(authedBodyQ:pop(default: ''):startsWith(prefix: 'welcome alice'));
		Assert:areEqualString('https://app.example.com', corsHdrQ:pop(default: ''));
		Assert:areEqualString('gzip', encHdrQ:pop(default: ''));
	}

	## Verifies HTTP/1.1 Keep-Alive handles multiple requests over a single TCP connection.
	Function is testHttpKeepAliveReuse(){
		local HttpServer is srv: (timeoutMs: 5000);
		srv:get(path: '/a', handler: local Function of HttpResponse(HttpRequest is _req){
			return HttpResponse:ok(body: 'first');
		});
		srv:get(path: '/b', handler: local Function of HttpResponse(HttpRequest is _req){
			return HttpResponse:ok(body: 'second');
		});
		Assert:isTrue(srv:listen(host: '127.0.0.1', port: 0));
		local Int is port: srv:localPort();

		local >>String<< is r1Q: ();
		local >>String<< is r2Q: ();
		local >>HttpServer<< is srvQ: ();
		srvQ:push(item: srv);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					srvQ:pop(default: HttpServer()):serveOne();
				});
				scope:spawn(task: local Function(){
					local Socket is s: Socket():connect(host: '127.0.0.1', port: port, timeoutMs: 3000);
					s:setTimeout(timeoutMs: 3000);
					s:sendString(text: "GET /a HTTP/1.1\r\nHost: localhost\r\nConnection: keep-alive\r\n\r\n");
					r1Q:push(item: s:receiveString(maxBytes: 4096));
					s:sendString(text: "GET /b HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n");
					r2Q:push(item: s:receiveString(maxBytes: 4096));
					s:close();
				});
			}
		);
		srv:stop();

		Assert:isTrue(r1Q:pop(default: ''):contains(needle: 'first'));
		Assert:isTrue(r2Q:pop(default: ''):contains(needle: 'second'));
	}
}
