#! Package specserv:server
#! Concurrent HTTP/1.1 + WebSocket server for a single [SiteConfig] directory,
#! powered by [HttpServer], [HttpMiddleware], and [WsHub].

Class is SiteServer{
	replace [String] is namespace: ['specserv', 'server'];

	merge [[String]] is using: [
		['specserv', 'model', SiteConfig],
		['specserv', 'server', SpecPageRunner],
		['base', 'core', SpecError],
		['base', 'data', as Json()],
		['base', 'math', 'crypto', as CryptoRandom()],
		['base', 'net', [HttpMiddleware, HttpRequest, HttpResponse, HttpServer, WebSocket, WsHub]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as File(), as Process(), as Time()]],
		['base', 'sys', 'thread', ThreadScope]
	];

	SiteConfig is site: ();
	Boolean is running: false;
	>>Boolean<< is stopSignal: ();
	>>String<< is logChannel: ();

	local HttpServer is httpServer: (timeoutMs: 3000);
	local WsHub is logHub: ();

	local Function is emitLog(String is msg){
		logChannel:push(item: msg);
		logHub:broadcast(text: msg);
	}

	local Function of String is formatDuration(Int is elapsedNs){
		local Int is us: elapsedNs / 1000;
		if { us < 0 } then { us: 0; }
		if { us < 1000 } then {
			return "{{us}}us";
		}
		if { us < 1000000 } then {
			local Int is ms: us / 1000;
			local Int is tenths: (us % 1000) / 100;
			return "{{ms}}.{{tenths}}ms";
		}
		local Int is secs: us / 1000000;
		local Int is tenths: (us % 1000000) / 100000;
		return "{{secs}}.{{tenths}}s";
	}

	local Function of String is cleanRoot(){
		local String is root: site:directory;
		while { root:endsWith(suffix: '/') && root:length() > 1 } {
			root: root:substring(start: 0, end: root:length() - 1);
		}
		return root;
	}

	local Function of HttpResponse is handleSiteRequest(HttpRequest is req){
		local Int is startNs: monotonicNs();
		local String is reqPath: req:path();
		if { reqPath:contains(needle: '..') || reqPath:contains(needle: "\\") } then {
			emitLog(msg: ":{{site:port}} {{req:method}} {{reqPath}} -> 403 ({{formatDuration(elapsedNs: monotonicNs() - startNs)}})");
			return HttpResponse(status: 403, statusText: 'Forbidden', body: '403 Forbidden'):setHeader(name: 'Server', value: 'SpecServ/0.2');
		}

		local String is root: cleanRoot();
		local String is rel: if({ reqPath == '' || reqPath == '/' }, { '/index.html' }, { reqPath });
		if { !rel:startsWith(prefix: '/') } then { rel: "/{{rel}}"; }
		local String is fsPath: root . rel;

		if { !fileExists(path: fsPath) && fileExists(path: "{{fsPath}}/index.html") } then {
			rel: "{{rel}}/index.html";
			fsPath: "{{fsPath}}/index.html";
		}

		if { fileExists(path: fsPath) && fsPath:endsWith(suffix: '.spec') } then {
			local Map of String is getArgs: req:queryParams();
			local Map of String is postArgs: if({ req:method:toUpper() == 'POST' }, { req:formParams() }, { Map() });
			local SpecPageRunner is pr: SpecPageRunner():runPage(specPath: fsPath, docRoot: site:directory, getArgs: getArgs, postArgs: postArgs);
			if { !pr:ok } then {
				emitLog(msg: ":{{site:port}} {{req:method}} {{reqPath}} -> {{pr:statusCode}} ({{formatDuration(elapsedNs: monotonicNs() - startNs)}})");
				return HttpResponse(status: pr:statusCode, body: pr:errorMessage):setHeader(name: 'Content-Type', value: 'text/plain; charset=utf-8'):setHeader(name: 'Server', value: 'SpecServ/0.2');
			}
			local HttpResponse is pageResp: (status: pr:statusCode, body: pr:body);
			pageResp:setHeader(name: 'Content-Type', value: pr:contentType);
			pageResp:setHeader(name: 'Server', value: 'SpecServ/0.2');
			local Array of String is hk: pr:headers:keys();
			times hk:length() { (Int is i)
				local String is k: hk:get(index: i, default: '');
				pageResp:setHeader(name: k, value: pr:headers:getString(key: k));
			}
			emitLog(msg: ":{{site:port}} {{req:method}} {{reqPath}} -> {{pr:statusCode}} ({{formatDuration(elapsedNs: monotonicNs() - startNs)}})");
			return pageResp;
		}

		local HttpResponse is resp: httpServer:staticFileResponse(
			rootDir: root,
			reqPath: rel,
			ifNoneMatch: req:header(name: 'if-none-match')
		);
		if { resp:status == 404 } then {
			resp:body: "<h1>404 Not Found</h1><p>{{reqPath}}</p>";
			resp:setHeader(name: 'Content-Type', value: 'text/html; charset=utf-8');
		}
		resp:setHeader(name: 'Server', value: 'SpecServ/0.2');
		emitLog(msg: ":{{site:port}} {{req:method}} {{reqPath}} -> {{resp:status}} ({{formatDuration(elapsedNs: monotonicNs() - startNs)}})");
		return resp;
	}

	local Function is configureServer(){
		httpServer: HttpServer(timeoutMs: 3000);
		local HttpMiddleware is mw: ();
		httpServer:use(middleware: mw:gzip(minBytes: 512));

		httpServer:get(path: '/_specserv/status', handler: local Function of HttpResponse(HttpRequest is _req){
			local Map of Any is info: (table: [
				'site': site:name,
				'directory': site:directory,
				'port': Json:number(n: site:port),
				'wsClients': Json:number(n: logHub:clientCount())
			]);
			return HttpResponse:json(value: info):setHeader(name: 'Server', value: 'SpecServ/0.2');
		});

		httpServer:ws(path: '/_specserv/ws', handler: local Function(WebSocket is ws, HttpRequest is _req){
			local String is cid: CryptoRandom:uuidV4();
			logHub:register(clientId: cid, ws: ws);
			ws:sendText(text: "connected:{{site:name}}");
			while { ws:isOpen() } {
				if { ws:poll(timeoutMs: 200) } then {
					if { ws:receiveMessage():isClose() } then {
						ws:close();
					}
				}
			}
			logHub:unregister(clientId: cid);
		});

		httpServer:setHandler(handler: local Function of HttpResponse(HttpRequest is req){
			return handleSiteRequest(req: req);
		});
	}

	## Starts serving the configured [site] until [requestStop] is called.
	Function is serveLoop(){
		configureServer();
		if { !httpServer:listen(host: '127.0.0.1', port: site:port) } then {
			emitLog(msg: "Failed to bind :{{site:port}}");
			running: false;
			return;
		}

		running: true;
		emitLog(msg: "Serving {{site:directory}} at http://localhost:{{site:port}}");
		local >>SiteServer<< is selfQ: ();
		selfQ:push(item: :);
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ true },
			body: local Function(ThreadScope is scope){
				local SiteServer is srvRef: selfQ:pop(default: SiteServer());
				srvRef:httpServer:serve(scope: scope);
				while { srvRef:running } {
					if { srvRef:stopSignal:pop(default: false) } then {
						srvRef:running: false;
						srvRef:httpServer:stop();
					} else {
						sleep(milliseconds: 25);
					}
				}
				srvRef:httpServer:stop();
			}
		);
		emitLog(msg: "Stopped :{{site:port}}");
	}

	## Signals the running server to shut down cleanly.
	Function is requestStop(){
		running: false;
		stopSignal:push(item: true);
		httpServer:stop();
	}
}
