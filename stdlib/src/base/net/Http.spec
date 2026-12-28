#! Package base:net
#! Pure-Spec async HTTP/1.1 client over base:net:Socket and base:net:tls:TlsClient.
#! Every request executes on a ThreadScope worker thread with onSuccess / onError callbacks.

Class is Http{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'compress', CompressError],
		['base', 'compress', as Gzip()],
		['base', 'core', [Result, SpecError]],
		['base', 'data', as Json()],
		['base', 'data', as JsonMapper()],
		['base', 'net', [HttpError, NetError, Url, HttpRequest, HttpResponse, Socket]],
		['base', 'net', 'tls', TlsClient],
		['base', 'net', 'tls', TlsError],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'struct', List]
	];

	local Function of String is decodeChunked(String is raw){
		local [Byte] is out;
		local Int is pos: 0;
		local Int is n: raw:byteLength();
		while { pos < n } local Function of Boolean(){
			local Int is crlf: raw:indexOfFrom(search: "\r\n", from: pos, default: -1);
			if { crlf < 0 } then {
				return false;
			}
			local String is sizeLine: raw:substring(start: pos, end: crlf):trim();
			local Int is semi: sizeLine:indexOf(search: ';', default: -1);
			if { semi >= 0 } then {
				sizeLine: sizeLine:substring(start: 0, end: semi):trim();
			}
			local Int is chunkSize: sizeLine:parseInt(base: 16, default: 0);
			pos: crlf + 2;
			if { chunkSize <= 0 } then {
				return false;
			}
			local Int is endPos: if({ pos + chunkSize > n }, { n }, { pos + chunkSize });
			out:appendString(raw:substring(start: pos, end: endPos));
			pos: pos + chunkSize + 2;
			return true;
		}
		return out:toString();
	}

	local Function of String is buildRawRequest(Url is u, HttpRequest is req){
		local String is out: "{{req:method}} {{u:requestTarget()}} HTTP/1.1\r\nHost: {{u:hostHeader()}}\r\n";

		local Boolean is hasUa: false;
		local Boolean is hasAccept: false;
		local Boolean is hasAcceptEnc: false;
		local Boolean is hasConn: false;
		local Boolean is hasContentLen: false;

		local Array of String is headerLines: Array();
		local Array of String is hKeys: req:headers:keys();
		local Int is i: 0;
		while { i < hKeys:length() } {
			local String is k: hKeys:get(index: i, default: '');
			local String is v: req:headers:getString(key: k);
			local String is kl: k:toLower();
			if { kl == 'user-agent' } then { hasUa: true; }
			if { kl == 'accept' } then { hasAccept: true; }
			if { kl == 'accept-encoding' } then { hasAcceptEnc: true; }
			if { kl == 'connection' } then { hasConn: true; }
			if { kl == 'content-length' } then { hasContentLen: true; }
			headerLines:add(item: "{{k}}: {{v}}");
			i: i + 1;
		}

		if { !hasUa } then { headerLines:add(item: "User-Agent: SpecNet/0.1"); }
		if { !hasAccept } then { headerLines:add(item: "Accept: */*"); }
		if { !hasAcceptEnc } then { headerLines:add(item: "Accept-Encoding: gzip, identity"); }
		if { !hasConn } then { headerLines:add(item: "Connection: close"); }
		if { !hasContentLen && req:body:byteLength() > 0 } then {
			headerLines:add(item: "Content-Length: {{req:body:byteLength()}}");
		}

		local String is headerBlock: '';
		if { headerLines:length() > 0 } then {
			headerBlock: headerLines:join(separator: "\r\n") . "\r\n";
		}

		return out . headerBlock . "\r\n" . req:body;
	}

	local Function of HttpResponse is parseResponse(String is rawResp){
		local Int is sep: rawResp:indexOf(search: "\r\n\r\n", default: -1);
		if { sep < 0 } then {
			return HttpResponse(status: 0, statusText: 'Invalid HTTP response', body: rawResp);
		}

		local String is headerBlock: rawResp:substring(start: 0, end: sep);
		local String is body: rawResp:substring(start: sep + 4, end: rawResp:length());
		local Array of String is lines: headerBlock:split(delimiter: "\r\n");

		local Int is status: 0;
		local String is statusText: '';
		if { lines:length() > 0 } then {
			local String is sLine: lines:get(index: 0, default: '');
			local Int is sp1: sLine:indexOf(search: ' ', default: -1);
			if { sp1 >= 0 } then {
				local String is afterProto: sLine:substring(start: sp1 + 1, end: sLine:length()):trim();
				local Int is sp2: afterProto:indexOf(search: ' ', default: -1);
				if { sp2 >= 0 } then {
					status: afterProto:substring(start: 0, end: sp2):parseInt(default: 0);
					statusText: afterProto:substring(start: sp2 + 1, end: afterProto:length()):trim();
				} else {
					status: afterProto:parseInt(default: 0);
				}
			}
		}

		local HttpResponse is resp: (status: status, statusText: statusText, body: '');
		local Int is li: 1;
		while { li < lines:length() } {
			local String is ln: lines:get(index: li, default: '');
			local Int is col: ln:indexOf(search: ':', default: -1);
			if { col > 0 } then {
				local String is hName: ln:substring(start: 0, end: col):trim():toLower();
				local String is hVal: ln:substring(start: col + 1, end: ln:length()):trim();
				resp:headers:set(key: hName, value: hVal);
			}
			li: li + 1;
		}

		if { resp:header(name: 'transfer-encoding'):toLower():contains(needle: 'chunked') } then {
			body: decodeChunked(raw: body);
		} else {
			local String is clStr: resp:header(name: 'content-length');
			if { clStr != '' } then {
				local Int is cl: clStr:parseInt(default: -1);
				if { cl >= 0 && cl < body:byteLength() } then {
					body: body:substring(start: 0, end: cl);
				}
			}
		}

		if { resp:header(name: 'content-encoding'):toLower():contains(needle: 'gzip') && body:byteLength() > 0 } then {
			local Array of Int is gzIn: Array();
			local Int is gi: 0;
			while { gi < body:byteLength() } {
				gzIn:add(item: body:byteAt(index: gi, default: 0) & 255);
				gi: gi + 1;
			}
			match Gzip:decompressStringResult(data: gzIn) when [
				Result:Ok: local Function(String is plain){ body: plain; },
				Result:Err: local Function(SpecError of CompressError is _e){}
			];
		}

		resp:body: body;
		return resp;
	}

	local Function of String is exchangeOnce(Url is u, String is rawReq, Int is timeoutMs, Array of SpecError of HttpError is errOut){
		if { u:isHttps() } then {
			local TlsClient is tls: ();
			local Boolean is tlsOk: false;
			local String is tlsErr: '';
			match tls:connectResult(host: u:host, port: u:port, timeoutMs: timeoutMs) when [
				Result:Ok: local Function(Boolean is _ok){ tlsOk: true; },
				Result:Err: local Function(SpecError of TlsError is e){ tlsErr: e:description; }
			];
			if { !tlsOk } then {
				errOut:add(item: SpecError(kind: HttpError:CONNECTION_FAILED, description: 'TLS connect failed: ' . tlsErr));
				return '';
			}
			local Boolean is sendOk: false;
			match tls:sendStringResult(text: rawReq) when [
				Result:Ok: local Function(Boolean is _ok){ sendOk: true; },
				Result:Err: local Function(SpecError of TlsError is e){ tlsErr: e:description; }
			];
			if { !sendOk } then {
				errOut:add(item: SpecError(kind: HttpError:SEND_FAILED, description: 'TLS send failed: ' . tlsErr));
				tls:close();
				return '';
			}
			local String is raw: tls:recvAllString();
			tls:close();
			return raw;
		}

		local String is errMsg: '';
		local Socket is sock: ();
		match Socket():connectResult(host: u:host, port: u:port, timeoutMs: timeoutMs) when [
			Result:Ok: local Function(Socket is s){ sock: s; },
			Result:Err: local Function(SpecError of NetError is e){ errMsg: e:description; }
		];
		if { !sock:isOpen() } then {
			local String is eStr: if({ errMsg != '' }, { errMsg }, { 'TCP connect failed to ' . u:host });
			errOut:add(item: SpecError(kind: HttpError:CONNECTION_FAILED, description: eStr));
			return '';
		}
		sock:setTimeout(timeoutMs: timeoutMs);
		sock:sendString(text: rawReq);
		local [Byte] is acc;
		while { true } local Function of Boolean(){
			local List of Byte is chunk: sock:receive(maxBytes: 16384);
			if { chunk:length() == 0 } then {
				return false;
			}
			acc:appendBytes(chunk);
			return true;
		}
		sock:close();
		return acc:toString();
	}

	local Function of Result[HttpResponse, HttpError] is sendSync(HttpRequest is req){
		local Url is curUrl: Url:parse(raw: req:url);
		local HttpRequest is curReq: req;
		local Int is hops: 0;
		local HttpResponse is resp: (status: 0, body: '');
		local Array of SpecError of HttpError is errOut: Array();
		local Boolean is hasErr: false;
		local SpecError of HttpError is errObj: (kind: HttpError:HTTP_ERROR, description: '');

		while { hops <= req:maxRedirects } local Function of Boolean(){
			local String is rawReq: buildRawRequest(u: curUrl, req: curReq);
			errOut:clear();
			local String is rawResp: exchangeOnce(u: curUrl, rawReq: rawReq, timeoutMs: curReq:timeoutMs, errOut: errOut);
			if { errOut:length() > 0 } then {
				hasErr: true;
				errObj: errOut:get(index: 0);
				resp: HttpResponse(status: 0, body: '');
				return false;
			}
			resp: parseResponse(rawResp: rawResp);
			if { resp:status == 0 } then {
				hasErr: true;
				errObj: SpecError(kind: HttpError:INVALID_RESPONSE, description: 'Invalid HTTP response from ' . curUrl:toString());
				return false;
			}
			if { resp:isRedirect() && hops < req:maxRedirects } then {
				local String is loc: resp:header(name: 'location');
				if { loc != '' } then {
					curUrl: curUrl:resolve(location: loc);
					if { resp:status == 303 } then {
						curReq: HttpRequest(method: 'GET', url: curUrl:toString(), timeoutMs: curReq:timeoutMs, maxRedirects: curReq:maxRedirects);
					}
					hops: hops + 1;
					return true;
				}
			}
			return false;
		}

		if { hasErr } then {
			return Result:Err(error: errObj);
		}
		if { resp:status == 0 } then {
			return Result:Err(error: SpecError(kind: HttpError:INVALID_RESPONSE, description: 'Invalid HTTP response from ' . curUrl:toString()));
		}
		if { resp:status < 200 || resp:status >= 400 } then {
			local String is msg: "HTTP {{resp:status}} for {{curUrl:toString()}}";
			return Result:Err(error: SpecError(kind: HttpError:HTTP_ERROR, description: msg));
		}
		return Result:Ok(value: resp);
	}

	## Sends an asynchronous [HttpRequest] inside [scope], returning a
	## `Task of Result[HttpResponse, HttpError]`.
	Function of Task of Result[HttpResponse, HttpError] is send(ThreadScope is scope, HttpRequest is request){
		local >>HttpRequest<< is reqQ: ();
		reqQ:push(item: request);
		return scope:spawnTyped(task: local Function of Result[HttpResponse, HttpError](){
			return sendSync(req: reqQ:pop(default: HttpRequest()));
		});
	}

	## Performs an asynchronous HTTP/HTTPS GET inside [scope], returning
	## `Task of Result[HttpResponse, HttpError]`.
	Function of Task of Result[HttpResponse, HttpError] is get(
		ThreadScope is scope,
		String is url,
		String is userAgent: 'SpecNet/0.1'
	){
		local HttpRequest is req: (method: 'GET', url: url);
		req:setHeader(name: 'User-Agent', value: userAgent);
		return send(scope: scope, request: req);
	}

	## Performs an asynchronous HTTP/HTTPS POST inside [scope], returning
	## `Task of Result[HttpResponse, HttpError]`.
	Function of Task of Result[HttpResponse, HttpError] is post(
		ThreadScope is scope,
		String is url,
		String is body,
		String is contentType: 'application/json',
		String is userAgent: 'SpecNet/0.1'
	){
		local HttpRequest is req: (method: 'POST', url: url);
		req:setHeader(name: 'User-Agent', value: userAgent);
		req:withBody(body: body, contentType: contentType);
		return send(scope: scope, request: req);
	}

	local Function is applyHeaders(HttpRequest is req, Map of String is headers){
		local Array of String is ks: headers:keys();
		local Int is i: 0;
		while { i < ks:length() } {
			local String is k: ks:get(index: i, default: '');
			req:setHeader(name: k, value: headers:get(key: k, default: ''));
			i: i + 1;
		}
	}

	## Sends [request] synchronously and returns `Result[HttpResponse, HttpError]`.
	Function of Result[HttpResponse, HttpError] is sendResult(HttpRequest is request){
		return sendSync(req: request);
	}

	## Performs a synchronous HTTP/HTTPS `GET` request returning `Result[HttpResponse, HttpError]`.
	Function of Result[HttpResponse, HttpError] is getResult(
		String is url,
		Map of String is headers: Map(),
		Int is timeoutMs: 15000
	){
		local HttpRequest is req: (method: 'GET', url: url, timeoutMs: timeoutMs);
		applyHeaders(req: req, headers: headers);
		return sendSync(req: req);
	}

	local Function of String is encodeJsonPayload(Any is payload){
		local String is tName: Introspection:typeIdentity(obj: payload);
		local Boolean is rawJson: tName == '' || tName == 'Map' || tName == 'base:struct:Map' ||
			tName == 'Table' || tName == 'base:struct:Table' || tName:startsWith(prefix: 'Table__') ||
			tName == 'Array' || tName == 'base:struct:Array' ||
			tName == 'String' || tName == 'Int' || tName == 'Float' || tName == 'Boolean';
		return if({ rawJson }, { Json:stringify(value: payload) }, { JsonMapper:serialize(source: payload) });
	}

	## Performs a synchronous HTTP/HTTPS `POST` with [payload] serialized as JSON.
	Function of Result[HttpResponse, HttpError] is postJsonResult(
		String is url,
		Any is payload,
		Map of String is headers: Map(),
		Int is timeoutMs: 15000
	){
		local HttpRequest is req: (method: 'POST', url: url, timeoutMs: timeoutMs);
		applyHeaders(req: req, headers: headers);
		req:withBody(body: encodeJsonPayload(payload: payload), contentType: 'application/json');
		return sendSync(req: req);
	}

	## Performs a synchronous HTTP/HTTPS `PUT` with [payload] serialized as JSON.
	Function of Result[HttpResponse, HttpError] is putJsonResult(
		String is url,
		Any is payload,
		Map of String is headers: Map(),
		Int is timeoutMs: 15000
	){
		local HttpRequest is req: (method: 'PUT', url: url, timeoutMs: timeoutMs);
		applyHeaders(req: req, headers: headers);
		req:withBody(body: encodeJsonPayload(payload: payload), contentType: 'application/json');
		return sendSync(req: req);
	}

	## Performs a synchronous HTTP/HTTPS `DELETE` request returning `Result[HttpResponse, HttpError]`.
	Function of Result[HttpResponse, HttpError] is deleteResult(
		String is url,
		Map of String is headers: Map(),
		Int is timeoutMs: 15000
	){
		local HttpRequest is req: (method: 'DELETE', url: url, timeoutMs: timeoutMs);
		applyHeaders(req: req, headers: headers);
		return sendSync(req: req);
	}
}
