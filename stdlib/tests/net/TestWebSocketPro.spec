#! specunit: suite

Class of SpecUnitTest is TestWebSocketPro{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', SpecError],
		['base', 'net', [HttpRequest, HttpServer, WebSocket, WsHub, WsMessage]],
		['base', 'struct', [Array, List]],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace [Str] is testGroup: ['stdlib', 'net'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Verifies HttpServer WebSocket upgrade, custom headers, binary frames, Ping/Pong, and Close codes.
	Function is testHttpServerWsUpgradePingBinaryClose(){
		local HttpServer is srv: (timeoutMs: 5000);
		local >>String<< is authGot: ();
		local >>Int<< is closeCodeGot: ();
		local >>String<< is closeReasonGot: ();

		srv:ws(path: '/chat', handler: local Function(WebSocket is ws, HttpRequest is req){
			authGot:push(item: req:headers:getString(key: 'authorization'));
			local WsMessage is m1: ws:receiveMessage();
			if { m1:isText() } then {
				ws:sendText(text: "echo:{{m1:text}}");
			}
			local WsMessage is m2: ws:receiveMessage();
			if { m2:isBinary() } then {
				ws:sendBinary(data: m2:binary);
			}
			local WsMessage is m3: ws:receiveMessage();
			closeCodeGot:push(item: m3:closeCode);
			closeReasonGot:push(item: m3:closeReason);
		});

		Assert:isTrue(srv:listen(host: '127.0.0.1', port: 0));
		local Int is port: srv:localPort();

		local >>String<< is textReply: ();
		local >>Int<< is binLen: ();
		local >>HttpServer<< is srvQ: ();
		srvQ:push(item: srv);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					srvQ:pop(default: HttpServer()):serveOne();
				});
				scope:spawn(task: local Function(){
					local WebSocket is cli: ();
					local Map of String is hdrs: (table: ['Authorization': 'Bearer spec-jwt']);
					if { cli:connectUrl(url: "ws://127.0.0.1:{{port}}/chat?room=dev", headers: hdrs, timeoutMs: 5000) } then {
						cli:sendPing(payload: 'hb');
						cli:sendText(text: 'hello-ws');
						textReply:push(item: cli:receiveText());
						local [Byte] is binPayload;
						binPayload:push(1 as Byte);
						binPayload:push(2 as Byte);
						binPayload:push(3 as Byte);
						binPayload:push(4 as Byte);
						cli:sendBinary(data: binPayload);
						local WsMessage is binResp: cli:receiveMessage();
						binLen:push(item: binResp:binary:length());
						cli:close(code: 1001, reason: 'going away');
					}
				});
			}
		);
		srv:stop();

		Assert:areEqualString('Bearer spec-jwt', authGot:pop(default: ''));
		Assert:areEqualString('echo:hello-ws', textReply:pop(default: ''));
		Assert:areEqualInt(4, binLen:pop(default: 0));
		Assert:areEqualInt(1001, closeCodeGot:pop(default: 0));
		Assert:areEqualString('going away', closeReasonGot:pop(default: ''));
	}

	## Verifies wss:// (WebSocket over TLS 1.3) through HttpServer:listenTls and WebSocket:connectUrl.
	Function is testWssOverTls13(){
		local Array of Int is seed: Array([
			11, 22, 33, 44, 55, 66, 77, 88, 99, 100, 101, 102, 103, 104, 105, 106,
			107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122
		]);
		local Array of Array of Int is certs: Array([Array([48, 3, 2, 1, 1])]);

		local HttpServer is srv: (timeoutMs: 5000);
		srv:ws(path: '/secure', handler: local Function(WebSocket is ws, HttpRequest is _req){
			local String is msg: ws:receiveText();
			ws:sendText(text: "tls:{{msg}}");
		});
		Assert:isTrue(srv:listenTls(host: '127.0.0.1', port: 0, certChain: certs, ed25519Seed: seed));
		local Int is port: srv:localPort();

		local >>String<< is replyQ: ();
		local >>HttpServer<< is srvQ: ();
		srvQ:push(item: srv);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					srvQ:pop(default: HttpServer()):serveOne();
				});
				scope:spawn(task: local Function(){
					local WebSocket is cli: ();
					if { cli:connectUrl(url: "wss://127.0.0.1:{{port}}/secure", timeoutMs: 5000, verifyTls: false) } then {
						cli:sendText(text: 'secret-frame');
						replyQ:push(item: cli:receiveText());
						cli:close();
					}
				});
			}
		);
		srv:stop();

		Assert:areEqualString('tls:secret-frame', replyQ:pop(default: ''));
	}

	## Verifies WsHub room registration, broadcast, and excludeId delivery.
	Function is testWsHubRoomBroadcast(){
		local HttpServer is srv: (timeoutMs: 5000);
		local WsHub is hub: ();
		local |Int| is joinedCount: 0;

		srv:ws(path: '/room', handler: local Function(WebSocket is ws, HttpRequest is req){
			local String is cid: req:headers:getString(key: 'x-client-id');
			hub:register(clientId: cid, ws: ws);
			hub:join(clientId: cid, room: 'alpha');
			local Int is n: joinedCount:add(delta: 1) + 1;
			if { n == 2 } then {
				hub:broadcastRoom(room: 'alpha', text: 'hello-room', excludeId: 'c1');
			}
			# Wait for client close
			ws:receiveMessage();
			hub:unregister(clientId: cid);
		});

		Assert:isTrue(srv:listen(host: '127.0.0.1', port: 0));
		local Int is port: srv:localPort();

		local >>String<< is c2Got: ();
		local >>HttpServer<< is srvQ: ();
		local >>HttpServer<< is stopQ: ();
		srvQ:push(item: srv);
		stopQ:push(item: srv);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					local WebSocket is c1: ();
					local WebSocket is c2: ();
					local Map of String is h1: (table: ['X-Client-Id': 'c1']);
					local Map of String is h2: (table: ['X-Client-Id': 'c2']);
					if { c2:connectUrl(url: "ws://127.0.0.1:{{port}}/room", headers: h2, timeoutMs: 5000) } then {
						if { c1:connectUrl(url: "ws://127.0.0.1:{{port}}/room", headers: h1, timeoutMs: 5000) } then {
							c2Got:push(item: c2:receiveText());
							c1:close();
						}
						c2:close();
					}
					stopQ:pop(default: HttpServer()):stop();
				});

				local HttpServer is sRef: srvQ:pop(default: HttpServer());
				sRef:serve(scope: scope);
			}
		);

		Assert:areEqualString('hello-room', c2Got:pop(default: ''));
		Assert:areEqualInt(0, hub:clientCount());
	}
}
