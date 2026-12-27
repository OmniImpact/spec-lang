#! Package base:net
#! HTTP/1.1 response container with status, headers, cookies, JSON, HTML, redirect, and SSE helpers.

Class is HttpResponse{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'data', as JsonMapper()],
		['base', 'struct', Array]
	];

	Int is status: 0;
	String is statusText: '';
	Map of String is headers: Map();
	Array of String is setCookies: Array();
	String is body: '';

	## Initializes a new [HttpResponse] instance with [status], [statusText], and [body].
	replace Function is init(Int is status: 0, String is statusText: '', String is body: ''){
		:status: status;
		:statusText: statusText;
		headers: Map();
		setCookies: Array();
		:body: body;
	}

	## Sets response header [name] to [value] and returns this response for chaining.
	Function of HttpResponse is setHeader(String is name, String is value){
		headers:set(key: name, value: value);
		return :;
	}

	## Looks up a response header case-insensitively.
	Function of String is header(String is name, String is default: ''){
		local String is low: name:toLower();
		if { headers:has(key: low) } then {
			return headers:getString(key: low, default: default);
		}
		return headers:getString(key: name, default: default);
	}

	## Appends a `Set-Cookie` header with standard security attributes and returns this response.
	Function of HttpResponse is setCookie(
		String is name,
		String is value,
		String is path: '/',
		Int is maxAge: -1,
		Boolean is httpOnly: true,
		Boolean is secure: false,
		String is sameSite: 'Lax'
	){
		local Array of String is parts: Array(["{{name}}={{value}}"]);
		if { path != '' } then { parts:add(item: "Path={{path}}"); }
		if { maxAge >= 0 } then { parts:add(item: "Max-Age={{maxAge}}"); }
		if { httpOnly } then { parts:add(item: 'HttpOnly'); }
		if { secure } then { parts:add(item: 'Secure'); }
		if { sameSite != '' } then { parts:add(item: "SameSite={{sameSite}}"); }
		setCookies:add(item: parts:join(separator: '; '));
		return :;
	}

	## Appends a `Set-Cookie` header that immediately expires cookie [name].
	Function of HttpResponse is clearCookie(String is name, String is path: '/'){
		return setCookie(name: name, value: '', path: path, maxAge: 0);
	}

	## Returns `true` when status is 2xx.
	Function of Boolean is isOk(){
		return status >= 200 && status < 300;
	}

	## Returns `true` when status is a 3xx redirect.
	Function of Boolean is isRedirect(){
		return status == 301 || status == 302 || status == 303 || status == 307 || status == 308;
	}

	## Constructs a `200 OK` response with [body] and [contentType].
	held Function of HttpResponse is ok(String is body: '', String is contentType: 'text/plain; charset=utf-8'){
		local HttpResponse is r: (status: 200, statusText: 'OK', body: body);
		r:headers:set(key: 'Content-Type', value: contentType);
		return r;
	}

	## Constructs an HTML response with [body] and [status].
	held Function of HttpResponse is html(String is body, Int is status: 200){
		local HttpResponse is r: (status: status, body: body);
		r:headers:set(key: 'Content-Type', value: 'text/html; charset=utf-8');
		return r;
	}

	local Function of HttpResponse is jsonImpl(Any is value, Int is status){
		local String is tName: Introspection:typeIdentity(obj: value);
		local Boolean is rawJson: tName == '' || tName == 'Map' || tName == 'base:struct:Map' ||
			tName == 'Array' || tName == 'base:struct:Array' ||
			tName == 'String' || tName == 'Int' || tName == 'Float' || tName == 'Boolean';
		local String is serialized: if({ rawJson }, { Json:stringify(value: value) }, { JsonMapper:serialize(source: value) });
		local HttpResponse is r: (status: status, body: serialized);
		r:headers:set(key: 'Content-Type', value: 'application/json; charset=utf-8');
		return r;
	}

	## Constructs a JSON response by serializing [value] (model, map, array, or scalar).
	held Function of HttpResponse is json(Any is value, Int is status: 200){
		return HttpResponse:init():jsonImpl(value: value, status: status);
	}

	local Function of HttpResponse is errorJsonImpl(Int is status, String is message){
		local Map of Any is payload: (table: ['error': message]);
		local HttpResponse is r: (status: status, body: Json:stringify(value: payload));
		r:headers:set(key: 'Content-Type', value: 'application/json; charset=utf-8');
		return r;
	}

	## Constructs a JSON error response `{"error": "<message>"}` with [status].
	held Function of HttpResponse is errorJson(Int is status, String is message){
		return HttpResponse:init():errorJsonImpl(status: status, message: message);
	}

	## Constructs a redirect response to [location] with [status] (default `302`).
	held Function of HttpResponse is redirect(String is location, Int is status: 302){
		local HttpResponse is r: (status: status, body: '');
		r:headers:set(key: 'Location', value: location);
		return r;
	}

	## Constructs a `204 No Content` response.
	held Function of HttpResponse is noContent(){
		return HttpResponse(status: 204, statusText: 'No Content', body: '');
	}

	local Function of HttpResponse is sseImpl(Array of String is events){
		local Array of String is chunks: Array();
		local Int is i: 0;
		while { i < events:length() } {
			local String is ev: events:get(index: i, default: '');
			chunks:add(item: "data: {{ev}}\n\n");
			i: i + 1;
		}
		local HttpResponse is r: (status: 200, statusText: 'OK', body: chunks:join(separator: ''));
		r:headers:set(key: 'Content-Type', value: 'text/event-stream; charset=utf-8');
		r:headers:set(key: 'Cache-Control', value: 'no-cache');
		return r;
	}

	## Constructs a Server-Sent Events (`text/event-stream`) response from [events].
	held Function of HttpResponse is sse(Array of String is events){
		return HttpResponse:init():sseImpl(events: events);
	}
}
