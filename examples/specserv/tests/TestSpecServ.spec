#! specunit: suite

Class of SpecUnitTest is TestSpecServ{
	replace [String] is namespace: ['specserv', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', [Result, SpecError]],
		['base', 'net', [Http, HttpError, HttpResponse, Url, WebSocket]],
		['base', 'theo', [TheoBuffer, TheoRenderer]],
		['base', 'sys', [as File(), as Process()]],
		['base', 'sys', 'thread', ThreadScope],
		['specserv', 'model', [ServerConfig, SiteConfig]],
		['specserv', 'server', SiteServer],
		['specserv', 'coordinator', SpecServCoordinator],
		['specserv', 'util', [ServerConfigStoreAdapter, ServerControlAdapter]],
		['specserv', 'view', SpecServFrame]
	];

	replace [Str] is testGroup: ['examples', 'specserv'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testConfigPortAllocationAndJsonRoundTrip(){
		local ServerConfig is cfg: ();
		local SiteConfig is s1: cfg:addDirectory(name: 'Docs', directory: 'examples/specserv/site');
		Assert:isTrue(s1:port == 47321);
		local SiteConfig is s2: cfg:addDirectory(name: 'Extra', directory: 'examples/helloworld');
		Assert:isTrue(s2:port == 47322);
		local SiteConfig is s3: cfg:addDirectory(name: 'Clash', directory: 'examples/cleopi', port: 47321);
		Assert:isTrue(s3:port == 47323);

		local String is tmpPath: '/tmp/test_specserv_cfg.json';
		local ServerConfigStoreAdapter is store: ();
		Assert:isTrue(store:save(config: cfg, path: tmpPath));
		local ServerConfig is loaded: store:load(path: tmpPath);
		fileRemove(path: tmpPath);
		Assert:isTrue(loaded:sites:length() == 3);
		Assert:isTrue(loaded:sites:get(index: 0):name == 'Docs');
		Assert:isTrue(loaded:sites:get(index: 1):port == 47322);
		Assert:isTrue(loaded:sites:get(index: 2):port == 47323);
	}

	Function is testUrlQueryParsing(){
		local Url is u: Url:parse(raw: 'http://localhost:47321/search.spec?q=ThreadScope+test%21');
		Assert:areEqualString('/search.spec', u:path);
		Assert:areEqualString('ThreadScope test!', u:queryParams():get(key: 'q', default: ''));
	}

	Function is testTheoGuiFrameRenders(){
		local SpecServCoordinator is coord: (
			allowThreads: false,
			configPath: '/tmp/nonexistent_specserv.json',
			configStore: ServerConfigStoreAdapter(),
			control: ServerControlAdapter()
		);
		local SpecServFrame is frame: (coord: coord);
		frame:layout(x: 0, y: 0, w: 100, h: 30);
		local TheoBuffer is buf: (width: 100, height: 30);
		local TheoRenderer is renderer: ();
		frame:paint(buf: buf, renderer: renderer);
		Assert:isTrue(coord:config:sites:length() >= 1);
		coord:addSite(name: 'TestSite', directory: 'examples/helloworld', portText: '47399');
		Assert:isTrue(coord:config:sites:length() >= 2);
		Assert:isTrue(coord:siteItems():current():length() >= 2);
		frame:dispose();
	}

	Function is testLiveStaticSpecPageStatusAndWebSocket(){
		local Int is port: 47481;
		local SiteConfig is sc: (name: 'Docs', directory: 'examples/specserv/site', port: port, enabled: true);
		local SiteServer is srv: (site: sc);

		local >>SiteServer<< is srvQ: ();
		srvQ:push(item: srv);
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ true },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					srvQ:pop(default: SiteServer(site: SiteConfig())):serveLoop();
				});

				local Int is tries: 0;
				while { !srv:running && tries < 50 } {
					sleep(milliseconds: 20);
					tries++;
				}
				Assert:isTrue(srv:running);

				local Http is cli: ();

				# Live WebSocket log stream on the same HTTP port
				local WebSocket is ws: ();
				Assert:isTrue(ws:connectUrl(url: "ws://127.0.0.1:{{port}}/_specserv/ws", timeoutMs: 5000));
				Assert:areEqualString('connected:Docs', ws:receiveText());

				# JSON status endpoint
				local HttpResponse is rStatus: cli:getResult(url: "http://127.0.0.1:{{port}}/_specserv/status", timeoutMs: 5000):unwrapOr(default: HttpResponse());
				Assert:areEqualInt(200, rStatus:status);
				Assert:isTrue(rStatus:body:contains(needle: '"site":"Docs"'));

				# Static files + transparent gzip + ETag / 304
				local HttpResponse is rHtml: cli:getResult(url: "http://127.0.0.1:{{port}}/index.html", timeoutMs: 5000):unwrapOr(default: HttpResponse());
				Assert:areEqualInt(200, rHtml:status);
				Assert:isTrue(rHtml:header(name: 'content-type'):contains(needle: 'text/html'));
				Assert:isTrue(rHtml:body:contains(needle: 'The Spec Programming Language'));
				local String is etag: rHtml:header(name: 'etag');
				Assert:isTrue(etag != '');

				local Map of String is reqHdrs: (table: ['If-None-Match': etag]);
				local HttpResponse is r304: cli:getResult(
					url: "http://127.0.0.1:{{port}}/index.html",
					headers: reqHdrs,
					timeoutMs: 5000
				):unwrapOr(default: HttpResponse());
				Assert:areEqualInt(304, r304:status);

				local HttpResponse is rCss: cli:getResult(url: "http://127.0.0.1:{{port}}/styles.css", timeoutMs: 5000):unwrapOr(default: HttpResponse());
				Assert:isTrue(rCss:header(name: 'content-type'):contains(needle: 'text/css'));

				local HttpResponse is rJs: cli:getResult(url: "http://127.0.0.1:{{port}}/app.js", timeoutMs: 5000):unwrapOr(default: HttpResponse());
				Assert:isTrue(rJs:header(name: 'content-type'):contains(needle: 'application/javascript'));

				local HttpResponse is rSvg: cli:getResult(url: "http://127.0.0.1:{{port}}/logo.svg", timeoutMs: 5000):unwrapOr(default: HttpResponse());
				Assert:isTrue(rSvg:header(name: 'content-type'):contains(needle: 'image/svg+xml'));

				local HttpResponse is rTxt: cli:getResult(url: "http://127.0.0.1:{{port}}/notes.txt", timeoutMs: 5000):unwrapOr(default: HttpResponse());
				Assert:isTrue(rTxt:header(name: 'content-type'):contains(needle: 'text/plain'));

				# Dynamic .spec page
				local HttpResponse is rSearch: cli:getResult(url: "http://127.0.0.1:{{port}}/search.spec?q=ThreadScope", timeoutMs: 30000):unwrapOr(default: HttpResponse());
				Assert:areEqualInt(200, rSearch:status);
				Assert:isTrue(rSearch:header(name: 'cache-control'):contains(needle: 'no-store'));
				Assert:isTrue(rSearch:body:contains(needle: 'Spec Standard Library'));
				Assert:isTrue(rSearch:body:contains(needle: 'Spec Language Overview'));

				# 404 Not Found
				local Result[HttpResponse, HttpError] is r404: cli:getResult(url: "http://127.0.0.1:{{port}}/missing.html", timeoutMs: 5000);
				Assert:isTrue(r404:isErr());

				# Verify WebSocket client received live request log broadcast
				local String is wsLog: ws:receiveText();
				Assert:isTrue(wsLog:contains(needle: "GET /index.html -> 200 ("));
				ws:close();

				local Boolean is sawTimedHtmlLog: false;
				local Boolean is sawTimedSearchLog: false;
				local Boolean is draining: true;
				while { draining } {
					local String is lm: srv:logChannel:pop(default: '');
					if { lm == '' } then {
						draining: false;
					} else {
						local Boolean is hasUnit: lm:contains(needle: 'us)') || lm:contains(needle: 'ms)') || lm:contains(needle: 's)');
						if { lm:contains(needle: 'GET /index.html -> 200 (') && hasUnit } then {
							sawTimedHtmlLog: true;
						}
						if { lm:contains(needle: 'GET /search.spec -> 200 (') && hasUnit } then {
							sawTimedSearchLog: true;
						}
					}
				}
				Assert:isTrue(sawTimedHtmlLog);
				Assert:isTrue(sawTimedSearchLog);

				srv:requestStop();
			}
		);
	}

	Function is testCoordinatorControlsSpecServProcess(){
		if { !fileExists(path: 'bin/specserv') } then { return; }
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ true },
			body: local Function(ThreadScope is _scope){
				local SpecServCoordinator is coord: (
					allowThreads: true,
					configPath: '/tmp/nonexistent_vm_ctrl.json',
					configStore: ServerConfigStoreAdapter(),
					control: ServerControlAdapter()
				);
				coord:config:sites: [];
				coord:config:addDirectory(name: 'Docs', directory: 'examples/specserv/site', port: 47482, enabled: true);
				coord:startServers();
				Assert:isTrue(coord:serversRunning);

				local Boolean is ready: false;
				local Int is tries: 0;
				while { !ready && tries < 60 } {
					coord:pollLogs();
					local Int is li: 0;
					while { li < coord:logs:length() } {
						if { coord:logs:get(index: li, default: ''):contains(needle: 'Serving ') } then {
							ready: true;
						}
						li++;
					}
					if { !ready } then {
						sleep(milliseconds: 25);
						tries++;
					}
				}
				Assert:isTrue(ready);

				local Http is cli: ();
				local HttpResponse is resp: cli:getResult(url: 'http://127.0.0.1:47482/index.html', timeoutMs: 5000):unwrapOr(default: HttpResponse());
				Assert:areEqualInt(200, resp:status);

				local Boolean is sawReqLog: false;
				local Int is ltries: 0;
				while { !sawReqLog && ltries < 30 } {
					coord:pollLogs();
					local Int is lj: 0;
					while { lj < coord:logs:length() } {
						local String is entry: coord:logs:get(index: lj, default: '');
						if { entry:contains(needle: ':47482 GET /index.html -> 200 (') } then {
							sawReqLog: true;
						}
						lj++;
					}
					if { !sawReqLog } then {
						sleep(milliseconds: 25);
						ltries++;
					}
				}
				Assert:isTrue(sawReqLog);
				Assert:isTrue(coord:control:memKb() > 0);
				Assert:isTrue(coord:control:reqLast60s() >= 1);
				Assert:isTrue(coord:logPanelTitle():current():contains(needle: 'req/s (1m)'));

				coord:stopServers();
				Assert:isFalse(coord:serversRunning);
				fileRemove(path: '/tmp/nonexistent_vm_ctrl.json');
			}
		);
	}
}
